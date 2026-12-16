import json
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from shared.protocol.messages import (
    DeviceStatus,
    Message,
    MessageKind,
    decode,
    encode,
)


DEVICE_CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
DEVICE_CODE_LENGTH = 12
DEFAULT_IDENTITY_PATH = Path(".yuancheng/controlled-host/identity.json")


@dataclass(frozen=True)
class DeviceIdentity:
    device_code: str

    @classmethod
    def load_or_create(cls, path: Path) -> "DeviceIdentity":
        if path.exists():
            payload = json.loads(path.read_text(encoding="utf-8"))
            return cls(payload["device_code"])
        characters = [secrets.choice(DEVICE_CODE_ALPHABET) for _ in range(DEVICE_CODE_LENGTH)]
        device_code = " ".join("".join(characters[index:index + 4]) for index in range(0, DEVICE_CODE_LENGTH, 4))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"device_code": device_code}), encoding="utf-8")
        return cls(device_code)


class SignalingServer:
    def __init__(self):
        self._status: dict[str, DeviceStatus] = {}
        self._answerers: dict[str, Callable[[str], str]] = {}

    def handle(self, raw: str) -> str:
        message = decode(raw)
        if message.kind == MessageKind.REGISTER:
            self._status[message.device_code] = DeviceStatus.ONLINE
            return encode(Message(MessageKind.STATUS, device_code=message.device_code, status=DeviceStatus.ONLINE))
        if message.kind == MessageKind.QUERY:
            status = self._status.get(message.device_code, DeviceStatus.OFFLINE)
            return encode(Message(MessageKind.STATUS, device_code=message.device_code, status=status))
        if message.kind == MessageKind.OFFER:
            answerer = self._answerers.get(message.device_code)
            if answerer is None:
                return encode(Message(MessageKind.ERROR, device_code=message.device_code))
            answer = answerer(message.sdp)
            return encode(Message(MessageKind.ANSWER, device_code=message.device_code, sdp=answer))
        return encode(Message(MessageKind.ERROR))

    def register_answerer(self, device_code: str, answerer: Callable[[str], str]) -> None:
        self._answerers[device_code] = answerer


@dataclass(frozen=True)
class Session:
    device_code: str
    offer_sdp: str
    answer_sdp: str
    established: bool


class ControlledHost:
    def __init__(
        self,
        server: SignalingServer,
        answer_prefix: str = "answer:",
        state_path: Optional[Path] = None,
    ):
        self._server = server
        self._answer_prefix = answer_prefix
        self._state_path = state_path or DEFAULT_IDENTITY_PATH
        self._identity: Optional[DeviceIdentity] = None

    @property
    def device_code(self) -> str:
        if self._identity is None:
            self.start()
        return self._identity.device_code  # type: ignore[union-attr]

    def start(self) -> None:
        self._identity = DeviceIdentity.load_or_create(self._state_path)
        self._server.register_answerer(
            self._identity.device_code,
            lambda offer: self._answer_prefix + offer,
        )
        self._server.handle(
            encode(Message(MessageKind.REGISTER, device_code=self._identity.device_code))
        )


class Controller:
    def __init__(self, server: SignalingServer):
        self._server = server

    def query(self, device_code: str) -> str:
        reply = decode(self._server.handle(encode(Message(MessageKind.QUERY, device_code=device_code))))
        return reply.status.value if reply.status else ""

    def connect(self, device_code: str, offer_sdp: str) -> Session:
        raw = self._server.handle(
            encode(Message(MessageKind.OFFER, device_code=device_code, sdp=offer_sdp))
        )
        answer = decode(raw)
        return Session(
            device_code=device_code,
            offer_sdp=offer_sdp,
            answer_sdp=answer.sdp,
            established=answer.kind == MessageKind.ANSWER and bool(answer.sdp),
        )
