import logging
import heapq
from typing import Dict, List, Optional, Tuple, Any
from collections import defaultdict
from busybus.models.scenario import Scenario
from busybus.scheduler.schedule_output import ScheduleResult, BusTimeline, TimelineEvent, StationQueue
from busybus.scheduler.rule_engine import RuleRegistry

logger = logging.getLogger("busybus.scheduler")

class SchedulerEngine:
    """
    Main orchestration engine responsible for loading scenarios, running
    scheduling algorithms, evaluating constraints, and returning the ScheduleResult.
    """
    def __init__(self, rule_registry: Optional[RuleRegistry] = None):
        self.rule_registry = rule_registry or RuleRegistry()

    def generate_empty_schedule(self, scenario: Scenario) -> ScheduleResult:
        """
        Creates a skeleton schedule output populated with empty timelines.
        """
        timelines = {}
        for bus in scenario.buses:
            timelines[bus.bus_id] = BusTimeline(
                bus_id=bus.bus_id,
                departure_time=bus.departure_time,
                charging_stops=[],
                wait_time=0.0,
                arrival_time=float(bus.departure_time),
                is_feasible=True
            )
        
        queues = {}
        for station in scenario.stations:
            if station.is_charging_station:
                queues[station.station_id] = StationQueue(
                    station_id=station.station_id,
                    charging_order=[]
                )

        return ScheduleResult(
            scenario_name=scenario.name,
            bus_timelines=timelines,
            station_queues=queues,
            total_wait_minutes=0.0,
            is_feasible=True
        )

    def schedule(self, scenario: Scenario) -> ScheduleResult:
        """
        Main execution pipeline for generating a conflict-resolved schedule.
        """
        logger.info(f"Starting schedule generation for scenario: {scenario.id}")
        
        schedule = self.generate_empty_schedule(scenario)

        # 1. Travel Calculation & Pre-processing
        stop_distances = self._calculate_stop_distances(scenario)
        
        # 2 & 3. Generate Feasible Plans and Select Best via Hybrid Strategy
        bus_plans = self._select_charging_plans(scenario, stop_distances)
        
        # 4. Chronological Event Simulation (Conflict Resolution)
        self._run_chronological_simulation(scenario, schedule, stop_distances, bus_plans)

        # 5. Evaluate Rules
        is_feasible, violations, weighted_cost = self.rule_registry.evaluate(scenario, schedule)
        
        schedule.is_feasible = is_feasible
        schedule.validation_messages = violations
        
        for bus_id, timeline in schedule.bus_timelines.items():
            timeline_violations = [v for v in violations if f"Bus {bus_id}" in v]
            if timeline_violations:
                timeline.is_feasible = False
                timeline.warnings.extend(timeline_violations)

        logger.info(f"Scheduling complete. Feasible={is_feasible}, Soft Cost={weighted_cost:.2f}")
        return schedule

    def _calculate_stop_distances(self, scenario: Scenario) -> Dict[str, float]:
        """
        Calculates cumulative distance of each stop from the origin (index 0).
        Allows easy distance calculation between any two stops.
        """
        dist = {}
        current_dist = 0.0
        stops = scenario.route.stops
        dist[stops[0]] = 0.0
        
        for i in range(len(stops) - 1):
            seg = scenario.route.get_segment(stops[i], stops[i+1])
            current_dist += seg.distance_km
            dist[stops[i+1]] = current_dist
            
        return dist
        
    def _get_distance(self, stop1: str, stop2: str, stop_distances: Dict[str, float]) -> float:
        return abs(stop_distances[stop2] - stop_distances[stop1])

    def _generate_feasible_plans(self, scenario: Scenario, bus: Any, stop_distances: Dict[str, float]) -> List[List[str]]:
        """
        Finds all valid charging station combinations that satisfy the bus max range constraint.
        """
        stops = scenario.route.stops if bus.direction == "FORWARD" else list(reversed(scenario.route.stops))
        max_range = bus.max_range_km if bus.max_range_km else scenario.constraints.battery_range
        
        valid_plans = []
        
        def dfs(current_stop_idx: int, current_path: List[str]):
            # If we can reach the destination directly
            if self._get_distance(stops[current_stop_idx], stops[-1], stop_distances) <= max_range:
                valid_plans.append(list(current_path))
                # We can also continue searching for plans that charge unnecessarily, but minimal plans are better.
                # However, for thoroughness, we will explore further charging stops if they are within range.
                
            for i in range(current_stop_idx + 1, len(stops) - 1): # Exclude destination
                next_stop = stops[i]
                station = next((s for s in scenario.stations if s.station_id == next_stop), None)
                if not station or not station.is_charging_station:
                    continue
                    
                dist = self._get_distance(stops[current_stop_idx], next_stop, stop_distances)
                if dist <= max_range:
                    current_path.append(next_stop)
                    dfs(i, current_path)
                    current_path.pop()

        dfs(0, [])
        return valid_plans

    def _select_charging_plans(self, scenario: Scenario, stop_distances: Dict[str, float]) -> Dict[str, List[str]]:
        """
        Hybrid selection: Estimates congestion and assigns the best plan to each bus.
        """
        bus_plans = {}
        # Track estimated free time for each charger to estimate queuing
        charger_free_times = defaultdict(list)
        
        # Sort buses by departure time for chronological estimation
        sorted_buses = sorted(scenario.buses, key=lambda b: b.departure_time)
        
        speed = scenario.constraints.travel_speed
        charge_duration = scenario.constraints.charging_duration
        
        for bus in sorted_buses:
            feasible_plans = self._generate_feasible_plans(scenario, bus, stop_distances)
            if not feasible_plans:
                # Fallback to empty if no feasible plan (should trigger hard rule violation)
                bus_plans[bus.bus_id] = []
                continue
                
            best_plan = None
            best_score = float('inf')
            
            operator = scenario.get_operator(bus.operator_id)
            op_weight = operator.priority_weight
            
            stops_order = scenario.route.stops if bus.direction == "FORWARD" else list(reversed(scenario.route.stops))
            
            for plan in feasible_plans:
                # Estimate journey
                current_time = bus.departure_time
                current_stop = stops_order[0]
                estimated_wait = 0.0
                
                for charge_stop in plan:
                    dist = self._get_distance(current_stop, charge_stop, stop_distances)
                    travel_time = (dist / speed) * 60.0
                    arrival_time = current_time + travel_time
                    
                    # Estimate wait time at this station
                    station_free_times = sorted(charger_free_times[charge_stop])
                    # Simplify: check when the charger will be free after arrival_time
                    free_at = arrival_time
                    for ft in station_free_times:
                        if ft > arrival_time and (ft - arrival_time) < charge_duration * 2: 
                            free_at = max(free_at, ft)
                            
                    wait = max(0, free_at - arrival_time)
                    estimated_wait += wait
                    
                    current_time = free_at + charge_duration
                    current_stop = charge_stop
                    
                # Score plan
                # Individual weight scales the delay. Operator fairness influences the cost.
                score = (estimated_wait * scenario.weights.individual) - (op_weight * scenario.weights.operator)
                # Shorter plans (fewer charging stops) are inherently better if wait is equal
                score += len(plan) * scenario.weights.overall * 10.0 
                
                if score < best_score:
                    best_score = score
                    best_plan = plan
            
            # Commit the best plan's estimated times to charger_free_times
            if best_plan is not None:
                bus_plans[bus.bus_id] = best_plan
                current_time = bus.departure_time
                current_stop = stops_order[0]
                for charge_stop in best_plan:
                    dist = self._get_distance(current_stop, charge_stop, stop_distances)
                    arrival_time = current_time + (dist / speed) * 60.0
                    free_at = arrival_time
                    for ft in sorted(charger_free_times[charge_stop]):
                        if ft > arrival_time: free_at = max(free_at, ft)
                    charger_free_times[charge_stop].append(free_at + charge_duration)
                    current_time = free_at + charge_duration
                    current_stop = charge_stop
            else:
                bus_plans[bus.bus_id] = []
                
        return bus_plans

    def _run_chronological_simulation(self, scenario: Scenario, schedule: ScheduleResult, stop_distances: Dict[str, float], bus_plans: Dict[str, List[str]]):
        """
        Discrete-event simulation resolving charger conflicts based on priority.
        """
        speed = scenario.constraints.travel_speed
        charge_duration = scenario.constraints.charging_duration
        
        # Events: (time, priority_tiebreaker, event_type, bus_id, station_id)
        # Priority tiebreaker to ensure deterministic ordering
        events = []
        event_counter = 0
        def push_event(time, e_type, bus_id, station_id=""):
            nonlocal event_counter
            heapq.heappush(events, (time, event_counter, e_type, bus_id, station_id))
            event_counter += 1
            
        bus_states = {}
        for bus in scenario.buses:
            stops = scenario.route.stops if bus.direction == "FORWARD" else list(reversed(scenario.route.stops))
            bus_states[bus.bus_id] = {
                "route": stops,
                "current_idx": 0,
                "soc": bus.initial_soc_percent,
                "plan": list(bus_plans[bus.bus_id]),
                "time": float(bus.departure_time),
                "operator_weight": scenario.get_operator(bus.operator_id).priority_weight,
                "capacity": bus.battery_capacity_kwh,
                "max_range": bus.max_range_km if bus.max_range_km else scenario.constraints.battery_range
            }
            # Initial event: Departure
            push_event(bus.departure_time, "DEPART", bus.bus_id)
            
        # Station state: id -> {"queue": [(operator_weight, time, bus_id)], "occupied_until": float}
        station_states = {}
        for station in scenario.stations:
            station_states[station.station_id] = {"queue": [], "occupied_until": 0.0}

        while events:
            current_time, _, e_type, bus_id, station_id = heapq.heappop(events)
            
            state = bus_states.get(bus_id)
            timeline = schedule.bus_timelines.get(bus_id)
            
            if e_type == "DEPART":
                next_idx = state["current_idx"] + 1
                if next_idx >= len(state["route"]):
                    # Arrived at final destination
                    timeline.arrival_time = current_time
                    continue
                    
                origin = state["route"][state["current_idx"]]
                destination = state["route"][next_idx]
                
                dist = self._get_distance(origin, destination, stop_distances)
                travel_time = (dist / speed) * 60.0
                energy_consumed = dist * (state["capacity"] / state["max_range"])
                soc_drop = (energy_consumed / state["capacity"]) * 100.0
                end_soc = max(0.0, state["soc"] - soc_drop)
                
                timeline.detailed_events.append(TimelineEvent(
                    event_type="DRIVING",
                    description=f"Driving from {origin} to {destination}",
                    start_time_minutes=current_time,
                    end_time_minutes=current_time + travel_time,
                    location=f"{origin} -> {destination}",
                    start_soc_percent=state["soc"],
                    end_soc_percent=end_soc
                ))
                
                state["soc"] = end_soc
                state["current_idx"] = next_idx
                push_event(current_time + travel_time, "ARRIVE", bus_id, destination)
                
            elif e_type == "ARRIVE":
                # Check if this station is in the charging plan
                if state["plan"] and state["plan"][0] == station_id:
                    # Needs to charge
                    push_event(current_time, "REQUEST_CHARGE", bus_id, station_id)
                else:
                    # Pass through
                    push_event(current_time, "DEPART", bus_id)
                    
            elif e_type == "REQUEST_CHARGE":
                station_state = station_states[station_id]
                # Priority Queue: higher operator weight first, then earlier time
                # We store negative weight so higher weight pops first
                heapq.heappush(station_state["queue"], (-state["operator_weight"], current_time, bus_id))
                push_event(current_time, "PROCESS_QUEUE", "", station_id)
                
            elif e_type == "PROCESS_QUEUE":
                station_state = station_states[station_id]
                if not station_state["queue"]: continue
                
                # If charger is free
                if current_time >= station_state["occupied_until"]:
                    # Pop the highest priority bus
                    _, wait_start_time, next_bus_id = heapq.heappop(station_state["queue"])
                    wait_time = current_time - wait_start_time
                    
                    next_bus_state = bus_states[next_bus_id]
                    next_timeline = schedule.bus_timelines[next_bus_id]
                    
                    if wait_time > 0:
                        next_timeline.wait_time += wait_time
                        schedule.total_wait_minutes += wait_time
                        next_timeline.detailed_events.append(TimelineEvent(
                            event_type="WAITING",
                            description=f"Queuing for charger",
                            start_time_minutes=wait_start_time,
                            end_time_minutes=current_time,
                            location=station_id,
                            start_soc_percent=next_bus_state["soc"],
                            end_soc_percent=next_bus_state["soc"]
                        ))
                    
                    # Track charging order
                    schedule.station_queues[station_id].charging_order.append(next_bus_id)
                    next_timeline.charging_stops.append(station_id)
                    
                    # Charge
                    next_timeline.detailed_events.append(TimelineEvent(
                        event_type="CHARGING",
                        description=f"Charging battery",
                        start_time_minutes=current_time,
                        end_time_minutes=current_time + charge_duration,
                        location=station_id,
                        start_soc_percent=next_bus_state["soc"],
                        end_soc_percent=100.0
                    ))
                    
                    next_bus_state["soc"] = 100.0
                    next_bus_state["plan"].pop(0) # Remove from plan
                    station_state["occupied_until"] = current_time + charge_duration
                    
                    # Bus departs after charge
                    push_event(current_time + charge_duration, "DEPART", next_bus_id)
                    # Process queue again when this charge is done
                    push_event(current_time + charge_duration, "PROCESS_QUEUE", "", station_id)
