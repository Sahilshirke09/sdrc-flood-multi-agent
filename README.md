# State Disaster Response Cell (SDRC) — Flood-Response Multi-Agent System

**Course:** MCA 2026–28 | Semester 1 — Agentic AI Foundations (External Implementation Exam)  
**Case Study:** 41 — Coordination and Conflict Resolution in a Flood-Response Multi-Agent System  
**Course Outcome / Session:** CO4 Session 12  

---

## 1. Problem Overview

At **06:00 on Day 2** of a flood emergency, five specialized domain agents within the State Disaster Response Cell (SDRC) request **16 rescue boats**, while only **12 boats** are available. Each agent optimizes its own domain objective, creating a zero-sum resource conflict. The system coordinates allocation deterministically, resolves partial/deferred requests via structured agent messaging, and keeps the **District Collector** in final command through rapid-audit explanation cards and live override controls.

---

## 2. Task 41.1 — Agents, Goals, Shared Resources & Conflict Analysis [3 Marks]

### Domain Agents & Individual Goals
1. **Rescue Agent:** Maximize immediate lives saved from acute flood zones (rooftops, submerged settlements).
2. **Medical Agent:** Minimize critical mortality by prioritizing high-acuity patients (dialysis, trauma, ICU transfers).
3. **Supply Agent:** Prevent secondary emergencies (starvation, dehydration, medical stockouts) at relief camps.
4. **Shelter Agent:** Maintain safe intake capacity, sanitation, and readiness at relief shelters (e.g., Shelter S2).
5. **Communication Agent:** Maintain telemetry, alert routing, field-team status updates, and Collector escalation triggers.

### Shared Resources Competed For
* **Primary Bottleneck:** **Rescue Boats** (**12 available** vs. **16 requested** at 06:00).
* **Secondary Operational Constraints:** Loading/docking bays, crew/fuel turnaround cycles (Wave 1 vs. Wave 2), and downstream shelter intake capacity.

### Why Conflicts Are Unavoidable
Each agent operates on a **local utility function** optimizing only its own KPI (e.g., Medical optimizes patient survival; Rescue optimizes headcount evacuated; Supply optimizes shelter ration hours). Under strict scarcity ($16 > 12$), independent greedy optimization over-commits boats and risks starving low-headcount, high-mortality missions (such as the 12 dialysis patients in R1).

---

## 3. Task 41.2 — Priority Scoring & Boat Allocation [5 Marks]

### Priority Formula
$$\text{Priority Score} = (3 \times \text{Life Risk}) + (2 \times \text{People Affected}) + (2 \times \text{Time Sensitivity})$$

### Score Calculations
* **R1 (Medical — 12 dialysis patients, V2):** $(3 \times 5) + (2 \times 1) + (2 \times 5) = 15 + 2 + 10 = \mathbf{27}$
* **R2 (Rescue — 300 people on rooftops, V1):** $(3 \times 5) + (2 \times 3) + (2 \times 4) = 15 + 6 + 8 = \mathbf{29}$
* **R3 (Supply — Food to Shelter S2, 6 hrs left):** $(3 \times 2) + (2 \times 4) + (2 \times 3) = 6 + 8 + 6 = \mathbf{20}$
* **R4 (Rescue — 120 people in V3, stable water):** $(3 \times 3) + (2 \times 2) + (2 \times 1) = 9 + 4 + 2 = \mathbf{15}$

### Deliverable 1: Priority and Allocation Table (06:00 | Total Fleet = 12 Boats)

| Rank | Request | Agent | Purpose | Score | Requested | Allocated | Unmet | Resolution & Wave-2 Contingency |
| :---: | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | **R2** | RescueAgent | Rescue 300 people on rooftops in V1 | **29** | 6 | **6** | 0 | **Full Allocation (06:00).** Immediate Wave-1 dispatch; boats return to pool by ~07:30. |
| **2** | **R1** | MedicalAgent | Evacuate 12 dialysis patients from village V2 | **27** | 3 | **3** | 0 | **Full Allocation (06:00).** Critical medical window (`Life Risk=5, Time=5`); returns ~07:30. |
| **3** | **R3** | SupplyAgent | Deliver food to shelter S2 (6 hours of food left) | **20** | 4 | **3** | 1 | **Partial Allocation (3 boats at 06:00)** delivers 75% of rations immediately. **Remaining 1 boat** backfilled from R1's returning fleet at ~07:30 (well before 12:00 depletion). |
| **4** | **R4** | RescueAgent | Move 120 people from V3 (water level stable) | **15** | 3 | **0** | 3 | **Deferred to Wave 2 (~08:00).** Water level is stable (`Time Sensitivity=1`); queued for returning R1/R2 boats while CommunicationAgent monitors V3 water sensors. |
| — | **TOTAL** | — | — | — | **16** | **12** | **4** | **100% Wave-1 fleet utilization (12/12 boats active).** |

