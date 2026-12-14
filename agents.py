from typing import Dict, List, Optional
from protocol import BoatRequest, MessageBus, Performative


class DomainAgent:
    """Base class for Rescue, Medical, Supply, Shelter, and Communication agents."""

    def __init__(self, name: str, goal: str) -> None:
        self.name = name
        self.goal = goal

    def create_request(self, req: BoatRequest, bus: MessageBus) -> BoatRequest:
        bus.send(
            performative=Performative.REQUEST,
            sender=self.name,
            receiver="SupervisorAgent",
            request_id=req.request_id,
            payload={
                "purpose": req.purpose,
                "boats_requested": req.boats_requested,
                "life_risk": req.life_risk,
                "people_affected": req.people_affected,
                "time_sensitivity": req.time_sensitivity,
            },
        )
        return req

    def evaluate_offer(self, req: BoatRequest, offered_boats: int, bus: MessageBus) -> bool:
        """Accept partial offer if at least 50% of needed capacity can be dispatched immediately."""
        if offered_boats >= max(1, req.boats_requested // 2):
            bus.send(
                performative=Performative.ACCEPT,
                sender=self.name,
                receiver="SupervisorAgent",
                request_id=req.request_id,
                payload={
                    "accepted_boats": offered_boats,
                    "unmet_boats": req.boats_requested - offered_boats,
                    "operational_note": f"{self.name} dispatches {offered_boats} boats in Wave 1; awaits Wave 2 backfill.",
                },
            )
            return True
        bus.send(
            performative=Performative.REJECT,
            sender=self.name,
            receiver="SupervisorAgent",
            request_id=req.request_id,
            payload={
                "reason": f"Offered {offered_boats} boats insufficient for minimum viable mission.",
            },
        )
        return False


class CentralSupervisorAgent:
    """Coordinates fleet allocation, resolves conflicts, and prepares Collector audit briefs."""

    def __init__(self, total_boats: int = 12) -> None:
        self.total_boats = total_boats

    def resolve_conflicts(
        self,
        requests: List[BoatRequest],
        agents: Dict[str, DomainAgent],
        bus: MessageBus,
        collector_overrides: Optional[Dict[str, int]] = None,
    ) -> List[BoatRequest]:
        collector_overrides = collector_overrides or {}
        ranked = sorted(
            requests,
            key=lambda r: (r.priority_score, r.life_risk, r.time_sensitivity),
            reverse=True,
        )
        remaining = self.total_boats

        # Step 1: Apply any explicit District Collector overrides first
        for req in ranked:
            if req.request_id in collector_overrides:
                forced = min(collector_overrides[req.request_id], remaining)
                req.boats_allocated = forced
                remaining -= forced
                req.status = "OVERRIDE_APPROVED"
                req.rationale = f"District Collector manually forced allocation to {forced} boats."
                req.contingency = (
                    "Manual executive override active; downstream Wave 2 schedule adjusted."
                    if req.unmet_boats == 0
                    else f"Remaining {req.unmet_boats} boat(s) queued for Wave 2."
                )

        # Step 2: Deterministic priority allocation for non-overridden requests
        for rank_idx, req in enumerate(ranked, start=1):
            if req.request_id in collector_overrides:
                continue

            if remaining >= req.boats_requested:
                req.boats_allocated = req.boats_requested
                remaining -= req.boats_requested
                req.status = "FULL_ALLOCATION"
                req.rationale = (
                    f"Rank #{rank_idx} (Score {req.priority_score}/35). Full fleet capacity available at 06:00."
                )
                req.contingency = "Immediate Wave-1 dispatch; boats return to pool by ~07:30."
                bus.send(
                    performative=Performative.INFORM,
                    sender="SupervisorAgent",
                    receiver=f"{req.agent_name}, ShelterAgent, CommunicationAgent, DistrictCollector",
                    request_id=req.request_id,
                    payload={
                        "status": req.status,
                        "boats_allocated": req.boats_allocated,
                        "priority_score": req.priority_score,
                    },
                )

            elif remaining > 0:
                offered = remaining
                bus.send(
                    performative=Performative.OFFER,
                    sender="SupervisorAgent",
                    receiver=req.agent_name,
                    request_id=req.request_id,
                    payload={
                        "priority_score": req.priority_score,
                        "rank": rank_idx,
                        "boats_offered_now": offered,
                        "unmet_boats": req.boats_requested - offered,
                        "backfill_plan": "1 boat reserved from R1 returning medical fleet at ~07:30.",
                    },
                )
                agent = agents[req.agent_name]
                if agent.evaluate_offer(req, offered, bus):
                    req.boats_allocated = offered
                    remaining = 0
                    req.status = "PARTIAL_ALLOCATION"
                    req.rationale = (
                        f"Rank #{rank_idx} (Score {req.priority_score}/35). Higher-priority life-critical missions "
                        f"(R2=29, R1=27) consumed 9/12 boats; {offered} remaining boats offered & accepted."
                    )
                    req.contingency = (
                        f"Wave 1 delivers {(offered / req.boats_requested) * 100:.0f}% rations immediately; "
                        f"unmet {req.unmet_boats} boat(s) backfilled from R1 return at ~07:30."
                    )
                    bus.send(
                        performative=Performative.INFORM,
                        sender="SupervisorAgent",
                        receiver="ShelterAgent, CommunicationAgent, DistrictCollector",
                        request_id=req.request_id,
                        payload={
                            "status": req.status,
                            "boats_assigned": req.boats_allocated,
                            "wave2_backfill_from": "R1 (~07:30)",
                        },
                    )
            else:
                req.boats_allocated = 0
                req.status = "DEFERRED_WAVE_2"
                req.rationale = (
                    f"Rank #{rank_idx} (Score {req.priority_score}/35). All 12 boats committed to higher-urgency missions; "
                    f"water level is stable (Time Sensitivity={req.time_sensitivity})."
                )
                req.contingency = (
                    "Queued for Wave 2 (~08:00) using returning R1/R2 boats; Communication Agent monitors V3 water sensors."
                )
                bus.send(
                    performative=Performative.REJECT,
                    sender="SupervisorAgent",
                    receiver=req.agent_name,
                    request_id=req.request_id,
                    payload={
                        "status": req.status,
                        "reason": "0 boats available at 06:00; deferred to Wave 2 (~08:00).",
                    },
                )
                bus.send(
                    performative=Performative.INFORM,
                    sender="SupervisorAgent",
                    receiver="CommunicationAgent, ShelterAgent, DistrictCollector",
                    request_id=req.request_id,
                    payload={
                        "action": "ENABLE_TELEMETRY_WATCH",
                        "target": req.request_id,
                        "escalation_rule": "Auto-alert Collector if V3 water level rises > 0.3m.",
                    },
                )

        return ranked

    @staticmethod
    def format_collector_card(req: BoatRequest, rank: int, fleet_remaining: int) -> str:
        requires_signoff = req.unmet_boats > 0 or req.life_risk == 5
        gate_label = "MANDATORY COLLECTOR SIGN-OFF" if requires_signoff else "STANDARD LOG"
        return (
            f"========================================================================\n"
            f"[{gate_label}] | Request: {req.request_id} | Rank: #{rank} | Status: {req.status}\n"
            f"------------------------------------------------------------------------\n"
            f"• Requesting Agent : {req.agent_name}\n"
            f"• Mission          : {req.purpose}\n"
            f"• Priority Score   : {req.priority_score} / 35  "
            f"[3×Risk({req.life_risk}) + 2×Pop({req.people_affected}) + 2×Time({req.time_sensitivity})]\n"
            f"• Boat Allocation  : {req.boats_allocated} / {req.boats_requested} boats  "
            f"(Fleet Remaining: {fleet_remaining}/12)\n"
            f"• Why This Decision: {req.rationale}\n"
            f"• Contingency Plan : {req.contingency}\n"
            f"• Quick Override   : [APPROVE]  |  [FORCE FULL ({req.boats_requested} boats)]  |  [DEFER TO WAVE 2]\n"
            f"========================================================================"
        )