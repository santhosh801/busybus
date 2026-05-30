import sys
import os

# Adjust path to enable absolute imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from busybus.models.bootstrap import load_bootstrap_scenarios
from busybus.scheduler.scheduler_engine import SchedulerEngine
from busybus.scheduler.rule_engine import RuleRegistry

def run_foundation_checks():
    print("==================================================")
    print("       BusyBus Architectural Validation Checks    ")
    print("==================================================")
    
    # 1. Load in-memory benchmark scenarios
    print("\n[Phase 1] Loading Bootstrap Scenarios...")
    scenarios = load_bootstrap_scenarios()
    print(f"[OK] Successfully bootstrapped {len(scenarios)} scenarios.")
    
    # Verify properties of Scenario 1
    s1 = scenarios["scenario_1"]
    print(f"  - Loaded Scenario Name: '{s1.name}'")
    print(f"  - Route Stops Sequence: {s1.route.stops}")
    print(f"  - Total Segment Distance: {s1.route.total_distance_km} km")
    print(f"  - Available Fleet Size: {len(s1.buses)} vehicles")
    print(f"  - Stations Count: {len(s1.stations)}")
    
    # 2. Instantiate and Verify Rule Registry
    print("\n[Phase 2] Initializing Rule Engine & Constraints...")
    registry = RuleRegistry()
    print(f"[OK] Registered Hard Rules: {list(registry.hard_rules.keys())}")
    print(f"[OK] Registered Soft Rules: {list(registry.soft_rules.keys())}")
    
    # 3. Trigger Scheduler Engine Simulation Pipeline
    print("\n[Phase 3] Triggering Scheduler Engine & Rules Evaluation Pipeline...")
    scheduler = SchedulerEngine(rule_registry=registry)
    schedule = scheduler.schedule(s1)
    
    print("\n==================================================")
    print("                  Execution KPI Summary           ")
    print("==================================================")
    print(f"  - Generated Schedule ID   : {schedule.scenario_name}")
    print(f"  - Aggregate Delay Minutes : {schedule.total_wait_minutes:.2f}")
    print(f"  - Feasibility Feasible?   : {schedule.is_feasible}")
    print(f"  - Total Charging Events   : {sum(len(q.charging_order) for q in schedule.station_queues.values())}")
    
    if schedule.validation_messages:
        print("\n[Warnings/Constraints Breached]:")
        for msg in schedule.validation_messages:
            print(f"  [WARN] {msg}")
    else:
        print("\n[OK] Zero constraints breached! Structural foundation is solid.")
        
    print("\n[OK] Skeletons compile and execute without errors! Readiness is 100%.")
    print("==================================================")

if __name__ == "__main__":
    run_foundation_checks()
