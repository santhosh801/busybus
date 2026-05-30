from abc import ABC, abstractmethod
from typing import Tuple, List, Dict
from busybus.models.scenario import Scenario
from busybus.scheduler.schedule_output import ScheduleResult

class Rule(ABC):
    """
    Abstract base class for all scheduler constraints and optimization metrics.
    """
    @property
    @abstractmethod
    def rule_id(self) -> str:
        """Unique ID to map this rule to scenario toggles."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Brief, user-friendly description of the rule."""
        pass


class HardRule(Rule, ABC):
    """
    Constraints that MUST be satisfied for a schedule to be feasible.
    """
    @abstractmethod
    def validate(self, scenario: Scenario, schedule: ScheduleResult) -> Tuple[bool, List[str]]:
        """
        Validates the proposed schedule.
        Returns:
            Tuple[bool, List[str]]: (is_valid, list_of_violation_messages)
        """
        pass


class SoftRule(Rule, ABC):
    """
    Optimization criteria that should be maximized or minimized.
    Returns a cost/penalty metric. The optimizer seeks to minimize the total weighted cost.
    """
    @abstractmethod
    def evaluate_cost(self, scenario: Scenario, schedule: ScheduleResult) -> float:
        """
        Evaluates the penalty score of this rule on the schedule.
        Returns:
            float: Cost score (higher means worse schedule quality).
        """
        pass


# ==========================================
# Concrete Hard Rule Skeleton Implementations
# ==========================================

class SatisfiesRangeRule(HardRule):
    """
    Ensures that no bus ever runs out of charge (SoC remains above the minimum safety threshold).
    """
    @property
    def rule_id(self) -> str:
        return "satisfies_range"

    @property
    def description(self) -> str:
        return "Bus battery must remain above the safety State of Charge (SoC) buffer at all times."

    def validate(self, scenario: Scenario, schedule: ScheduleResult) -> Tuple[bool, List[str]]:
        violations = []
        safety_buffer = 0.0  # Exact math constraints from assignment
        for bus_id, timeline in schedule.bus_timelines.items():
            for event in timeline.detailed_events:
                if event.end_soc_percent < safety_buffer:
                    violations.append(
                        f"Bus {bus_id} violated safety buffer: SoC reached {event.end_soc_percent:.1f}% "
                        f"during event '{event.description}' at {event.location}."
                    )
        return len(violations) == 0, violations


class NoChargerConflictRule(HardRule):
    """
    Ensures no charger is double-booked; that is, no two buses overlap on the same physical charger.
    """
    @property
    def rule_id(self) -> str:
        return "no_charger_conflict"

    @property
    def description(self) -> str:
        return "A single charger unit cannot be allocated to multiple buses simultaneously."

    def validate(self, scenario: Scenario, schedule: ScheduleResult) -> Tuple[bool, List[str]]:
        violations = []
        # Extracts charging events from detailed timelines to evaluate conflicts
        charging_events_by_station: Dict[str, list] = {}
        for bus_id, timeline in schedule.bus_timelines.items():
            for event in timeline.detailed_events:
                if event.event_type == "CHARGING":
                    # Parse station name to ID (or find matching station)
                    station_id = event.location.replace(" Stopover", "").replace(" Terminal", "").strip()
                    # Let's clean the name or find matching station
                    matched_station = next(
                        (s.station_id for s in scenario.stations if s.station_name == event.location or s.station_id == event.location), 
                        event.location
                    )
                    
                    event_data = {
                        "bus_id": bus_id,
                        "start": event.start_time_minutes,
                        "end": event.end_time_minutes,
                        "charger_id": f"{matched_station}-CH-1"  # Default dummy charger allocation
                    }
                    charging_events_by_station.setdefault(matched_station, []).append(event_data)
        
        for station_id, events in charging_events_by_station.items():
            # Check overlap between events on the same charger_id
            events_by_charger: Dict[str, list] = {}
            for e in events:
                events_by_charger.setdefault(e["charger_id"], []).append(e)
            
            for charger_id, charger_events in events_by_charger.items():
                sorted_events = sorted(charger_events, key=lambda x: x["start"])
                for i in range(len(sorted_events) - 1):
                    curr = sorted_events[i]
                    nxt = sorted_events[i+1]
                    if curr["end"] > nxt["start"]:
                        violations.append(
                            f"Charger conflict at station {station_id} ({charger_id}): "
                            f"Bus {curr['bus_id']} ({curr['start']}-{curr['end']}) "
                            f"overlaps with Bus {nxt['bus_id']} ({nxt['start']}-{nxt['end']})."
                        )
        return len(violations) == 0, violations


