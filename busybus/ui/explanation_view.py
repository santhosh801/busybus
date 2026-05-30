import streamlit as st
from typing import Optional
from busybus.models.scenario import Scenario

def render_explanation_view(scenario: Optional[Scenario] = None):
    """
    Renders Section 4: Scheduler Explanation.
    Provides concise, non-technical explanations for reviewers to understand 
    how the scheduler made its decisions.
    """
    st.header("SECTION 4")
    st.subheader("Scheduler Explanation")
    st.markdown("---")
    
    if scenario is None:
        st.warning("No scenario loaded.")
        return

    st.markdown(f"### Selected Scenario: {scenario.name}")
    st.write(scenario.description)

    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Scheduling Strategy")
        st.info(
            "**Adaptive Hybrid Scheduling:**\n\n"
            "The engine does not use fixed routes. First, it discovers all mathematically feasible "
            "charging paths that satisfy the 240km battery range constraint. Then, it estimates future "
            "station congestion and scores each valid path using the active penalty weights. The path "
            "with the lowest weighted cost is selected for each bus."
        )
        
        st.markdown("### Conflict Resolution Logic")
        st.info(
            "**Chronological Priority Queue:**\n\n"
            "If multiple buses arrive at the same charging station, they enter a queue. The queue "
            "is processed chronologically, but high-priority buses (based on their Operator Priority Weight) "
            "can skip ahead of lower-priority buses that are waiting."
        )

    with col2:
        st.markdown("### Rules & Constraints Applied")
        st.success(
            "**Hard Rules (Strictly Enforced):**\n"
            "- **Range Limit:** Bus SoC never drops below safety threshold (0%).\n"
            "- **Charger Capacity:** One charger serves only one bus at a time.\n"
            "- **Charging Duration:** Fixed to exactly 25 minutes per session."
        )
        
        st.warning(
            "**Soft Rules (Weighted Penalties):**\n"
            "- **Minimize Delays:** Penalizes long waiting queues.\n"
            "- **Operator Fairness:** Prioritizes buses belonging to high-weight operators.\n"
            "- **Efficiency:** Favors charging plans with fewer total stops."
        )
        
        st.markdown("### Weight Configuration")
        w = scenario.weights
        st.write(f"- **Individual (Delay Penalty):** {w.individual}")
        st.write(f"- **Operator (Fairness Bonus):** {w.operator}")
        st.write(f"- **Overall (Grid Efficiency):** {w.overall}")

