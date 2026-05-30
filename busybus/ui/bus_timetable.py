import streamlit as st
import pandas as pd
from typing import Optional
from busybus.scheduler.schedule_output import ScheduleResult
from busybus.models.scenario import Scenario

def format_time(minutes_from_midnight: float) -> str:
    """Helper to convert float minutes to HH:MM format."""
    if minutes_from_midnight is None:
        return "-"
    h = int(minutes_from_midnight) // 60
    m = int(minutes_from_midnight) % 60
    return f"{h:02d}:{m:02d}"

def render_bus_timetable(schedule: Optional[ScheduleResult] = None, scenario: Optional[Scenario] = None):
    """
    Renders Section 2: Bus Timetable View.
    Displays scheduler decisions per bus in a highly readable, sortable, and searchable table.
    """
    st.header("SECTION 2")
    st.subheader("Bus Timetable View")
    st.markdown("---")
    
    if schedule is None or scenario is None:
        st.warning("No active schedule found.")
        return

    # Filter functionality
    search_query = st.text_input("🔍 Search by Bus ID", placeholder="e.g. BUS-FWD-101").strip().upper()

    table_data = []
    
    for bus in scenario.buses:
        if search_query and search_query not in bus.bus_id.upper():
            continue
            
        timeline = schedule.bus_timelines.get(bus.bus_id)
        if not timeline:
            continue
            
        # Extract charging metrics from detailed events
        charging_stations = ", ".join(timeline.charging_stops) if timeline.charging_stops else "None"
        
        # Calculate total wait time and extract charge start/end
        charge_starts = []
        charge_ends = []
        
        for event in timeline.detailed_events:
            if event.event_type == "CHARGING":
                charge_starts.append(format_time(event.start_time_minutes))
                charge_ends.append(format_time(event.end_time_minutes))
                
        c_starts_str = ", ".join(charge_starts) if charge_starts else "-"
        c_ends_str = ", ".join(charge_ends) if charge_ends else "-"
        
        table_data.append({
            "Bus ID": bus.bus_id,
            "Operator": bus.operator_id.upper(),
            "Direction": bus.direction,
            "Departure Time": format_time(bus.departure_time),
            "Charging Stations Used": charging_stations,
            "Wait Time (mins)": f"{timeline.wait_time:.1f}",
            "Charge Start Time": c_starts_str,
            "Charge End Time": c_ends_str,
            "Final Arrival Time": format_time(timeline.arrival_time)
        })

    if not table_data:
        st.info("No buses match your search criteria.")
    else:
        df = pd.DataFrame(table_data)
        # Sorting is provided natively by st.dataframe clicking the column header,
        # but we can pre-sort by Departure Time.
        df.sort_values(by="Departure Time", inplace=True)
        st.dataframe(df, use_container_width=True, hide_index=True)
