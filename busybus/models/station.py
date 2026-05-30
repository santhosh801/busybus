from typing import List
from pydantic import BaseModel, Field, model_validator

class Charger(BaseModel):
    """
    Represents an individual physical charger unit at a station.
    """
    charger_id: str = Field(..., description="Unique identifier for the charger.")
    charging_power_kw: float = Field(default=150.0, gt=0, description="Charging speed in kW.")


class Station(BaseModel):
    """
    Represents a transit station along a route.
    """
    station_id: str = Field(..., description="Unique code or ID of the station (e.g. 'A', 'B').")
    station_name: str = Field(..., description="Full descriptive name of the station.")
    charger_count: int = Field(default=1, ge=0, description="Number of physical chargers at this station.")
    route_position: float = Field(..., ge=0, description="Position along the route in kilometers from origin.")
    
    # Future-ready chargers list, automatically populated based on charger_count if not provided
    chargers: List[Charger] = Field(default_factory=list, description="Detailed list of physical chargers.")

    @model_validator(mode="after")
    def populate_chargers(self) -> "Station":
        """
        Ensures the chargers list is fully populated to match charger_count.
        """
        if not self.chargers and self.charger_count > 0:
            self.chargers = [
                Charger(charger_id=f"{self.station_id}-CH-{i+1}") 
                for i in range(self.charger_count)
            ]
        return self

    @property
    def is_charging_station(self) -> bool:
        """
        Flag indicating if this station has charging facilities.
        """
        return self.charger_count > 0
