# BusyBus: Bus Charging Scheduler Platform

BusyBus is a configuration-driven scheduling platform built with **Python and Streamlit** to solve electric bus charging schedules between **Bengaluru and Kochi**. 

It is designed to validate physical battery constraints, prevent charger conflicts, and optimize schedules using a flexible, pluggable **Rule Engine** architecture that scales to support future rules, dynamic routing, heterogeneous fleets, and variable pricing.

---

## 🏗️ Architecture Layers

BusyBus adopts a clean, layered architecture separating domain logic, optimization strategies, validation constraints, and presentation:

1. **Scenario Layer (`busybus/models/`)**
   - Declares pure domain entities modeled in Pydantic: `Route`, `Station`, `Charger`, `Bus`, and the overarching container `Scenario`.
   - Handles serialization, automatic field validation, and boundary conditions.

2. **Scheduler Engine (`busybus/scheduler/scheduler_engine.py`)**
   - Orchestrates scenario loading, driving segments calculation, and resource allocation.
   - Evaluates constraints and compiles detailed timelines.

3. **Rule Engine (`busybus/scheduler/rule_engine.py`)**
   - Extensible structure containing `HardRule` validation (absolute constraints) and `SoftRule` scoring (weighted penalties).
   - Rules can be enabled, disabled, and weighted dynamically in the configuration scenario without modifications to the scheduler core.

4. **Output Layer (`busybus/scheduler/schedule_output.py`)**
   - Defines a rich schema representing chronological timelines for each bus, utilization timelines per charger, waiting queues, and system KPIs.

5. **Streamlit UI Layer (`busybus/ui/` & `app.py`)**
   - Modular UI views displaying:
     - Scenario Profile and Route Segment networks.
     - Journey timelines showing drive segments, charge sessions, and queues.
     - Charger allocation tables showing station utilization.

---

## 📂 Folder Structure

```text
busybus/
├── app.py                      # Main Streamlit Application Entrypoint
├── models/
│   ├── bus.py                  # Bus & Priority specs
│   ├── station.py              # Station & Charger grid
│   ├── route.py                # Route segment network
│   └── scenario.py             # Scenario aggregates & rule weights
├── scheduler/
│   ├── scheduler_engine.py     # Scheduler orchestrator
│   ├── rule_engine.py          # Pluggable validation constraints
│   └── schedule_output.py      # Output schema & KPIs
├── scenarios/
│   ├── scenario1.json          # Benchmark 1 (Base Case)
│   ├── scenario2.json          # Benchmark 2 (Heterogeneous Grid)
│   ├── scenario3.json          # Benchmark 3 (Multi-Operator Priorities)
│   ├── scenario4.json          # Benchmark 4 (Dynamic Electricity Pricing)
│   └── scenario5.json          # Benchmark 5 (Stress Test Configuration)
├── ui/
│   ├── scenario_view.py        # Scenario Visualizer component
│   ├── bus_timetable.py        # Gantt Timelines visualizer
│   └── station_queue.py        # Queue utilisation viz
└── docs/
    ├── README.md               # Quickstart & Developer Guide (this file)
    └── ARCHITECTURE.md         # Deep-dive Design & Extensibility Specification
```

---

## ⚡ Quickstart Guide

### Prerequisites
- Python 3.9 or higher
- Streamlit
- Pydantic v2

### Setup Environment
From the workspace root, install the dependencies:
```bash
pip install streamlit pydantic
```

### Launch the Application
Start the Streamlit application process:
```bash
streamlit run busybus/app.py
```
*The app is configured to load bootstrap scenarios automatically in memory to let you explore the layout and toggle active rules immediately.*

---

## 🔄 Data Flow

```mermaid
graph TD
    A[Scenario JSON / Config] -->|1. Parse via Pydantic| B(Scenario Domain Model)
    B -->|2. Feed Input| C[Scheduler Engine]
    C -->|3. Evaluate Constraints| D[Rule Engine Registry]
    D -->|Hard Rules Validation| E[Rule Engine Registry]
    D -->|Soft Rules Quality Costs| E
    C -->|4. Generate Plan| F(Schedule Output)
    F -->|5. Pipe Data| G[Streamlit Presentation Layer]
```
