from typing import Literal
from pydantic import BaseModel, Field

class Bus(BaseModel):
    """
    Represents an electric bus in the fleet with its battery specifications, 
    operator bindings, priority parameters, and scheduled trip configuration.
    """
    bus_id: str = Field(..., description="Unique vehicle/trip identifier (e.g. 'BUS-001').")
    operator_id: str = Field(..., description="ID of the operator running this bus (e.g. 'kpn', 'freshbus', 'flixbus').")
    direction: Literal["FORWARD", "REVERSE"] = Field(
        ..., 
        description="Direction of travel: FORWARD (Bengaluru -> Kochi) or REVERSE (Kochi -> Bengaluru)."
    )
    departure_time: int = Field(
        ..., 
        ge=0, 
        le=1440, 
        description="Scheduled departure time in minutes from midnight (e.g. 360 for 06:00)."
    )
    
    # Future-ready properties (optional or default value fields that won't break the schema if omitted)
    priority_level: int = Field(
        default=1, 
        ge=1, 
        description="Priority of the bus: 1 = Standard, 2 = Express, 3 = VIP."
    )
    battery_capacity_kwh: float = Field(
        default=300.0, 
        gt=0, 
        description="Physical battery capacity in kWh for future-proofing."
    )
    max_range_km: float = Field(
        default=240.0, 
        gt=0, 
        description="Maximum operating range on a single 100% charge in km."
    )
    initial_soc_percent: float = Field(
        default=100.0, 
        ge=0.0, 
        le=100.0, 
        description="Initial State of Charge (SoC) in percent at start of trip."
    )

    @property
    def consumption_rate_kwh_per_km(self) -> float:
        """
        Calculates energy usage per kilometer based on capacity and range.
        """
        return self.battery_capacity_kwh / self.max_range_km
