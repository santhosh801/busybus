import streamlit as st
import pandas as pd
from typing import Optional
from busybus.models.scenario import Scenario

def render_scenario_view(scenario: Optional[Scenario] = None):
    """
    Renders Section 1: Scenario Input View.
    Displays purely factual data that was loaded, in highly readable tables.
    """
    st.header("SECTION 1")
    st.subheader("Scenario Input View")
    st.markdown("---")
    
    if scenario is None:
        st.warning("No scenario loaded.")
        return

    st.markdown(f"**Scenario Name:** {scenario.name}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Route Summary")
        stops_str = " ➔ ".join(scenario.route.stops)
        st.write(f"**Sequence:** {stops_str}")
        st.write(f"**Total Distance:** {scenario.route.total_distance_km} km")
        
        # Build segment dataframe
        segment_data = []
        for seg in scenario.route.segments:
            segment_data.append({
                "Origin": seg.origin,
                "Destination": seg.destination,
                "Distance (km)": seg.distance_km,
                "Speed (km/h)": seg.average_speed_kmh
            })
        st.dataframe(pd.DataFrame(segment_data), use_container_width=True, hide_index=True)

    with col2:
        st.markdown("#### Stations")
        station_data = []
        for station in scenario.stations:
            station_data.append({
                "Station ID": station.station_id,
                "Name": station.station_name,
                "Chargers": station.charger_count,
                "Route Position (km)": station.route_position
            })
        st.dataframe(pd.DataFrame(station_data), use_container_width=True, hide_index=True)

    col3, col4 = st.columns(2)
    
    with col3:
        st.markdown("#### Operators")
        ops_data = []
        for op in scenario.operators:
            ops_data.append({
                "Operator ID": op.operator_id,
                "Name": op.name,
                "Priority Weight": op.priority_weight
            })
        st.dataframe(pd.DataFrame(ops_data), use_container_width=True, hide_index=True)
        
    with col4:
        st.markdown("#### Constraints & Weights")
        c = scenario.constraints
        w = scenario.weights
        config_data = [
            {"Property": "Battery Range", "Value": f"{c.battery_range} km"},
            {"Property": "Charging Duration", "Value": f"{c.charging_duration} mins"},
            {"Property": "Travel Speed", "Value": f"{c.travel_speed} km/h"},
            {"Property": "Charger Capacity", "Value": f"{c.charger_capacity} kW"},
            {"Property": "Individual Weight", "Value": str(w.individual)},
            {"Property": "Operator Weight", "Value": str(w.operator)},
            {"Property": "Overall Weight", "Value": str(w.overall)},
        ]
        st.dataframe(pd.DataFrame(config_data), use_container_width=True, hide_index=True)

    st.markdown("#### Departure Schedule")
    bus_data = []
    for bus in sorted(scenario.buses, key=lambda b: b.departure_time):
        hours = bus.departure_time // 60
        mins = bus.departure_time % 60
        time_str = f"{hours:02d}:{mins:02d}"
        
        bus_data.append({
            "Bus ID": bus.bus_id,
            "Operator ID": bus.operator_id,
            "Direction": bus.direction,
            "Scheduled Departure": time_str,
            "Priority Level": bus.priority_level,
            "Max Range (km)": bus.max_range_km,
            "Battery (kWh)": bus.battery_capacity_kwh
        })
    
    st.dataframe(pd.DataFrame(bus_data), use_container_width=True, hide_index=True)
