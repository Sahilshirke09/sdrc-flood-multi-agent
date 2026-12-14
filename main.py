import json
from agents import CentralSupervisorAgent, DomainAgent
from protocol import BoatRequest, MessageBus


def build_scenario():
    agents = {
        "MedicalAgent": DomainAgent("MedicalAgent", "Minimize critical patient mortality"),
        "RescueAgent": DomainAgent("RescueAgent", "Maximize lives rescued from acute flood zones"),
        "SupplyAgent": DomainAgent("SupplyAgent", "Prevent shelter starvation and supply depletion"),
        "ShelterAgent": DomainAgent("ShelterAgent", "Manage camp intake capacity and sanitation"),
        "CommunicationAgent": DomainAgent("CommunicationAgent", "Maintain alerts, telemetry, and Collector escalations"),
    }

    raw_requests = [
        BoatRequest("R1", "MedicalAgent", "Evacuate 12 dialysis patients from village V2", 3, 5, 1, 5),
        BoatRequest("R2", "RescueAgent", "Rescue 300 people on rooftops in V1", 6, 5, 3, 4),
        BoatRequest("R3", "SupplyAgent", "Deliver food to shelter S2 (6 hours of food left)", 4, 2, 4, 3),
        BoatRequest("R4", "RescueAgent", "Move 120 people from V3 (water level stable)", 3, 3, 2, 1),
    ]
    return agents, raw_requests


def main() -> None:
    bus = MessageBus()
    agents, raw_requests = build_scenario()
    submitted = [agents[r.agent_name].create_request(r, bus) for r in raw_requests]

    supervisor = CentralSupervisorAgent(total_boats=12)
    allocated = supervisor.resolve_conflicts(submitted, agents, bus)

    print("\n=== DELIVERABLE 1: PRIORITY & BOAT ALLOCATION TABLE (06:00 | FLEET = 12) ===")
    header = f"{'Rank':<5} {'ID':<4} {'Agent':<14} {'Score':<6} {'Req':<4} {'Alloc':<6} {'Unmet':<6} {'Status'}"
    print(header)
    print("-" * len(header))
    for idx, r in enumerate(allocated, start=1):
        print(
            f"{idx:<5} {r.request_id:<4} {r.agent_name:<14} {r.priority_score:<6} "
            f"{r.boats_requested:<4} {r.boats_allocated:<6} {r.unmet_boats:<6} {r.status}"
        )

    print("\n=== DELIVERABLE 2: MESSAGE PROTOCOL TRACE FOR R3 ===")
    r3_messages = [m.to_dict() for m in bus.logs if m.request_id == "R3"]
    print(json.dumps(r3_messages, indent=2))

    print("\n=== DELIVERABLE 3: DISTRICT COLLECTOR EXPLANATION CARDS ===")
    rem = 12
    for idx, r in enumerate(allocated, start=1):
        rem -= r.boats_allocated
        print(supervisor.format_collector_card(r, idx, rem))


if __name__ == "__main__":
    main()