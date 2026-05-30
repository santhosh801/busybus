# BusyBus - Interviewer Defense & Technical Q&A Preparation

This guide provides technically strong, concise, and structured answers to potential interviewer questions regarding the design, algorithms, and engineering choices in the BusyBus Charging Scheduler.

---

### Q1: Why this architecture?
**Answer:** The architecture uses a **decoupled, layered design** based on the Strategy Pattern. It separates the domain models (Scenario Layer), candidate path generation (Scheduler Engine), simulation timeline generation (Simulation Engine), and constraint evaluation (Rule Engine). This separation ensures that physical constraints, business logic, data definitions, and UI visualizations do not share responsibilities. We can modify or replace the UI, change prioritization rules, or update charging parameters without crashing the core scheduling loop.

---

### Q2: Why DFS?
**Answer:** Electric buses operate under a strict physical constraint: they must not run out of battery during transit. Depth-First Search (DFS) is used as a **pre-filtering mathematical pathfinder** to map all valid combinations of charging stops that satisfy range limits before starting the simulation. This pre-filtering prunes the search space, ensuring the simulation engine only evaluates physically feasible paths and preventing range violations.

---

### Q3: Why event simulation?
**Answer:** Static timetabling struggles to model overlapping temporal bottlenecks, such as multiple buses arriving at a single charger simultaneously. **Discrete-Event Simulation (DES)** with a chronological min-heap queue processes events (`DEPART`, `ARRIVE`, `REQUEST_CHARGE`, `PROCESS_QUEUE`) as they occur. This approach models wait times and charging queues dynamically, reflecting real-world physical and temporal delays.

---

### Q4: Why not a simple greedy scheduler?
**Answer:** A simple greedy scheduler (which assigns the first available charging slot to the first bus that requests it) fails under heavy contention. It cannot anticipate downstream bottleneck conflicts and ignores contractual operator weights. This can lead to high-priority express fleets facing long delays and can cause range feasibility violations. Our hybrid approach pre-calculates downstream waits and resolves queue priority using operator weights, outperforming greedy heuristics.

---

### Q5: Why not OR-Tools?
**Answer:** While Google OR-Tools is effective for static Mixed-Integer Linear Programming (MILP), it has limitations for dynamic transit scheduling:
1. **Dynamic Queuing Contention:** Modeling physical, time-dependent queues and priority contention in linear equations is mathematically complex.
2. **Dynamic Constraints:** Incorporating complex business rules (like operator priorities) requires extensive formulation changes.
Discrete-event simulation offers a more natural, flexible, and scalable way to model physical system dynamics.

---

### Q6: Why Streamlit?
**Answer:** Streamlit allows for the rapid development of interactive, data-native interfaces using pure Python. It eliminates the need to build REST APIs, coordinate React components, or manage complex state hooks, allowing us to focus development efforts on the core algorithmic, mathematical, and simulation logic.

---

### Q7: Why JSON scenarios?
**Answer:** Defining scenarios in JSON keeps the application **completely configuration-driven**. It separates the scheduling engine from specific parameters. Station locations, charger counts, route distances, bus battery profiles, and soft weight coefficients are loaded dynamically. This allows us to tune optimizer goals or introduce new fleet configurations without modifying or compiling the source code.

---

### Q8: How would you add a station?
**Answer:** Simply append a new station object to the `"stations"` array and add its stop name to the `"route"` stops sequence in the scenario JSON. The DFS pathfinder and simulation engine calculate travel segments using the station's geographical `route_position` float, accommodating the new stop without any changes to the backend code.

---

### Q9: How would you add an operator?
**Answer:** Add a new transport provider object to the `"operators"` list in the scenario JSON, defining its `"operator_id"` and `"priority_weight"`. The simulation engine's priority queue automatically uses this new weight coefficient to resolve conflicts, requiring no changes to the scheduler logic.

---

### Q10: How would you add a new rule?
**Answer:** Define a new class that inherits from `HardRule` (for physical limits) or `SoftRule` (for soft cost metrics) in `rule_engine.py`. Implement its validation or cost calculation method, and register the class in the `RuleRegistry` constructor:
```python
self.register_hard_rule(YourNewRule())
```
Then, toggle the rule by adding its ID to the scenario's JSON config. The scheduler will automatically evaluate it.

---

### Q11: How would you add multiple chargers?
**Answer:** The `Station` model already includes a `charger_count` integer attribute. To support this in the simulator, we can replace the single `occupied_until` timestamp for each station with a list of timestamps of size `charger_count`, tracking the availability of each port. When a bus requests a charge, it occupies the earliest available port, allowing up to `N` buses to charge concurrently.

---

### Q12: How would you scale to 1000 buses?
**Answer:** Discrete-event simulation with a min-heap priority queue scales efficiently, with time complexity of $O(E \log V)$, where $E$ is the number of events and $V$ is the fleet size. To scale to 1,000+ buses:
1. **DFS Optimization:** Limit the search depth or prune paths that involve backtracking.
2. **Parallel Scheduling:** Run the pre-simulation path scoring in parallel across CPU cores using Python's `multiprocessing`.
3. **Optimized Queuing:** Implement local station-specific heaps to keep queue operations fast.

---

### Q13: How would you support multiple routes?
**Answer:** The `Route` model is decoupled from the scheduling logic. To support multiple routes:
1. Update the JSON schema to define multiple routes under a `"routes"` dictionary.
2. Update the `Bus` model to include a `route_id` field.
3. In the scheduler, query the corresponding route segment distances for each bus based on its `route_id`. This allows the DFS engine to calculate path options independently for each route.
