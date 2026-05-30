import streamlit as st
import logging
import sys
import os

# Resolve project path to allow package-style imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path: sys.path.insert(0, parent_dir)
if current_dir not in sys.path: sys.path.insert(0, current_dir)

st.set_page_config(
    page_title="BusyBus | Bus Charging Scheduler",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded"
)

from busybus.models.bootstrap import load_bootstrap_scenarios
from busybus.scheduler.scheduler_engine import SchedulerEngine
from busybus.ui.scenario_view import render_scenario_view
from busybus.ui.bus_timetable import render_bus_timetable
from busybus.ui.station_queue import render_station_queue
from busybus.ui.explanation_view import render_explanation_view

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("busybus.app")

st.markdown("""
    <style>
        .reportview-container { background: #0f111a; }
        .stApp { background-color: #0f111a; color: #f8fafc; }
        .stSelectbox label { font-weight: bold; font-size: 1.1rem; }
        hr { border-color: rgba(255, 255, 255, 0.1); }
    </style>
""", unsafe_allow_html=True)

def main():
    if "scenarios" not in st.session_state:
        try:
            st.session_state.scenarios = load_bootstrap_scenarios()
        except Exception as e:
            st.error("Failed to load scenario configuration files.")
            st.exception(e)
            return

    # Title
    st.title("BusyBus Bus Charging Scheduler")

    # Top Dropdown
    scenario_keys = list(st.session_state.scenarios.keys())
    selected_key = st.selectbox(
        "Select Scenario:",
        scenario_keys,
        format_func=lambda x: st.session_state.scenarios[x].name
    )
    
    active_scenario = st.session_state.scenarios[selected_key]
    
    # Sidebar Summary
    st.sidebar.title("Scenario Summary")
    st.sidebar.markdown(f"**Total Buses:** {len(active_scenario.buses)}")
    st.sidebar.markdown(f"**Operators:** {len(active_scenario.operators)}")
    st.sidebar.markdown(f"**Stations:** {len(active_scenario.stations)}")
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**Battery Range:** {active_scenario.constraints.battery_range} km")
    st.sidebar.markdown(f"**Charge Duration:** {active_scenario.constraints.charging_duration} mins")
    st.sidebar.markdown("---")
    st.sidebar.markdown("**Active Weights:**")
    st.sidebar.markdown(f"- Individual: {active_scenario.weights.individual}")
    st.sidebar.markdown(f"- Operator: {active_scenario.weights.operator}")
    st.sidebar.markdown(f"- Overall: {active_scenario.weights.overall}")

    # Automated Scheduler Execution with Error Handling
    schedule = None
    try:
        with st.spinner("Executing scheduling algorithms..."):
            engine = SchedulerEngine()
            schedule = engine.schedule(active_scenario)
    except Exception as e:
        st.error("### 🚨 Scheduler Execution Failed")
        st.error(f"**Cause:** An unexpected error occurred while generating the schedule: {str(e)}")
        st.info("**Recommended Fix:** Verify that the JSON configuration file contains mathematically feasible distances and valid attributes.")
        return
        
    if schedule and not schedule.is_feasible:
        st.warning("### ⚠️ Grid Feasibility Warning")
        st.write("The generated schedule violates one or more hard rules (e.g. range bounds).")
        for msg in schedule.validation_messages:
            st.write(f"- {msg}")

    # Render Vertical Sections
    render_scenario_view(active_scenario)
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    render_bus_timetable(schedule, active_scenario)
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    render_station_queue(schedule, active_scenario)
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    render_explanation_view(active_scenario)

if __name__ == "__main__":
    main()
