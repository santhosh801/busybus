from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from datetime import datetime

class TimelineEvent(BaseModel):
    """
    Detailed temporal block representation for visual Gantt chart rendering in UI.
    """
    event_type: str = Field(..., description="Type of event: 'DRIVING', 'CHARGING', or 'WAITING'.")
    description: str = Field(..., description="Description for UI rendering.")
    start_time_minutes: float = Field(..., description="Start time (minutes from midnight).")
    end_time_minutes: float = Field(..., description="End time (minutes from midnight).")
    location: str = Field(..., description="Location of event.")
    start_soc_percent: float = Field(..., description="SoC at event start.")
    end_soc_percent: float = Field(..., description="SoC at event end.")

    @property
    def duration_minutes(self) -> float:
        return self.end_time_minutes - self.start_time_minutes


class BusTimeline(BaseModel):
    """
    Required Prompt 2 structure representing a single bus journey timeline.
    """
    bus_id: str = Field(..., description="Unique vehicle trip identifier.")
    departure_time: int = Field(..., description="Scheduled departure time in minutes from midnight.")
    charging_stops: List[str] = Field(default_factory=list, description="Ordered list of station names where the bus charged.")
    wait_time: float = Field(default=0.0, description="Total queuing delay suffered by this bus in minutes.")
    arrival_time: float = Field(..., description="Absolute time of arrival at final destination in minutes.")
    
    # UI/Validation Extension (Safe future-ready properties)
    detailed_events: List[TimelineEvent] = Field(default_factory=list, description="Chronological detailed timeline events list.")
    is_feasible: bool = Field(default=True, description="Indicates if this individual timeline satisfies range and charger safety.")
    warnings: List[str] = Field(default_factory=list, description="Non-blocking validation alerts.")


class StationQueue(BaseModel):
    """
    Required Prompt 2 structure representing a charging station queue and charging order.
    """
    station_id: str = Field(..., description="Unique code of the station (e.g. 'A').")
    charging_order: List[str] = Field(..., description="Ordered list of bus IDs in chronological charging order.")


class ScheduleResult(BaseModel):
    """
    Required Prompt 2 root container representing a full simulation schedule output.
    """
    scenario_name: str = Field(..., description="Name of the scenario utilized for this run.")
    generated_at: str = Field(
        default_factory=lambda: datetime.now().isoformat(), 
        description="ISO string timestamp when this schedule was generated."
    )
    bus_timelines: Dict[str, BusTimeline] = Field(..., description="Map of Bus ID to its timeline.")
    station_queues: Dict[str, StationQueue] = Field(..., description="Map of Station ID to its charger queue.")
    
    # System KPIs Extension (Safe future-ready properties)
    total_wait_minutes: float = Field(default=0.0, description="Total wait delay across all buses.")
    is_feasible: bool = Field(default=True, description="Indicates if the entire scheduling grid is feasible.")
    validation_messages: List[str] = Field(default_factory=list, description="Detailed validation or conflict messages.")
