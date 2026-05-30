# BusyBus System Architecture & Design Rationale

This document outlines the architectural blueprints, algorithmic rationales, systems-level data flows, and extensibility framework for the **BusyBus Charging Scheduler**.

---

## 1. Architectural Strategy & Design Rationales

### Why This Scheduling Approach Was Chosen
Traditional transit scheduling typically relies on static heuristic lookups or strict rule-based greedy algorithms. We chose a **Hybrid Adaptive Optimization** framework:
- **Pre-Filtering + Discrete-Event Simulation:** By combining an upfront mathematical path generator with a detailed physical simulator, we enforce physical range bounds statically, while letting dynamic scheduling conflicts resolve themselves dynamically through simulation events.
- **Decoupled Scoring:** It separates the generation of physical paths from the business-specific prioritization criteria. This ensures that changes to the operator priority levels or wait penalties do not affect physical safety.

### Why Chronological Event Simulation Was Selected
Standard batch schedulers struggle with overlapping temporal bottlenecks. 
- **Discrete-Event Simulation (DES)** uses a chronological min-heap queue to model real-world state transitions over time.
- **Accurate Bottleneck Tracking:** DES tracks exactly when each charger is occupied and when it becomes free, naturally simulating physical wait-queues and resolving charger conflicts deterministically based on active system rules.

### Why DFS Candidate Generation Was Selected
Electric bus routing has a strict physical barrier: running out of battery charge.
- **Upfront Pruning:** A Depth-First Search (DFS) traversal computes all mathematically valid combinations of intermediate stations for each bus before simulation.
- **Search Space Reduction:** Pre-filtering invalid charging sequences prevents the simulator from exploring paths that violate range constraints, ensuring that only feasible charging sequences are scheduled.

### Why a Rule Engine Was Introduced
- **Strategy Pattern Integration:** Business logic, grid limits, and contractual agreements are encapsulated into distinct `HardRule` and `SoftRule` classes.
- **Extensible Validation:** Adding new business constraints (such as driver rest periods or battery degradation) only requires registering a new class in the registry, keeping the main simulator code clean and robust.

### Why Scenarios Are Configuration-Driven
- **No Hardcoded Magic Numbers:** Station coordinates, route segment distances, bus battery profiles, and operator weights are completely defined in JSON.
- **Zero-Code Tuning:** Engineers can tune scheduler behavior, simulate new traffic levels, or test high-priority express dispatches without compiling or modifying the Python application.

---

## 2. System Layer Architecture

The platform is structured into five highly cohesive, loosely coupled layers:

```
┌─────────────────────────────────────────────────────────┐
│                       UI Layer                          │
│        (Streamlit Dashboard / Vertical Sub-Views)       │
└────────────────────────────┬────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────┐
│                    Scheduler Engine                     │
│      (DFS Path Planner / Event Timeline Generator)      │
└────────────────────────────┬────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────┐
│                    Simulation Engine                    │
│      (Chronological Min-Heap DES / Queue Handler)       │
└────────────────────────────┬────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────┐
│                       Rule Engine                       │
│        (Pluggable Hard Rules & Soft Penalties)          │
└────────────────────────────┬────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────┐
│                     Scenario Layer                      │
│     (Pydantic Domain Schema & Structural Validation)     │
└─────────────────────────────────────────────────────────┘
```

- **Scenario Layer:** Loads external JSON configurations and enforces type safety and consistency checks (e.g., catching duplicate bus IDs or unmapped route segments) via Pydantic model validators.
- **Scheduler Engine:** Directs the operational pipeline. It calculates stop distances, maps DFS candidate paths, coordinates the simulation run, and delivers the finalized `ScheduleResult`.
- **Simulation Engine:** Evaluates selected paths chronologically. Manages transit events (`DEPART`, `ARRIVE`, `REQUEST_CHARGE`, `PROCESS_QUEUE`) and calculates precise wait timelines.
- **Rule Engine:** Evaluates the generated schedule against registered hard rules (range limits, charger conflicts, overflow limits) and soft penalty cost metrics.
- **UI Layer:** Implements a reactive, vertical single-page design in Streamlit, presenting input summaries, bus timetables, queue logs, and optimization details.

