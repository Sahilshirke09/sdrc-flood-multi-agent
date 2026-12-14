import pandas as pd
import streamlit as st
from agents import CentralSupervisorAgent
from main import build_scenario
from protocol import MessageBus

st.set_page_config(page_title="SDRC Flood Multi-Agent Command", layout="wide")

st.title("State Disaster Response Cell — Flood Multi-Agent Coordinator")
st.caption("CO4 Session 12 | Case Study 41 | Human-in-the-Loop Command Console (06:00 Day 2)")

with st.sidebar:
    st.header("Fleet & Collector Controls")
    total_boats = st.slider("Total Available Boats", min_value=6, max_value=16, value=12)
    st.subheader("District Collector Overrides")
    override_r3 = st.selectbox(
        "R3 (Shelter S2 Food)",
        ["Auto (Supervisor)", "Force 4 Boats", "Force 2 Boats", "Defer (0 Boats)"],
    )
    override_r4 = st.selectbox(
        "R4 (Village V3 Rescue)",
        ["Auto (Supervisor)", "Force 3 Boats", "Force 1 Boat", "Defer (0 Boats)"],
    )
    collector_approved = st.checkbox("District Collector Final Sign-Off Confirmed", value=False)

overrides = {}
mapping = {
    "Force 4 Boats": 4,
    "Force 3 Boats": 3,
    "Force 2 Boats": 2,
    "Force 1 Boat": 1,
    "Defer (0 Boats)": 0,
}
if override_r3 in mapping:
    overrides["R3"] = mapping[override_r3]
if override_r4 in mapping:
    overrides["R4"] = mapping[override_r4]

bus = MessageBus()
agents, raw_requests = build_scenario()
submitted = [agents[r.agent_name].create_request(r, bus) for r in raw_requests]
supervisor = CentralSupervisorAgent(total_boats=total_boats)
allocated = supervisor.resolve_conflicts(submitted, agents, bus, collector_overrides=overrides)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Fleet", f"{total_boats} Boats")
m2.metric("Total Requested", f"{sum(r.boats_requested for r in allocated)} Boats")
m3.metric("Allocated (Wave 1)", f"{sum(r.boats_allocated for r in allocated)} Boats")
m4.metric("Command Status", "DISPATCH AUTHORIZED" if collector_approved else "AWAITING COLLECTOR SIGN-OFF")

st.subheader("Deliverable 1: Priority & Boat Allocation Table")
df = pd.DataFrame(
    [
        {
            "Rank": idx,
            "Request": r.request_id,
            "Agent": r.agent_name,
            "Purpose": r.purpose,
            "Risk": r.life_risk,
            "People": r.people_affected,
            "Time": r.time_sensitivity,
            "Priority Score": r.priority_score,
            "Requested": r.boats_requested,
            "Allocated": r.boats_allocated,
            "Unmet": r.unmet_boats,
            "Status": r.status,
            "Wave-2 Contingency": r.contingency,
        }
        for idx, r in enumerate(allocated, start=1)
    ]
)
st.dataframe(df, use_container_width=True, hide_index=True)

col_left, col_right = st.columns([1.15, 1])

with col_left:
    st.subheader("Deliverable 3: Collector Audit & Override Explanations")
    for idx, r in enumerate(allocated, start=1):
        needs_gate = r.unmet_boats > 0 or r.life_risk == 5
        with st.expander(
            f"#{idx} {r.request_id} — {r.purpose} ({r.boats_allocated}/{r.boats_requested} boats)",
            expanded=needs_gate,
        ):
            st.markdown(
                f"- **Agent:** {r.agent_name}\n"
                f"- **Score Breakdown:** `{r.priority_score} / 35` = `3×{r.life_risk} (Risk) + 2×{r.people_affected} (People) + 2×{r.time_sensitivity} (Time)`\n"
                f"- **Decision Rationale:** {r.rationale}\n"
                f"- **Wave-2 Contingency:** {r.contingency}"
            )

with col_right:
    st.subheader("Deliverable 2: Inter-Agent Message Trace")
    filter_req = st.selectbox("Filter by Request ID", ["ALL", "R3", "R2", "R1", "R4"])
    msgs = [m.to_dict() for m in bus.logs if filter_req == "ALL" or m.request_id == filter_req]
    st.json(msgs)