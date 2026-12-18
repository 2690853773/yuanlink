import json
from dataclasses import dataclass, field
from enum import Enum


class MessageKind(str, Enum):
    REGISTER = "register_device"
    QUERY = "query_device"
    STATUS = "device_status"
    OFFER = "offer"
    ANSWER = "answer"
    ERROR = "error"
    KEY_EXCHANGE = "key_exchange"
    AUTH_REQUEST = "auth_request"
    AUTH_RESULT = "auth_result"
    SESSION_REQUEST = "session_request"
    SESSION_PROMPT = "session_prompt"
    SESSION_CONFIRM = "session_confirm"
    SESSION_ACCEPT = "session_accept"
    SESSION_REJECT = "session_reject"
    SESSION_CLOSE = "session_close"
    DESKTOP_REQUEST = "desktop_request"
    DESKTOP_FRAME = "desktop_frame"
    DESKTOP_INPUT = "desktop_input"
    FILE_BEGIN = "file_begin"
    FILE_CHUNK = "file_chunk"
    FILE_END = "file_end"
    FILE_ACK = "file_ack"
    DIR_BEGIN = "dir_begin"
    DIR_ACK = "dir_ack"
    CLIPBOARD_BEGIN = "clipboard_begin"
    CLIPBOARD_ACK = "clipboard_ack"
    CONNECT_PROBE = "connect_probe"
    CONNECT_PROBE_RESULT = "connect_probe_result"
    PRIVACY_APPLY = "privacy_apply"
    PRIVACY_RELEASE = "privacy_release"
    PRIVACY_APPLIED = "privacy_applied"
    PRIVACY_RELEASED = "privacy_released"
    SESSION_STATUS = "session_status"
    TERMINAL_DATA = "terminal_data"
    PERIPHERAL_EVENT = "peripheral_event"
    PERIPHERAL_ACK = "peripheral_ack"
    BATCH_BEGIN = "batch_begin"
    BATCH_ACK = "batch_ack"
    DISPLAY_LIST = "display_list"
    DISPLAY_SWITCH = "display_switch"
    DISPLAY_ACK = "display_ack"
    QUALITY_SET = "quality_set"
    QUALITY_ACK = "quality_ack"
    CHAT_BEGIN = "chat_begin"
    CHAT_ACK = "chat_ack"
    VOICE_FRAME = "voice_frame"
    VOICE_ACK = "voice_ack"
    RECORDING_BEGIN = "recording_begin"
    RECORDING_ACK = "recording_ack"


class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"


@dataclass(frozen=True)
class Message:
    kind: MessageKind
    device_code: str = ""
    status: DeviceStatus | None = None
    sdp: str = ""
    nonce: str = ""
    payload: str = ""


def encode(message: Message) -> str:
    return json.dumps(
        {
            "kind": message.kind.value,
            "device_code": message.device_code,
            "status": message.status.value if message.status else None,
            "sdp": message.sdp,
            "nonce": message.nonce,
            "payload": message.payload,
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
        nonce=payload.get("nonce", ""),
        payload=payload.get("payload", ""),
    )
