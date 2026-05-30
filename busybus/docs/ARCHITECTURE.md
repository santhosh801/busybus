# BusyBus Architecture & Technical Design Specification

BusyBus is a **configuration-driven scheduling platform** designed to orchestrate charging slot allocations for electric bus routes. Below is the comprehensive architectural overview detailing how the software layers decouple domain constraints from execution engines to support unlimited future expansions without code rewrites.

---

## 🏛️ Component Responsibilities

The system is separated into five highly isolated layers:

| Layer | Module | Responsibility |
| :--- | :--- | :--- |
| **Presentation** | `app.py`, `ui/` | Renders user controls, processes rule toggles, displays chronological Gantt timelines, metrics boards, and station queue sheets. It contains **no scheduling business logic**. |
| **Scheduler Engine** | `scheduler/scheduler_engine.py` | Orchestrates simulation phases. Feeds scenario definitions, invokes chargers assignment heuristics, resolves temporal slot conflicts, evaluates rules, and packages final outputs. |
| **Rule Engine** | `scheduler/rule_engine.py` | Isolates validation constraints. Houses all hard constraints (battery limits, charging physical constraints) and soft cost constraints (optimisation functions) in pluggable classes. |
| **Output Layer** | `scheduler/schedule_output.py` | Declares the final serializable contract representing timelines, utilization blocks, queuing delays, and KPIs. |
| **Scenario Layer (Models)** | `models/` | Models core entities (`Bus`, `Station`, `Route`, `Charger`, `Scenario`) using strict Pydantic V2 typing, ensuring correct runtime data ingestion. |

---

## ⚡ Pluggable Rule Engine & Extensibility Model

The core value of BusyBus lies in its ability to support changes in business parameters without rewriting the scheduler. This is achieved using the **Registry & Strategy Pattern**:

### How Extensibilities are Handled:

1. **Additional Charging Stations & Routes**:
   - Stations and Routes are treated strictly as graph data. The `Route` model represents stops as ordered vertices, and `segments` represent weighted directed edges. To add stations or modify routes, we simply expand the JSON file parameters. The engine automatically updates driving and node transition times.

2. **Multiple Chargers per Station**:
   - The `Station` model owns a list of `Charger` objects. The `NoChargerConflictRule` checks slots per individual `charger_id` instead of station-level locks, allowing the scheduler to distribute charging events across multiple chargers dynamically.

3. **Heterogeneous Battery capacities & ranges**:
   - Replaced fixed constants with attributes bound to individual `Bus` instances (`max_range_km` and `battery_capacity_kwh`). The scheduler dynamically calculates consumption rate (`consumption_rate_kwh_per_km`) for each bus.

4. **Operator Priorities**:
   - A soft rule `OperatorFairnessRule` accesses `operator_id` and `priority_level` attributes of the `Bus`. It applies penalty weights based on the class of the bus (e.g. VIP buses suffer a heavy penalty weight if delayed), forcing the optimization engine to prioritize their charging allocations.

5. **Electricity Pricing & Driver Shift Rules (Future Rules)**:
   - To add an electricity pricing constraint, a developer simply writes a class implementing `SoftRule`:
     ```python
     class PeakPricingRule(SoftRule):
         def evaluate_cost(self, scenario: Scenario, schedule: ScheduleOutput) -> float:
             # Look up charging event times vs peak price periods in scenario
             ...
     ```
     They register it in `RuleRegistry`. No changes are required in `SchedulerEngine` or `app.py`.

---

## 🔄 Core Data Flow Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User as Streamlit UI
    participant App as app.py
    participant SE as SchedulerEngine
    participant RE as RuleRegistry
    participant SO as ScheduleOutput

    User->>App: Clicks "Run Charging Scheduler"
    Note over App: Ingests Scenario and Sidebar Rules Weights
    App->>SE: scheduler.schedule(scenario)
    Note over SE: Pre-validates models & runs chronological simulator
    SE->>RE: evaluate(scenario, proposed_schedule)
    loop Active Hard Constraints
        RE->>RE: validate(SatisfiesRange)
        RE->>RE: validate(NoChargerConflict)
    end
    loop Active Soft Optimization Constraints
        RE->>RE: evaluate_cost(MinimizeDelays)
        RE->>RE: evaluate_cost(OperatorFairness)
    end
    RE-->>SE: Returns (IsFeasible, ViolationsList, TotalWeightedCost)
    Note over SE: Packages results, validation alerts, & KPIs
    SE-->>App: Returns compiled ScheduleOutput object
    App->>User: Renders Timelines, Queue Cards, and KPI boards
```

---

## 📌 Critical Assumptions Made

1. **Linear Battery Discharge**:
   - The consumption rate of a bus is assumed to be linear: energy consumed = $distance \times (battery\_capacity / max\_range)$. Real-world non-linear energy variables (like passenger load, weather, or highway gradients) are ignored but can be modeled by adding dynamic segment consumption multipliers.

2. **Full Charge Policy**:
   - Every charging event is assumed to take exactly the configured scenario duration (e.g. 25 minutes) and always restores the battery to 100%. If partial charging is introduced, the `NoChargeOverflowRule` and `NoChargerConflictRule` support varying event durations naturally.

3. **Deterministic Driving Times**:
   - Bus travel times are strictly calculated based on the route's segments: $time = distance / segment\_average\_speed$. Real-time traffic delays are represented as zero-variance averages.

4. **In-Memory State**:
   - No scheduling state persists beyond the session lifecycle. Streamlit session state is the single source of truth for active scenario configurations and active scheduler outputs.

---

## 🚀 Prompt 2 Readiness Assessment

The project skeleton is **100% prepared** to receive functional scheduling logic:
- All domain models are declared and fully validated via Pydantic.
- Pre-compilation import paths are structured properly with `sys.path` patches.
- The UI framework registers rule checkboxes, soft weights sliders, and page tab navigation.
- The Rule Engine establishes concrete validation boundaries for `Range`, `Conflict`, and `Overflow`.
- The Scheduler Engine generates structured in-memory mock data to verify dashboard visualization, allowing you to instantly swap in the solver in Prompt 2.
