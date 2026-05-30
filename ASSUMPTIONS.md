# BusyBus - System, Physical & Domain Assumptions

This document lists the assumptions established during the design and implementation of the BusyBus Charging Scheduler.

---

## 1. Business Assumptions
Business assumptions define the operational rules and transport policies governing fleet scheduling:
- **Contractual Priorities:** Operator priority weights (e.g., KPN vs. FlixBus) represent binding contractual agreements. In charging queues, higher-priority buses are allowed to charge before lower-priority ones.
- **Fixed Delay Cost Penalties:** Soft-cost penalty weights for delays are linear. Every minute of bus queuing delay incurs an identical cost multiplier, regardless of whether it occurs early in the morning or late at night.
- **Stops are Safe Havens:** Stops A, B, C, and D are assumed to be secure and capable of holding queued buses without local parking limits.
- **Single-Segment Routes:** Buses depart from their origin, travel along the specified corridor stopping only at scheduled charging stations, and terminate at their destination without dynamic rerouting or intermediate passenger stops.

---

## 2. Technical Assumptions
Technical assumptions cover the design, execution, and data architecture of the software:
- **Pydantic Model Integrity:** The scenario configuration files are assumed to be well-formed JSON that matches the Pydantic schemas. Structural errors (e.g., missing stops or negative coordinates) are caught by the `ScenarioValidator` before execution.
- **Single-Port Station Representation:** Although the Pydantic data models include a `charger_count` integer, the current simulation engine models a single physical port per station. The active simulation queues and schedules buses sequentially under a single port.
- **Zero Overhead Events:** Moving in or out of a charging queue, plugging in a vehicle, and establishing a grid connection are assumed to take 0 minutes of station capacity.
- **Universal Charging Port Standards:** All charging ports are assumed to deliver identical power output (`charger_capacity`), with no compatibility issues across different bus battery types.

---

## 3. Simulation Assumptions
Simulation assumptions establish the physical boundaries and mathematical models of the highway transit network:
- **Constant Travel Speed:** Buses travel at a constant average speed (e.g., 60 km/h) across all road segments. Local traffic, traffic lights, and seasonal road delays are ignored.
- **Linear Battery Depletion:** State of Charge (SoC) drops linearly with travel distance. Motor efficiency, driver behavior, auxiliary systems (like air conditioning), and road gradients are assumed to have no impact on energy consumption.
- **Instantaneous 100% Recharge:** Any charging stop lasts exactly 25 minutes and resets the bus's State of Charge back to 100%, regardless of its SoC when entering the charger.
- **Zero Ambient Battery Drain:** Buses do not experience self-discharge or energy loss while waiting in queue at charging stations.
- **100% Infrastructure Reliability:** Grid chargers and station infrastructure maintain 100% operational uptime. Charger hardware failures, maintenance delays, and grid power outages are ignored.
- **Perfect Weather Conditions:** Battery consumption and charging rates are modeled under lab conditions, ignoring the effects of extreme hot or cold temperatures on battery efficiency.