class NoChargeOverflowRule(HardRule):
    """
    Ensures charging events never exceed 100% capacity.
    """
    @property
    def rule_id(self) -> str:
        return "no_charge_overflow"

    @property
    def description(self) -> str:
        return "Charging events must accurately simulate charge restoration up to 100% maximum."

    def validate(self, scenario: Scenario, schedule: ScheduleResult) -> Tuple[bool, List[str]]:
        violations = []
        for bus_id, timeline in schedule.bus_timelines.items():
            for event in timeline.detailed_events:
                if event.event_type == "CHARGING" and event.end_soc_percent > 100.0:
                    violations.append(
                        f"State-of-charge overflow for Bus {bus_id} at {event.location}: "
                        f"reached {event.end_soc_percent}%."
                    )
        return len(violations) == 0, violations


# ==========================================
# Concrete Soft Rule Skeleton Implementations
# ==========================================

class MinimizeDelaysRule(SoftRule):
    """
    Penalizes schedule delay and waiting time.
    """
    @property
    def rule_id(self) -> str:
        return "minimize_delays"

    @property
    def description(self) -> str:
        return "Minimizes aggregate wait time and travel delays across the entire fleet."

    def evaluate_cost(self, scenario: Scenario, schedule: ScheduleResult) -> float:
        # Cost is directly proportional to cumulative wait/delay minutes
        return schedule.total_wait_minutes


class OperatorFairnessRule(SoftRule):
    """
    Evaluates distribution of delays between operators.
    """
    @property
    def rule_id(self) -> str:
        return "operator_fairness"

    @property
    def description(self) -> str:
        return "Encourages a fair, proportional distribution of charger access and delays across different operators."

    def evaluate_cost(self, scenario: Scenario, schedule: ScheduleResult) -> float:
        return 0.0


# ==========================================
# Registry & Engine Orchestrator
# ==========================================

class RuleRegistry:
    """
    Manages active constraints, running validation and soft-cost scoring.
    """
    def __init__(self):
        self.hard_rules: Dict[str, HardRule] = {}
        self.soft_rules: Dict[str, SoftRule] = {}
        self._register_default_rules()

    def _register_default_rules(self):
        # Register Hard constraints
        self.register_hard_rule(SatisfiesRangeRule())
        self.register_hard_rule(NoChargerConflictRule())
        self.register_hard_rule(NoChargeOverflowRule())

        # Register Soft optimization metrics
        self.register_soft_rule(MinimizeDelaysRule())
        self.register_soft_rule(OperatorFairnessRule())

    def register_hard_rule(self, rule: HardRule):
        self.hard_rules[rule.rule_id] = rule

    def register_soft_rule(self, rule: SoftRule):
        self.soft_rules[rule.rule_id] = rule

    def evaluate(self, scenario: Scenario, schedule: ScheduleResult) -> Tuple[bool, List[str], float]:
        """
        Executes active rules on the schedule payload.
        Returns:
            Tuple[bool, List[str], float]: (is_feasible, list_of_violations, total_weighted_soft_cost)
        """
        feasible = True
        violations = []
        weighted_cost = 0.0

        # 1. Hard Rule Checks
        for rule_id, rule in self.hard_rules.items():
            if scenario.enabled_rules.get(rule_id, True):
                valid, rule_violations = rule.validate(scenario, schedule)
                if not valid:
                    feasible = False
                    violations.extend(rule_violations)

        # 2. Soft Rule Penalty Evaluation
        for rule_id, rule in self.soft_rules.items():
            if scenario.enabled_rules.get(rule_id, True):
                weight = 1.0  # Default weight factor
                # Use overall, operator or individual weights from scenario to evaluate costs
                if rule_id == "minimize_delays":
                    weight = scenario.weights.individual * scenario.weights.overall
                elif rule_id == "operator_fairness":
                    weight = scenario.weights.operator * scenario.weights.overall
                
                raw_cost = rule.evaluate_cost(scenario, schedule)
                weighted_cost += raw_cost * weight

        return feasible, violations, weighted_cost
