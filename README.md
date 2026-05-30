# BusyBus - Bus Charging Scheduler

## 1. Project Overview
BusyBus is a high-fidelity, completely configuration-driven Bus Charging Scheduler designed to optimize electric bus transit fleet operations. The system is engineered to model and schedule a fleet of electric buses operating on a regional highway corridor, dynamically planning their charging stops, resolving queue contentions at grid stations, and enforcing physical and mathematical battery boundaries.

---

## 2. Problem Statement
Regional electric transit faces significant operational constraints:
- **Range vs. Route Disparity:** Electric buses have a maximum travel range of **240 km**, but must complete a regional transit route of **540 km** (e.g., between Bengaluru and Kochi).
- **Physical Grid Contention:** There are intermediate charging stops (Stations A, B, C, D) along the corridor. However, charging bays have limited grid ports. When multiple buses converge on a single stop simultaneously, severe bottleneck delays occur.
- **Priority Differentiation:** Different fleet operators (e.g., KPN, FreshBus, FlixBus) have contractual priority differences. Simply scheduling chargers using a greedy or first-come-first-served approach leads to excessive delays for high-priority express fleets and creates range feasibility failures due to waiting times.

---

## 3. Solution Overview
BusyBus implements an **Adaptive Hybrid Strategy** that mathematically schedules the transit network:
1. **Mathematical Feasibility Discovery:** Uses Depth-First Search (DFS) pathfinding to dynamically locate every mathematically valid combination of stopovers satisfying battery range constraints for each bus.
2. **Chronological Simulation (Event Loop):** Evaluates all potential plans and executes a discrete-event Priority Queue simulation. Buses are dispatched dynamically and queued at intermediate charging stations.
3. **Decoupled Business Rules:** A Rule Engine evaluates the simulation timeline output against hard constraints (range preservation, double-booking prevention, overflow limits) and soft penalties (minimizing fleet delay, operator fairness) to score schedule quality.
4. **Deterministic Queue Resolution:** Contention is resolved via operator-specific weights inside min-heap queues, ensuring high-priority buses charge first while maintaining network safety.

---

## 4. Architecture Overview
The system is constructed with a highly decoupled, layered architecture:
- **Scenario Layer:** Represents all inputs—route segments, geographical stop coordinates, charging port capacities, operators, and constraints—natively loaded from JSON files into strongly-typed Pydantic domain models.
- **Scheduler Engine:** Combines the DFS path generator and the event-driven simulator to trace timeline events (departures, arrivals, charge requests, queue waits, charging execution).
- **Rule Engine:** Implements the Strategy pattern. Decouples physical/mathematical laws (Hard Rules) from scheduling score metrics (Soft Rules).
- **UI Layer:** A single-page interactive Streamlit Reviewer Dashboard visualizing timetables, interactive queue states, active scenarios, and logical explanations.

---

## 5. Technology Stack
- **Python (v3.10+):** Core development language.
- **Streamlit:** Single-page reactive application dashboard.
- **Pydantic:** Robust, runtime type validation and JSON serialization/deserialization.
- **Standard Library:** Uses `heapq` for priority-queue discrete-event simulation, `logging` for diagnostic logs, and `unittest` for validation test frameworks.

---

## 6. Installation Steps
1. Ensure Python 3.10 or higher is installed on your local operating system.
2. Clone the repository and navigate to the project root directory:
   ```bash
   cd TRAVELA
   ```
3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## 7. Local Setup
Verify that python is accessible in your environment:
```bash
python --version
```
Confirm the directory layout matches the specified repository structure, and that all five preconfigured benchmark scenarios are present in `busybus/scenarios/`.

---

## 8. Running the Application
To run the Streamlit Reviewer dashboard locally, execute:
```bash
streamlit run busybus/app.py
```
This starts the local web server and opens the dashboard in your default browser, typically at:
`http://localhost:8501`

---

## 9. Running Validation Tests
To run the automated validation test suites, execute the following commands in the workspace root directory:

### Run Foundation Integration Tests:
```bash
python busybus/test_foundation.py
```

### Run Comprehensive Multi-Scenario Validator:
```bash
python busybus/validate_scenarios.py
```

---

## 10. Scenario System Explanation
The system is entirely configuration-driven. Every element is externalized in JSON scenario files (`busybus/scenarios/scenario*.json`). The JSON configuration maps:
- `route`: The ordered sequence of geographic stops and the precise physical distance/average speed of each connecting road segment.
- `stations`: List of physical stops, their geographic route position, and active charging port count.
- `operators`: Dynamic priority weight assignments for each transport provider.
- `buses`: Dynamic properties for individual buses (direction, departure offset, initial SoC, battery capacity, custom range override).
- `constraints`: System-wide settings (global battery range, charge duration, average travel speed, charging capacity).
- `weights`: Coefficients indicating the comparative importance of individual delay, operator priority, and overall stops.
- `enabled_rules`: Individual toggle keys to enable or disable specific rules in the validation engine.