---

## 4. Task 41.3 — Coordination Mechanism Comparison & Recommendation [4 Marks]

| Criterion | Central Supervisor Agent | Contract-Net Protocol (CNP) | Simple Majority Voting |
| :--- | :--- | :--- | :--- |
| **Mechanism** | Central coordinator collects requests, computes deterministic priority scores, resolves conflicts globally, and enforces human sign-off gates. | Supervisor announces available boat slots; agents submit bids and negotiate partial awards across rounds. | Each agent votes on allocation proposals; majority wins. |
| **Latency & Determinism** | **Fast & Deterministic** ($O(n \log n)$ single pass) — suited for 06:00 crisis deadlines. | **Moderate** — requires multi-round broadcast, bidding, and callback overhead. | **Slow** — prone to tie-breaking deadlocks. |
| **Fairness & Risk Safety** | **High** — protects small-group critical cases (R1) from being starved by large-headcount requests. | **Moderate** — vulnerable to strategic risk inflation ("bid shading") by competing agents. | **Low** — RescueAgent holds 2 requests (R2, R4) and can outvote MedicalAgent (R1). |
| **Human Command Fit** | **Exact fit** — single auditable decision ledger and override choke-point for the District Collector. | Harder to audit multi-round negotiation logs under time pressure. | Diffuses accountability across agents rather than a single command authority. |

**Recommendation:** **Central Supervisor Agent** paired with **structured `OFFER`/`ACCEPT` negotiation** for partial allocations (R3). It ensures deterministic, transparent priority enforcement without metric inflation while giving the District Collector a single command console.

---

## 5. Task 41.4 — Message Protocol & Resolution Exchange for R3 [4 Marks]

### Deliverable 2: Message Performative Definitions
* **`REQUEST`**: Domain agent requests boats with mission parameters (`life_risk`, `people_affected`, `time_sensitivity`).
* **`OFFER`**: Supervisor proposes a full or partial boat allocation alongside a Wave-2 backfill plan.
* **`ACCEPT`**: Domain agent confirms operational feasibility of the offered boat count.
* **`REJECT`**: Supervisor defers an unfulfillable request (with queue position) or agent declines an unviable partial offer.
* **`INFORM`**: Broadcasts committed allocations, contingencies, or telemetry monitoring rules to Shelter, Communication, and District Collector.

### Message Trace Resolving R3
```json
[
  {
    "msg_id": "MSG-0600-03",
    "timestamp": "06:00:12",
    "performative": "REQUEST",
    "sender": "SupplyAgent",
    "receiver": "SupervisorAgent",
    "request_id": "R3",
    "payload": {
      "purpose": "Deliver food to shelter S2 (6 hours of food left)",
      "boats_requested": 4,
      "life_risk": 2,
      "people_affected": 4,
      "time_sensitivity": 3
    }
  },
  {
    "msg_id": "MSG-0600-07",
    "timestamp": "06:00:28",
    "performative": "OFFER",
    "sender": "SupervisorAgent",
    "receiver": "SupplyAgent",
    "request_id": "R3",
    "payload": {
      "priority_score": 20,
      "rank": 3,
      "boats_offered_now": 3,
      "unmet_boats": 1,
      "backfill_plan": "1 boat reserved from R1 returning medical fleet at ~07:30."
    }
  },
  {
    "msg_id": "MSG-0600-08",
    "timestamp": "06:00:32",
    "performative": "ACCEPT",
    "sender": "SupplyAgent",
    "receiver": "SupervisorAgent",
    "request_id": "R3",
    "payload": {
      "accepted_boats": 3,
      "unmet_boats": 1,
      "operational_note": "SupplyAgent dispatches 3 boats in Wave 1; awaits Wave 2 backfill."
    }
  },
  {
    "msg_id": "MSG-0600-09",
    "timestamp": "06:00:36",
    "performative": "INFORM",
    "sender": "SupervisorAgent",
    "receiver": "ShelterAgent, CommunicationAgent, DistrictCollector",
    "request_id": "R3",
    "payload": {
      "status": "PARTIAL_ALLOCATION",
      "boats_assigned": 3,
      "wave2_backfill_from": "R1 (~07:30)"
    }
  }
]
---

## 8. Execution Proof & Output Screenshots

### 8.1 CLI Multi-Agent Simulation (`python main.py`)
![CLI Priority Allocation and R3 Message Trace](screenshots/cli_output.jpg)

### 8.2 Streamlit District Collector Command Console — Overview (`streamlit run app.py`)
![District Collector Command Dashboard Overview](screenshots/dashboard_top.jpg)

### 8.3 Streamlit District Collector Command Console — Audit Cards & Message Trace
![District Collector Audit Cards and Inter-Agent Trace](screenshots/dashboard_details.jpg)
