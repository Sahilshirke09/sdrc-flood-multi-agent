from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List


class Performative(str, Enum):
    REQUEST = "REQUEST"
    OFFER = "OFFER"
    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    INFORM = "INFORM"


@dataclass
class AgentMessage:
    msg_id: str
    timestamp: str
    performative: Performative
    sender: str
    receiver: str
    request_id: str
    payload: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "msg_id": self.msg_id,
            "timestamp": self.timestamp,
            "performative": self.performative.value,
            "sender": self.sender,
            "receiver": self.receiver,
            "request_id": self.request_id,
            "payload": self.payload,
        }


@dataclass
class BoatRequest:
    request_id: str
    agent_name: str
    purpose: str
    boats_requested: int
    life_risk: int          # 0-5
    people_affected: int    # 0-5
    time_sensitivity: int   # 0-5
    boats_allocated: int = 0
    status: str = "PENDING"
    contingency: str = ""
    rationale: str = ""

    @property
    def priority_score(self) -> int:
        return (3 * self.life_risk) + (2 * self.people_affected) + (2 * self.time_sensitivity)

    @property
    def unmet_boats(self) -> int:
        return max(0, self.boats_requested - self.boats_allocated)


class MessageBus:
    """Central auditable communication bus for inter-agent protocol tracing."""

    def __init__(self) -> None:
        self.logs: List[AgentMessage] = []
        self._counter = 1

    def send(
        self,
        performative: Performative,
        sender: str,
        receiver: str,
        request_id: str,
        payload: Dict[str, Any],
        timestamp: str = "06:00",
    ) -> AgentMessage:
        msg = AgentMessage(
            msg_id=f"MSG-{timestamp.replace(':', '')}-{self._counter:02d}",
            timestamp=f"{timestamp}:{self._counter * 4:02d}",
            performative=performative,
            sender=sender,
            receiver=receiver,
            request_id=request_id,
            payload=payload,
        )
        self._counter += 1
        self.logs.append(msg)
        return msg