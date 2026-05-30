import streamlit as st
import pandas as pd
from typing import Optional
from busybus.scheduler.schedule_output import ScheduleResult
from busybus.models.scenario import Scenario

def format_time(minutes_from_midnight: float) -> str:
    if minutes_from_midnight is None: return "-"
    h = int(minutes_from_midnight) // 60
    m = int(minutes_from_midnight) % 60
    return f"{h:02d}:{m:02d}"

def render_station_queue(schedule: Optional[ScheduleResult] = None, scenario: Optional[Scenario] = None):
    """
    Renders Section 3: Station Queue View.
    Shows the sequential charging order and timing details per station.
    """
    st.header("SECTION 3")
    st.subheader("Station Queue View")
    st.markdown("---")
    
    if schedule is None or scenario is None:
        st.warning("No active schedule found.")
        return

    # Filter only stations that actually have chargers
    charging_stations = [s for s in scenario.stations if s.is_charging_station]
    
    for station in charging_stations:
        st.markdown(f"### {station.station_name}")
        
        queue = schedule.station_queues.get(station.station_id)
        if not queue or not queue.charging_order:
            st.success("No charging events scheduled at this station.")
            continue
            
        event_data = []
        for bus_id in queue.charging_order:
            timeline = schedule.bus_timelines.get(bus_id)
            if not timeline: continue
            
            # Find the specific wait and charge event for this station
            arrival_time = "-"
            wait_time = 0.0
            charge_start = "-"
            charge_end = "-"
            
            # Since bus can charge, it must have arrived. 
            # We look through detailed events for this station
            for event in timeline.detailed_events:
                if event.location == station.station_id or event.location == station.station_name:
                    if event.event_type == "WAITING":
                        arrival_time = format_time(event.start_time_minutes)
                        wait_time = event.duration_minutes
                    elif event.event_type == "CHARGING":
                        # If there was no waiting event, arrival time is charge start time
                        if arrival_time == "-":
                            arrival_time = format_time(event.start_time_minutes)
                        charge_start = format_time(event.start_time_minutes)
                        charge_end = format_time(event.end_time_minutes)
                        
            event_data.append({
                "Bus ID": bus_id,
                "Arrival Time": arrival_time,
                "Wait Time (mins)": f"{wait_time:.1f}",
                "Charge Start": charge_start,
                "Charge End": charge_end
            })
            
        st.dataframe(pd.DataFrame(event_data), use_container_width=True, hide_index=True)