---

## 11. How To Add A New Scenario
1. Navigate to the scenario directory `busybus/scenarios/`.
2. Duplicate an existing JSON file, such as `scenario1.json`, and name it `scenario6.json`.
3. Modify its attributes: adjust bus departure offsets, append custom vehicles, or reconfigure segment lengths.
4. Save the file.
5. Open `busybus/models/bootstrap.py` and modify `load_bootstrap_scenarios()` to include a loop range or an explicit file mapping for the new scenario:
   ```python
   # Inside busybus/models/bootstrap.py:
   for i in range(1, 7): # Extend range to 7 to load scenario6.json
   ```
6. The Streamlit selector dropdown will automatically load your new scenario.

---

## 12. How To Change Weights
To shift the optimization goals of the scheduling algorithm without altering source code:
1. Open the target scenario JSON file (e.g., `scenario4.json`).
2. Locate the `"weights"` config block:
   ```json
   "weights": {
     "individual": 1.0,
     "operator": 3.0,
     "overall": 1.0
   }
   ```
3. Increase `"operator"` to prioritize operator contractual agreements during conflicts, or increase `"individual"` to heavily penalize travel delay times.
4. Reload the scenario in the Streamlit app. The scheduler dynamically adjusts path choices based on the new weights.

---

## 13. How To Add A New Rule
The rule engine leverages the Strategy pattern, permitting clean modular rules:
1. Open `busybus/scheduler/rule_engine.py`.
2. To create a **Hard Constraint** (absolute pass/fail), define a class that inherits from `HardRule`:
   ```python
   class CustomDriverRestRule(HardRule):
       @property
       def rule_id(self) -> str:
           return "driver_rest_rule"
       @property
       def description(self) -> str:
           return "Enforces statutory rest breaks during long routes."
       def validate(self, scenario: Scenario, schedule: ScheduleResult) -> Tuple[bool, List[str]]:
           # Implement timeline event duration audits...
           return True, []
   ```
3. Register your new rule class inside the `RuleRegistry` `__init__` constructor:
   ```python
   self.register_hard_rule(CustomDriverRestRule())
   ```
4. Add the `"driver_rest_rule": true` toggle key to the `"enabled_rules"` block in your scenario JSON files.

---

## 14. Project Structure
```
TRAVELA/
├── README.md                      # Professional Project Documentation
├── ARCHITECTURE.md                # System Architecture & Design Rationale
├── INTERVIEW_DEFENSE.md           # Engineering Q&A and Decision Defense
├── ASSUMPTIONS.md                 # System Physical & Domain Assumptions
├── requirements.txt               # Project Core Dependencies
│
└── busybus/
    ├── app.py                     # Streamlit Dashboard UI Main Entry point
    ├── test_foundation.py         # Original Architectural Integration Test suite
    ├── validate_scenarios.py      # Multi-scenario validation suite & runner
    │
    ├── models/                    # Pydantic Declarative Core Domain Models
    │   ├── bootstrap.py           # Loads in-memory configurations
    │   ├── bus.py                 # Bus constraints schema
    │   ├── loader.py              # JSON loader utility
    │   ├── route.py               # Path segments & distances
    │   ├── scenario.py            # Aggregate Scenario configuration
    │   ├── station.py             # Stations & grid port metrics
    │   └── validation.py          # Scenario structural schema validations
    │
    ├── scheduler/                 # Mathematical & Algorithmic Core
    │   ├── rule_engine.py         # Strategy-driven Rule Registry
    │   ├── schedule_output.py     # Output models and timeline metrics
    │   └── scheduler_engine.py    # DFS Pathing & Discrete-event Simulator
    │
    ├── ui/                        # UI Streamlit Sub-views
    │   ├── bus_timetable.py       # Renders timelines, events, and SoC states
    │   ├── explanation_view.py    # Renders mathematical & logical details
    │   ├── scenario_view.py       # Renders parameters and loaded metadata
    │   └── station_queue.py       # Renders queue logs and charging order
    │
    └── scenarios/                 # External Scenario JSON configuration files
        ├── scenario1.json         # Scenario 1 - Even Spacing
        ├── scenario2.json         # Scenario 2 - Bunched Start
        ├── scenario3.json         # Scenario 3 - Asymmetric Load
        ├── scenario4.json         # Scenario 4 - Operator Heavy
        └── scenario5.json         # Scenario 5 - Worst Case Convergence
```

---

## 15. Assumptions
Refer to `ASSUMPTIONS.md` for a highly granular inventory of all physical, technological, and simulation boundary bounds established for the scheduler.

---

## 16. Future Improvements
Refer to the dedicated **Future Extensibility** section inside `ARCHITECTURE.md` to review systematic strategies for scaling the grid, charging dynamics, electricity cost parameters, and driver shift constraints.
#   b u s y b u s  
 #   b u s y b u s  
 #   b u s y b u s  
 