---

## 3. Dynamic System Flow Diagrams

### Data Flow Diagram
This diagram traces the flow of scenario data from JSON configuration to UI rendering:

```mermaid
graph TD
    JSON[JSON Scenario Files] -->|Load JSON| Loader[Scenario Loader]
    Loader -->|Instantiate Pydantic Models| Pydantic[Scenario Pydantic Model]
    Pydantic -->|Structural Diagnostics| Validator[Scenario Validator]
    Validator -->|Success| Scheduler[Scheduler Engine]
    Scheduler -->|Execute Simulation| Simulator[Simulation Engine]
    Simulator -->|Generate Timeline| RuleEngine[Rule Engine Evaluation]
    RuleEngine -->|Compute Feasibility & Cost| FinalResult[ScheduleResult Payload]
    FinalResult -->|Render Data| UI[Streamlit UI Components]
```

### Scheduler Flow Diagram
This diagram visualizes the hybrid scheduling pipeline:

```mermaid
graph TD
    Start([Start Scheduling]) --> CalDist[Calculate Cumulative Stop Distances]
    CalDist --> DFS[Generate Valid Charging Paths via DFS]
    DFS --> ScorePlans[Estimate Congestion & Score Plans via Hybrid Algorithm]
    ScorePlans --> SelectBest[Assign Lowest-Cost Plan to each Bus]
    SelectBest --> InitSim[Initialize Discrete-Event Simulation Loop]
    InitSim --> SimLoop{Events in Queue?}
    SimLoop -->|Yes| PopEvent[Pop Event from Heap]
    PopEvent --> ProcessEvent[Execute Event Transitions]
    ProcessEvent --> SimLoop
    SimLoop -->|No| Rules[Evaluate Rules Registry]
    Rules --> BuildResult[Build Feasible ScheduleResult]
    BuildResult --> End([Return ScheduleResult])
```

### Rule Evaluation Flow
This diagram details the sequence of rule audits:

```mermaid
graph TD
    StartEval[Start Evaluation] --> InitCheck[Initialize cost = 0, is_feasible = True]
    InitCheck --> HardCheck{Hard Rules Enabled?}
    
    HardCheck -->|Yes| SatisfiesRange[Auditing SatisfiesRangeRule]
    SatisfiesRange --> NoConflict[Auditing NoChargerConflictRule]
    NoConflict --> NoOverflow[Auditing NoChargeOverflowRule]
    
    NoOverflow --> FeasibleTest{Any breaches?}
    FeasibleTest -->|Yes| SetInfeasible[Set is_feasible = False & record violations]
    FeasibleTest -->|No| SoftCheck
    SetInfeasible --> SoftCheck
    
    HardCheck -->|No| SoftCheck[Soft Rules Evaluation]
    
    SoftCheck --> MinimizeDelays[Evaluate MinimizeDelaysRule]
    MinimizeDelays --> OperatorFairness[Evaluate OperatorFairnessRule]
    OperatorFairness --> AccumulateCost[Multiply by Scenario Weight Coefficients]
    
    AccumulateCost --> FinishEval[Return: is_feasible, violations, weighted_cost]
```

### Conflict Resolution Flow
This diagram details the priority resolution when multiple buses converge on a charger:

```mermaid
graph TD
    Arrive[Bus Arrives at Station] --> NeedsCharge{Is Station in Bus Plan?}
    NeedsCharge -->|No| DepartDirect[Dispatch DEPART event immediately]
    
    NeedsCharge -->|Yes| ReqCharge[Push REQUEST_CHARGE Event]
    ReqCharge --> PushQueue[Push Bus to Station Queue Heap]
    
    PushQueue --> QueueSort[Sort Heap by negative operator_weight, then arrival_time]
    QueueSort --> TriggerProcess[Trigger PROCESS_QUEUE Event]
    
    TriggerProcess --> ChargerFree{Is Charger Free?}
    ChargerFree -->|No| WaitQueue[Remain in Heap until charger is free]
    
    ChargerFree -->|Yes| PopPriority[Pop Highest Priority Bus from Queue]
    PopPriority --> CalculateWait[Calculate Wait Time & Insert WAITING Event]
    CalculateWait --> StartCharging[Execute CHARGING Event for 25 mins]
    StartCharging --> ReleaseCharger[On Complete: Update occupied_until & Release Port]
    ReleaseCharger --> TriggerNextProcess[Trigger PROCESS_QUEUE for remaining queue]
```

