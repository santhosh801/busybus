from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from busybus.models.route import Route
from busybus.models.station import Station
from busybus.models.bus import Bus

class Operator(BaseModel):
    """
    Represents a bus operator (e.g. kpn, freshbus, flixbus).
    Allows adding new operators entirely via data/scenario configuration.
    """
    operator_id: str = Field(..., description="Unique operator code (e.g. 'kpn', 'flixbus').")
    name: str = Field(..., description="Full descriptive name of the operator.")
    priority_weight: float = Field(default=1.0, ge=0.0, description="Priority multiplier of this operator.")


class Constraints(BaseModel):
    """
    Global physical and operational rules for the scheduling system.
    Never hardcoded; loaded entirely from scenario configuration.
    """
    battery_range: float = Field(default=240.0, gt=0, description="Standard bus battery range in km.")
    charging_duration: float = Field(default=25.0, gt=0, description="Standard charging duration in minutes.")
    travel_speed: float = Field(default=60.0, gt=0, description="Standard bus travel speed in km/h.")
    charger_capacity: float = Field(default=150.0, gt=0, description="Standard power capacity per charger in kW.")


class Weights(BaseModel):
    """
    Weighting metrics for schedule optimization scoring.
    Determines penalty costs for delays, operator priority conflicts, and system metrics.
    """
    individual: float = Field(default=1.0, ge=0.0, description="Weight factor for individual bus delay penalties.")
    operator: float = Field(default=1.0, ge=0.0, description="Weight factor for operator priority fairness.")
    overall: float = Field(default=1.0, ge=0.0, description="Weight factor for overall scheduling grid efficiency.")


class Scenario(BaseModel):
    """
    Root configuration container representing a complete scheduling scenario.
    Enables fully configuration-driven scheduling simulation.
    """
    id: str = Field(..., description="Unique scenario identifier (e.g. 'scenario_1').")
    name: str = Field(..., description="Human-readable title of the scenario.")
    description: str = Field(default="", description="Description of the test conditions.")
    
    # Decoupled Graph & Grid Configuration
    route: Route = Field(..., description="Physical route representing nodes and segments.")
    stations: List[Station] = Field(..., description="Stops along the route including physical charger counts.")
    operators: List[Operator] = Field(..., description="List of operators participating in this scenario.")
    buses: List[Bus] = Field(..., description="List of all buses operating in the fleet.")

    # Configuration-Driven Constraints & Weights
    constraints: Constraints = Field(default_factory=Constraints, description="Global physical and scheduling rules.")
    weights: Weights = Field(default_factory=Weights, description="Soft cost coefficients for rules optimization.")

    # Rule Engine Configuration
    enabled_rules: Dict[str, bool] = Field(
        default_factory=lambda: {
            "satisfies_range": True,
            "no_charger_conflict": True,
            "no_charge_overflow": True,
            "minimize_delays": True,
            "operator_fairness": True
        },
        description="Registry of active rules (both Hard and Soft) for this simulation."
    )

    def get_station(self, station_id: str) -> Station:
        """
        Retrieves a station object by its unique ID.
        """
        for station in self.stations:
            if station.station_id == station_id:
                return station
        raise ValueError(f"Station with ID '{station_id}' is not defined in this scenario.")

    def get_operator(self, operator_id: str) -> Operator:
        """
        Retrieves an operator object by its unique ID.
        """
        for op in self.operators:
            if op.operator_id == operator_id:
                return op
        raise ValueError(f"Operator with ID '{operator_id}' is not defined in this scenario.")
