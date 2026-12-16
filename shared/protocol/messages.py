import json
from dataclasses import dataclass
from enum import Enum


class MessageKind(str, Enum):
    REGISTER = "register_device"
    QUERY = "query_device"
    STATUS = "device_status"
    OFFER = "offer"
    ANSWER = "answer"
    ERROR = "error"


class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"


@dataclass(frozen=True)
class Message:
    kind: MessageKind
    device_code: str = ""
    status: DeviceStatus | None = None
    sdp: str = ""


def encode(message: Message) -> str:
    return json.dumps(
        {
            "kind": message.kind.value,
            "device_code": message.device_code,
            "status": message.status.value if message.status else None,
            "sdp": message.sdp,
        },
        ensure_ascii=False,
    )


def decode(raw: str) -> Message:
    payload = json.loads(raw)
    status = payload.get("status")
    return Message(
        kind=MessageKind(payload["kind"]),
        device_code=payload.get("device_code", ""),
        status=DeviceStatus(status) if status else None,
        sdp=payload.get("sdp", ""),
    )
