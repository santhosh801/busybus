import sys
import os
import json
from typing import Dict, Any

# Adjust paths to enable absolute imports from parent directories
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from busybus.models.bootstrap import load_bootstrap_scenarios
from busybus.models.validation import ScenarioValidator
from busybus.scheduler.scheduler_engine import SchedulerEngine
from busybus.scheduler.rule_engine import RuleRegistry

def run_all_scenarios_validation():
    print("==================================================================")
    print("                 BUSYBUS FINAL VALIDATION RUNNER                  ")
    print("==================================================================")
    
    # 1. Load in-memory benchmark scenarios
    print("\n[Phase 1] Loading Scenario Configurations...")
    try:
        scenarios = load_bootstrap_scenarios()
        print(f"[SUCCESS] Loaded {len(scenarios)} scenarios from json files.")
    except Exception as e:
        print(f"[FAIL] Error loading bootstrap scenarios: {e}")
        sys.exit(1)
        
    validation_results = {}
    
    registry = RuleRegistry()
    scheduler = SchedulerEngine(rule_registry=registry)
    
    # 2. Iterate and validate each scenario
    for i in range(1, 6):
        key = f"scenario_{i}"
        scenario = scenarios.get(key)
        if not scenario:
            print(f"[FAIL] Scenario {i} not found in loaded configurations.")
            continue
            
        print(f"\n--- [Scenario {i}] {scenario.name} ---")
        print(f"  Description: {scenario.description}")
        print(f"  Stops: {scenario.route.stops}")
        print(f"  Buses: {len(scenario.buses)} | Stations: {len(scenario.stations)} | Operators: {len(scenario.operators)}")
        
        # Scenario schema structural checks
        is_valid, errors = ScenarioValidator.validate_scenario(scenario)
        if not is_valid:
            print(f"  [ERROR] Schema Validation Failed!")
            for err in errors:
                print(f"    - {err}")
        else:
            print("  [OK] Schema Validation Passed successfully.")
            
        # Run scheduler execution
        try:
            schedule = scheduler.schedule(scenario)
            print("  [OK] Scheduler Engine Executed successfully.")
            
            # Check results
            total_wait = schedule.total_wait_minutes
            is_feasible = schedule.is_feasible
            violations = schedule.validation_messages
            
            print(f"  - Total Wait Minutes: {total_wait:.2f} mins")
            print(f"  - Feasible: {is_feasible}")
            
            charging_events_count = 0
            for bus_id, timeline in schedule.bus_timelines.items():
                charge_stops = len(timeline.charging_stops)
                charging_events_count += charge_stops
                print(f"    * Bus {bus_id} ({timeline.departure_time}m depart): arrived {timeline.arrival_time:.1f}m, wait {timeline.wait_time:.1f}m, stops: {timeline.charging_stops}")
            
            if violations:
                print("  - Rule Violations/Warnings:")
                for violation in violations:
                    print(f"    [WARN] {violation}")
                    
            validation_results[key] = {
                "name": scenario.name,
                "schema_valid": is_valid,
                "schema_errors": errors,
                "scheduler_success": True,
                "is_feasible": is_feasible,
                "total_wait_minutes": total_wait,
                "charging_events_count": charging_events_count,
                "violations": violations
            }
            
        except Exception as ex:
            print(f"  [CRASH] Scheduler execution threw an exception: {ex}")
            validation_results[key] = {
                "name": scenario.name,
                "schema_valid": is_valid,
                "schema_errors": errors,
                "scheduler_success": False,
                "is_feasible": False,
                "crash_error": str(ex)
            }
            
    # Generate a validation report dictionary for structured serialization
    print("\n==================================================================")
    print("                   VALIDATION RUN SUMMARY                         ")
    print("==================================================================")
    all_passed = True
    for key, res in validation_results.items():
        status = "PASSED" if (res.get("schema_valid") and res.get("scheduler_success")) else "FAILED"
        print(f"{res['name']}: {status}")
        if status == "FAILED":
            all_passed = False
            
    print("\nWriting validation report details...")
    # Write json file with raw data
    report_path = os.path.join(parent_dir, "busybus_validation_report.json")
    with open(report_path, "w") as f:
        json.dump(validation_results, f, indent=2)
    print(f"Validation raw report written to {report_path}")
    
    if all_passed:
        print("\nALL SCENARIOS SUCCESSFULLY LOADED, SCHEDULED, AND VALIDATED!")
    else:
        print("\nSCENARIO VALIDATION DETECTED FAILURES.")
        
    return all_passed

if __name__ == "__main__":
    success = run_all_scenarios_validation()
    sys.exit(0 if success else 1)