---

## 4. Future Extensibility Documentation

This section details how the architecture handles expansions across ten anticipated operational changes.

### 1. Additional Stations
- **Why it may occur:** The regional transit network expands, adding new intermediate stops along the corridor.
- **How the architecture handles it:** Simply append a new stop to the `"route"` stops sequence and define its geography in the `"stations"` array inside the scenario JSON. The DFS pathfinder mathematically tracks distances using the station’s `route_position` float, accommodating new stops without core code changes.

### 2. Multiple Chargers
- **Why it may occur:** High-traffic stops upgrade their grid capacity to support multiple concurrent charging bays.
- **How the architecture handles it:** The `Station` model already includes a `charger_count` integer. In the `SimulationEngine` (`_run_chronological_simulation`), the current single `occupied_until` timestamp can be replaced with a list of size `charger_count` tracking when each charger becomes free. This allows the simulator to dispatch up to `N` buses concurrently.

### 3. Additional Operators
- **Why it may occur:** New regional transport companies join the network under contractual priority agreements.
- **How the architecture handles it:** Simply append a new operator object to the `"operators"` list in the scenario JSON (declaring its ID, name, and priority weight). The simulation queue inherently sorts buses using these dynamic weights, accommodating new operators automatically.

### 4. Additional Routes
- **Why it may occur:** The scheduler expands to manage distinct parallel routes or intersecting highway corridors.
- **How the architecture handles it:** The `Route` model is a decoupled Pydantic class. The route sequence is passed dynamically to the pathfinder. Adding multiple routes is supported by configuring multiple routes in the scenario or passing distinct route identifiers to the simulator.

### 5. Priority Buses
- **Why it may occur:** VIP, express, or delayed buses require immediate charging bypass regardless of general operator weight.
- **How the architecture handles it:** The `Bus` model has a `priority_level` integer. The `SimulationEngine`'s priority queue comparator can be updated to sort first by `bus.priority_level` and then by `operator.priority_weight`, allowing specific vehicles to bypass queues.

### 6. Electricity Pricing
- **Why it may occur:** Charging during peak-demand hours is expensive, requiring time-of-use cost optimization.
- **How the architecture handles it:** A developer can write an `ElectricityCostRule(SoftRule)`. This rule maps the start and end times of `CHARGING` timeline events against peak-hour rates to apply financial penalties to expensive schedules, optimizing charging times.

### 7. Driver Shift Rules
- **Why it may occur:** Statutory rules require drivers to take rest breaks (e.g., 15 minutes after 4 hours of driving).
- **How the architecture handles it:** Write a `DriverShiftRule(HardRule)`. It iterates through the chronological `DRIVING` events in each bus's timetable. If a continuous driving stretch exceeds the limit without a `WAITING` or `CHARGING` block, it flags the schedule as infeasible (`is_feasible = False`).

### 8. Battery Variations
- **Why it may occur:** The fleet introduces next-generation buses with larger batteries or varying efficiency rates.
- **How the architecture handles it:** The `Bus` model already supports overriding global defaults with specific fields: `battery_capacity_kwh`, `max_range_km`, and `initial_soc_percent`. The DFS and simulation engines use these individual bus properties, enabling heterogeneous fleet scheduling.

### 9. Traffic Models
- **Why it may occur:** Real-world traffic congestion causes segment travel times to vary dynamically throughout the day.
- **How the architecture handles it:** The segment data model in the JSON can be extended to include time-of-day speed multipliers (e.g., peak-hour congestion factors). The simulation engine's travel time calculation can then query these factors based on the current simulation time.

### 10. Dynamic Travel Speeds
- **Why it may occur:** Adverse weather or localized speed restrictions alter bus speeds on specific route segments.
- **How the architecture handles it:** The route segment model defines an `average_speed_kmh` float. Adjusting this value in the scenario JSON dynamically recalculates segment travel times in the simulator without requiring modifications to the scheduling logic.
