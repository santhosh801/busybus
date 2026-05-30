from typing import List, Dict
from pydantic import BaseModel, Field

class RouteSegment(BaseModel):
    """
    Represents a directed connection between two stops on a route.
    """
    origin: str = Field(..., description="Name of the starting station or checkpoint.")
    destination: str = Field(..., description="Name of the ending station or checkpoint.")
    distance_km: float = Field(..., gt=0, description="Distance between origin and destination in kilometers.")
    average_speed_kmh: float = Field(default=60.0, gt=0, description="Estimated average travel speed in km/h.")

    @property
    def travel_time_minutes(self) -> float:
        """
        Calculates travel time for this segment in minutes.
        """
        return (self.distance_km / self.average_speed_kmh) * 60.0


class Route(BaseModel):
    """
    Represents a full multi-segment bus route.
    """
    id: str = Field(..., description="Unique identifier for the route.")
    name: str = Field(..., description="Human-readable name of the route (e.g. 'Bengaluru-Kochi Express').")
    stops: List[str] = Field(..., description="Ordered list of stop names from origin to final destination.")
    segments: List[RouteSegment] = Field(..., description="List of physical route segments connecting the stops.")

    def get_segment(self, origin: str, destination: str) -> RouteSegment:
        """
        Retrieves segment metadata between two stops, supporting bidirectional routing.
        """
        for segment in self.segments:
            if (segment.origin == origin and segment.destination == destination) or \
               (segment.origin == destination and segment.destination == origin):
                return segment
        raise ValueError(f"No segment found connecting {origin} and {destination}.")

    @property
    def total_distance_km(self) -> float:
        """
        Calculates the aggregate distance of the entire route.
        """
        return sum(segment.distance_km for segment in self.segments)
