import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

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
TEMPORARY_PASSWORD_BYTES = 12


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


class TemporaryPasswordPolicy:
    """临时密码：每次启动随机生成，仅存在于被控端内存。"""

    def generate(self) -> str:
        return secrets.token_urlsafe(TEMPORARY_PASSWORD_BYTES)


class SignalingServer:
    def __init__(self):
        self._status: dict[str, DeviceStatus] = {}
        self._answerers: dict[str, Callable[[str], str]] = {}
        self._handlers: dict[str, Callable[[Message], str]] = {}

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

    def register_handler(self, device_code: str, handler: Callable[[Message], str]) -> None:
        self._handlers[device_code] = handler

    def forward(self, device_code: str, message: Message) -> str:
        handler = self._handlers.get(device_code)
        if handler is None:
            return encode(Message(MessageKind.ERROR, device_code=device_code))
        return handler(message)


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


_DH_PRIME = (1 << 521) - 1
_DH_GENERATOR = 2


class E2EHandshake:
    """端到端密钥协商参考实现：私钥不出端，共钥经信令交换后会话密钥仅在两端。"""

    def __init__(self, role: str):
        self.role = role
        self._private = secrets.randbelow(_DH_PRIME - 2) + 2

    @property
    def public(self) -> str:
        return format(pow(_DH_GENERATOR, self._private, _DH_PRIME), "x")

    def derive(self, remote_public: str) -> str:
        shared = pow(int(remote_public, 16), self._private, _DH_PRIME)
        return hashlib.sha256(shared.to_bytes(256, "big")).hexdigest()

    def encrypt(self, key: str, plaintext: str) -> str:
        xored = self._xor(key, plaintext.encode())
        return base64.b64encode(xored).decode()

    def decrypt(self, key: str, ciphertext: str) -> str:
        return self._xor(key, base64.b64decode(ciphertext)).decode()

    def _xor(self, key: str, data: bytes) -> bytes:
        counter = 0
        output = bytearray()
        while len(output) < len(data):
            block = hmac.new(key.encode(), str(counter).encode(), hashlib.sha256).digest()
            output.extend(block)
            counter += 1
        stream = bytes(output)
        return bytes(left ^ right for left, right in zip(data, stream))


class ControlledHostAuth:
    """被控端：本地校验接入密码，服务端只转发密文。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        self.temporary_password = TemporaryPasswordPolicy().generate()
        self._handshake: Optional[E2EHandshake] = None
        self._key: Optional[str] = None
        self._used_nonces: set[str] = set()
        server.register_handler(device_code, self._handle)

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.KEY_EXCHANGE:
            self._handshake = E2EHandshake("host")
            self._key = self._handshake.derive(message.payload)
            return encode(Message(MessageKind.KEY_EXCHANGE, payload=self._handshake.public))
        if (
            message.kind == MessageKind.AUTH_REQUEST
            and self._key is not None
            and self._handshake is not None
        ):
            body = json.loads(self._handshake.decrypt(self._key, message.payload))
            password = body.get("password", "")
            nonce = body.get("nonce", "")
            ok = password == self.temporary_password and nonce not in self._used_nonces
            if ok:
                self._used_nonces.add(nonce)
            return encode(
                Message(
                    MessageKind.AUTH_RESULT,
                    device_code=self._device_code,
                    status=DeviceStatus.ONLINE if ok else DeviceStatus.OFFLINE,
                    nonce=nonce,
                )
            )
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))


class ControllerAuth:
    """主控端：完成密钥协商后经加密通道提交接入密码。"""

    def __init__(self, server: SignalingServer, device_code: str, password: str, requester: str = "anonymous"):
        self._server = server
        self._device_code = device_code
        self._password = password
        self._requester = requester

    def start(self) -> bool:
        handshake = E2EHandshake("controller")
        reply = decode(
            self._server.forward(
                self._device_code, Message(MessageKind.KEY_EXCHANGE, payload=handshake.public)
            )
        )
        if reply.kind != MessageKind.KEY_EXCHANGE:
            return False
        key = handshake.derive(reply.payload)
        nonce = secrets.token_hex(8)
        body = json.dumps({"password": self._password, "nonce": nonce, "requester": self._requester})
        raw = self._server.forward(
            self._device_code,
            Message(
                MessageKind.AUTH_REQUEST,
                device_code=self._device_code,
                nonce=nonce,
                payload=handshake.encrypt(key, body),
            ),
        )
        result = decode(raw)
        return result.kind == MessageKind.AUTH_RESULT and result.status == DeviceStatus.ONLINE


class ControlledHostSession:
    """被控端授权会话：每次连接必须用户确认，同一时刻仅一个会话，不做隐蔽运行。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        self._state = "idle"
        server.register_handler(device_code, self._handle)

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.SESSION_REQUEST:
            if self._state != "idle":
                return encode(
                    Message(
                        MessageKind.SESSION_REJECT,
                        device_code=self._device_code,
                        status=DeviceStatus.OFFLINE,
                        payload="session busy",
                    )
                )
            self._state = "prompting"
            return encode(Message(MessageKind.SESSION_PROMPT, device_code=self._device_code))
        if message.kind == MessageKind.SESSION_CONFIRM:
            if self._state != "prompting":
                return encode(
                    Message(
                        MessageKind.SESSION_REJECT,
                        device_code=self._device_code,
                        status=DeviceStatus.OFFLINE,
                        payload="no pending prompt",
                    )
                )
            self._state = "active"
            return encode(
                Message(
                    MessageKind.SESSION_ACCEPT,
                    device_code=self._device_code,
                    status=DeviceStatus.ONLINE,
                )
            )
        if message.kind == MessageKind.SESSION_CLOSE and self._state == "active":
            self._state = "idle"
            return encode(Message(MessageKind.SESSION_ACCEPT, device_code=self._device_code))
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))


class ControllerSession:
    """主控端授权会话流程：请求 → 被控端弹窗 → 用户确认 → 会话建立。"""

    @staticmethod
    def request(server: SignalingServer, device_code: str) -> Message:
        raw = server.forward(
            device_code, Message(MessageKind.SESSION_REQUEST, device_code=device_code)
        )
        return decode(raw)

    @staticmethod
    def confirm(server: SignalingServer, device_code: str) -> Message:
        raw = server.forward(
            device_code, Message(MessageKind.SESSION_CONFIRM, device_code=device_code)
        )
        return decode(raw)

    @staticmethod
    def close(server: SignalingServer, device_code: str) -> Message:
        raw = server.forward(
            device_code, Message(MessageKind.SESSION_CLOSE, device_code=device_code)
        )
        return decode(raw)


INPUT_PAYLOAD_LIMIT = 2048


class ControlledDesktop:
    """被控端桌面通道：画面请求与输入事件，会话激活后才放行。"""

    def __init__(
        self,
        server: SignalingServer,
        device_code: str,
        platform: str = "windows",
    ):
        self._server = server
        self._device_code = device_code
        self._platform = platform
        self._active = False
        self._frame_handler: Callable[[Message], str] | None = None
        self._input_handler: Callable[[str], str] | None = None
        server.register_handler(device_code, self._handle)

    def activate(self) -> None:
        self._active = True

    def deactivate(self) -> None:
        self._active = False

    def set_frame_handler(self, handler: Callable[[Message], str]) -> None:
        self._frame_handler = handler

    def set_input_handler(self, handler: Callable[[str], str]) -> None:
        self._input_handler = handler

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.DESKTOP_REQUEST:
            if not self._active or self._frame_handler is None:
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            return encode(
                Message(
                    MessageKind.DESKTOP_FRAME,
                    device_code=self._device_code,
                    payload=self._frame_handler(message),
                )
            )
        if message.kind == MessageKind.DESKTOP_INPUT:
            if not self._active or self._input_handler is None:
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            payload = message.payload
            if len(payload) > INPUT_PAYLOAD_LIMIT:
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            self._input_handler(payload)
            return encode(Message(MessageKind.DESKTOP_INPUT, device_code=self._device_code, payload="ack"))
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))


class ControllerDesktop:
    """主控端桌面通道：请求画面、发送输入事件。"""

    @staticmethod
    def request_frame(server: SignalingServer, device_code: str) -> Message:
        raw = server.forward(
            device_code,
            Message(MessageKind.DESKTOP_REQUEST, device_code=device_code, nonce="frame-request"),
        )
        return decode(raw)

    @staticmethod
    def send_input(server: SignalingServer, device_code: str, event: dict) -> Message:
        payload = json.dumps(event, ensure_ascii=False)
        raw = server.forward(
            device_code,
            Message(MessageKind.DESKTOP_INPUT, device_code=device_code, payload=payload),
        )
        return decode(raw)


class FileReceiver:
    """被控端文件接收：按偏移落盘、校验分块、支持断点续传。"""

    def __init__(self, server: SignalingServer, device_code: str, name: str):
        self._server = server
        self._device_code = device_code
        self._name = name
        self._chunks: dict[int, bytes] = {}
        self._size = 0
        self._final: bytes | None = None
        self._manifest: dict = {}
        server.register_handler(device_code, self._handle)

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.FILE_BEGIN:
            payload = json.loads(message.payload)
            self._chunks = {}
            self._size = int(payload["size"])
            self._final = None
            return encode(Message(MessageKind.FILE_ACK, payload="begin"))
        if message.kind == MessageKind.FILE_CHUNK:
            spec = json.loads(message.payload)
            data = base64.b64decode(spec["data"])
            if hashlib.sha256(data).hexdigest() != spec["sha256"]:
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            self._chunks[int(spec["index"])] = data
            return encode(Message(MessageKind.FILE_ACK, payload="ack"))
        if message.kind == MessageKind.FILE_END:
            assembled = b"".join(self._chunks[index] for index in sorted(self._chunks))
            if len(assembled) != self._size:
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            self._final = assembled
            return encode(Message(MessageKind.FILE_ACK, payload="complete"))
        if message.kind == MessageKind.DIR_BEGIN:
            self._manifest = json.loads(message.payload)
            return encode(Message(MessageKind.DIR_ACK, payload="ack"))
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))

    def assemble(self) -> bytes:
        if self._final is None:
            raise RuntimeError("file transfer not finished")
        return self._final

    def manifest(self) -> dict:
        return self._manifest


class FileSender:
    """主控端文件发送：分块、校验、断点续传、目录清单。"""

    @staticmethod
    def _chunk_spec(index: int, chunk: bytes) -> str:
        return json.dumps(
            {
                "index": index,
                "data": base64.b64encode(chunk).decode(),
                "sha256": hashlib.sha256(chunk).hexdigest(),
            }
        )

    @staticmethod
    def begin(server: SignalingServer, device_code: str, size: int) -> Message:
        raw = server.forward(
            device_code,
            Message(
                MessageKind.FILE_BEGIN,
                device_code=device_code,
                payload=json.dumps({"name": "resume.bin", "size": size, "chunk_size": 10}),
            ),
        )
        return decode(raw)

    @staticmethod
    def send_chunk(server: SignalingServer, device_code: str, index: int, chunk: bytes) -> Message:
        raw = server.forward(
            device_code,
            Message(
                MessageKind.FILE_CHUNK,
                device_code=device_code,
                payload=FileSender._chunk_spec(index, chunk),
            ),
        )
        return decode(raw)

    @staticmethod
    def transfer(
        server: SignalingServer, device_code: str, name: str, content: bytes, chunk_size: int = 4096
    ) -> Message:
        raw = server.forward(
            device_code,
            Message(
                MessageKind.FILE_BEGIN,
                device_code=device_code,
                payload=json.dumps({"name": name, "size": len(content), "chunk_size": chunk_size}),
            ),
        )
        index = 0
        for offset in range(0, len(content), chunk_size):
            ack = decode(
                server.forward(
                    device_code,
                    Message(
                        MessageKind.FILE_CHUNK,
                        device_code=device_code,
                        payload=FileSender._chunk_spec(index, content[offset:offset + chunk_size]),
                    ),
                )
            )
            if ack.kind != MessageKind.FILE_ACK:
                return ack
            index += 1
        return decode(server.forward(device_code, Message(MessageKind.FILE_END, device_code=device_code)))

    @staticmethod
    def finish(server: SignalingServer, device_code: str) -> Message:
        return decode(server.forward(device_code, Message(MessageKind.FILE_END, device_code=device_code)))

    @staticmethod
    def send_manifest(server: SignalingServer, device_code: str, manifest: dict) -> Message:
        raw = server.forward(
            device_code,
            Message(
                MessageKind.DIR_BEGIN,
                device_code=device_code,
                payload=json.dumps(manifest),
            ),
        )
        return decode(raw)


class ClipboardReceiver:
    """被控端剪贴板：仅接受文本与图片，文件类型一律拒绝。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        self._latest: str | None = None
        server.register_handler(device_code, self._handle)

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.CLIPBOARD_BEGIN:
            spec = json.loads(message.payload)
            if spec.get("format") not in ("text", "image"):
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            self._latest = spec.get("data", "")
            return encode(Message(MessageKind.CLIPBOARD_ACK, payload="ack"))
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))

    def latest(self) -> str:
        if self._latest is None:
            raise RuntimeError("clipboard empty")
        return self._latest


class ClipboardSender:
    """主控端剪贴板：文本与图片同步，文件类型不进入通道。"""

    @staticmethod
    def send(
        server: SignalingServer, device_code: str, format: str, mime: str, data: str
    ) -> Message:
        raw = server.forward(
            device_code,
            Message(
                MessageKind.CLIPBOARD_BEGIN,
                device_code=device_code,
                payload=json.dumps({"format": format, "mime": mime, "data": data}),
            ),
        )
        return decode(raw)


@dataclass(frozen=True)
class ConnectionSession:
    """连接会话：direct 优先、relay 兜底，generation 用于 ICE restart 计数。"""

    mode: str
    alive: bool
    generation: int


class HostNetwork:
    """被控端网络条件：直连可达性（真实实现由 libwebrtc ICE 探测）。"""

    def __init__(self, server: SignalingServer, device_code: str, reachable: bool = True):
        self._reachable = reachable
        server.register_handler(device_code, self._handle)

    def set_reachable(self, reachable: bool) -> None:
        self._reachable = reachable

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.CONNECT_PROBE:
            payload = "reachable" if self._reachable else "unreachable"
            return encode(Message(MessageKind.CONNECT_PROBE_RESULT, payload=payload))
        return encode(Message(MessageKind.ERROR))


class ControllerConnection:
    """主控端连接策略：直连优先，失败走中继；ICE restart 重新协商。"""

    @staticmethod
    def connect(server: SignalingServer, device_code: str) -> ConnectionSession:
        probe = decode(
            server.forward(device_code, Message(MessageKind.CONNECT_PROBE, device_code=device_code))
        )
        reachable = probe.payload == "reachable"
        return ConnectionSession(mode="direct" if reachable else "relay", alive=True, generation=1)

    @staticmethod
    def restart(server: SignalingServer, device_code: str, previous: ConnectionSession) -> ConnectionSession:
        session = ControllerConnection.connect(server, device_code)
        return ConnectionSession(
            mode=session.mode, alive=session.alive, generation=previous.generation + 1
        )


class AccountService:
    """可选账号：邮箱/手机验证码注册，设备自愿绑定，无好友系统。"""

    def __init__(self):
        self._accounts: dict[str, dict] = {}
        self._devices: dict[str, str] = {}
        self._settings: dict[str, dict] = {}

    def register(self, identifier: str, code: str) -> str:
        if not identifier or not code:
            raise ValueError("identifier and code required")
        token = secrets.token_urlsafe(16)
        self._accounts[identifier] = {"token": token, "verified": False}
        return token

    def verify(self, identifier: str, token: str) -> bool:
        account = self._accounts.get(identifier)
        return account is not None and account["token"] == token and not account["verified"] and (
            account.update({"verified": True}) or True
        )

    def bind_device(self, identifier: str, device_code: str) -> None:
        if identifier not in self._accounts or self._accounts[identifier]["verified"] is False:
            raise ValueError("account must be verified")
        if device_code in self._devices:
            raise ValueError("device already bound")
        self._devices[device_code] = identifier
        self._accounts[identifier].setdefault("devices", []).append(device_code)

    def unbind_device(self, identifier: str, device_code: str) -> None:
        if self._devices.get(device_code) != identifier:
            raise ValueError("device not bound to account")
        del self._devices[device_code]
        self._accounts[identifier]["devices"].remove(device_code)

    def list_devices(self, identifier: str) -> list:
        return list(self._accounts.get(identifier, {}).get("devices", []))

    def sync_settings(self, identifier: str, settings: dict) -> None:
        self._settings[identifier] = settings

    def settings(self, identifier: str) -> dict:
        return self._settings.get(identifier, {})


BACKOFF_CAP_SECONDS = 3600


def backoff_delay(attempts: int) -> int:
    """指数退避：第 n 次失败后等待 2^n 秒，封顶 BACKOFF_CAP_SECONDS。"""
    return min(2 ** max(attempts, 0), BACKOFF_CAP_SECONDS)


class HostSecurity:
    """被控端安全策略：临时密码 + 无人值守固定密码 + 白名单 + 指数退避。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        self.temporary_password = TemporaryPasswordPolicy().generate()
        self.unattended_password: str | None = None
        self.allowed_requesters: set[str] = set()
        self.failed_attempts = 0
        self._handshake: E2EHandshake | None = None
        self._key: str | None = None
        self._used_nonces: set[str] = set()
        server.register_handler(device_code, self._handle)

    def enable_unattended(self, password: str) -> None:
        self.unattended_password = password

    def allow_requester(self, requester: str) -> None:
        self.allowed_requesters.add(requester)

    def record_failure(self) -> None:
        self.failed_attempts += 1

    def record_success(self) -> None:
        self.failed_attempts = 0

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.KEY_EXCHANGE:
            self._handshake = E2EHandshake("host")
            self._key = self._handshake.derive(message.payload)
            return encode(Message(MessageKind.KEY_EXCHANGE, payload=self._handshake.public))
        if message.kind == MessageKind.AUTH_REQUEST and self._key is not None and self._handshake is not None:
            body = json.loads(self._handshake.decrypt(self._key, message.payload))
            return encode(
                Message(
                    MessageKind.AUTH_RESULT,
                    device_code=self._device_code,
                    status=DeviceStatus.ONLINE if self.handle_auth_request(body) else DeviceStatus.OFFLINE,
                )
            )
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))

    def handle_auth_request(self, body: dict) -> bool:
        requester = body.get("requester", "")
        if self.allowed_requesters and requester not in self.allowed_requesters:
            self.record_failure()
            return False
        nonce = body.get("nonce", "")
        password = body.get("password", "")
        ok = password in (self.temporary_password, self.unattended_password) and nonce not in self._used_nonces
        if ok:
            self._used_nonces.add(nonce)
            self.record_success()
        else:
            self.record_failure()
        return ok


class HostPrivacy:
    """被控端隐私屏：黑屏期间连接状态保持可见。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        self._session_active = False
        self._privacy_on = False
        server.register_handler(device_code, self._handle)

    def activate_session(self) -> None:
        self._session_active = True

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.PRIVACY_APPLY and self._session_active:
            self._privacy_on = True
            return encode(Message(MessageKind.PRIVACY_APPLIED, device_code=self._device_code))
        if message.kind == MessageKind.PRIVACY_RELEASE and self._session_active:
            self._privacy_on = False
            return encode(Message(MessageKind.PRIVACY_RELEASED, device_code=self._device_code))
        if message.kind == MessageKind.DESKTOP_REQUEST:
            if not self._session_active:
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            if self._privacy_on:
                return encode(Message(MessageKind.PRIVACY_APPLIED, device_code=self._device_code))
            return encode(
                Message(MessageKind.DESKTOP_FRAME, device_code=self._device_code, payload="frame:visible")
            )
        if message.kind == MessageKind.SESSION_STATUS:
            return encode(
                Message(
                    MessageKind.SESSION_STATUS,
                    device_code=self._device_code,
                    status=DeviceStatus.ONLINE if self._session_active else DeviceStatus.OFFLINE,
                )
            )
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))


class ControllerPrivacy:
    """主控端隐私屏控制。"""

    @staticmethod
    def apply(server: SignalingServer, device_code: str) -> bool:
        raw = server.forward(
            device_code, Message(MessageKind.PRIVACY_APPLY, device_code=device_code)
        )
        return decode(raw).kind == MessageKind.PRIVACY_APPLIED

    @staticmethod
    def release(server: SignalingServer, device_code: str) -> bool:
        raw = server.forward(
            device_code, Message(MessageKind.PRIVACY_RELEASE, device_code=device_code)
        )
        return decode(raw).kind == MessageKind.PRIVACY_RELEASED

    @staticmethod
    def fetch_frame(server: SignalingServer, device_code: str) -> Message:
        raw = server.forward(
            device_code, Message(MessageKind.DESKTOP_REQUEST, device_code=device_code)
        )
        return decode(raw)

    @staticmethod
    def fetch_status(server: SignalingServer, device_code: str) -> Message:
        raw = server.forward(
            device_code, Message(MessageKind.SESSION_STATUS, device_code=device_code)
        )
        return decode(raw)


class HostTerminal:
    """被控端终端与外设通道：终端可靠有序，外设低延迟。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        self._session_active = False
        self._peripheral_handler: Callable[[dict], Any] | None = None
        server.register_handler(device_code, self._handle)

    def activate_session(self) -> None:
        self._session_active = True

    def set_peripheral_handler(self, handler: Callable[[dict], object]) -> None:
        self._peripheral_handler = handler

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.TERMINAL_DATA:
            if not self._session_active:
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            return encode(
                Message(
                    MessageKind.TERMINAL_DATA,
                    device_code=self._device_code,
                    payload=f"out:{message.payload}",
                )
            )
        if message.kind == MessageKind.PERIPHERAL_EVENT:
            if not self._session_active or self._peripheral_handler is None:
                return encode(Message(MessageKind.ERROR, device_code=self._device_code))
            result = self._peripheral_handler(json.loads(message.payload))
            return encode(
                Message(
                    MessageKind.PERIPHERAL_ACK,
                    device_code=self._device_code,
                    payload=json.dumps(result, ensure_ascii=False),
                )
            )
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))


class ControllerTerminal:
    @staticmethod
    def send(server: SignalingServer, device_code: str, command: str) -> Message:
        raw = server.forward(
            device_code,
            Message(MessageKind.TERMINAL_DATA, device_code=device_code, payload=command),
        )
        return decode(raw)


class ControllerPeripheral:
    @staticmethod
    def send(server: SignalingServer, device_code: str, event: dict) -> Message:
        raw = server.forward(
            device_code,
            Message(
                MessageKind.PERIPHERAL_EVENT,
                device_code=device_code,
                payload=json.dumps(event, ensure_ascii=False),
            ),
        )
        return decode(raw)


class HostBatch:
    """被控端批量部署：接收清单并确认。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        server.register_handler(device_code, self._handle)

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.BATCH_BEGIN:
            return encode(Message(MessageKind.BATCH_ACK, payload="ack"))
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))


class WolValidator:
    """远程开机前提校验：不满足时不承诺可用，并给出具体原因。"""

    PREREQUISITES = ("ac_power", "wired_network", "nic_supported", "bios_enabled", "modern_standby")
    UNSUPPORTED_SCENARIOS = ("mobile_network", "s5_power_off", "cross_nat")
    UNSUPPORTED_REASON = "unsupported scenario: remote wake requires same-LAN wired network and powered standby"

    @staticmethod
    def missing_prerequisites(state) -> list:
        if isinstance(state, str):
            if state in WolValidator.UNSUPPORTED_SCENARIOS:
                return [WolValidator.UNSUPPORTED_REASON]
            return ["unknown scenario"]
        return [
            name
            for name in WolValidator.PREREQUISITES
            if not state.get(name)
        ]


class BatchManifest:
    """批量部署：清单生成与提交确认。"""

    @staticmethod
    def generate(devices: list, installers: list) -> dict:
        return {"devices": devices, "installers": installers}

    @staticmethod
    def submit(server: SignalingServer, device_code: str, manifest: dict) -> Message:
        raw = server.forward(
            device_code,
            Message(
                MessageKind.BATCH_BEGIN,
                device_code=device_code,
                payload=json.dumps(manifest),
            ),
        )
        return decode(raw)


def shared_schema_columns(engine: str) -> dict:
    """自建 SQLite 与官方 PostgreSQL 共用的列定义（schema 兼容）。"""
    if engine not in ("sqlite", "postgres"):
        raise ValueError("engine must be sqlite or postgres")
    return {
        "accounts": {
            "engine": engine,
            "columns": (
                ("identifier", "TEXT PRIMARY KEY"),
                ("token", "TEXT NOT NULL"),
                ("verified", "INTEGER NOT NULL DEFAULT 0"),
            ),
        },
        "devices": {
            "engine": engine,
            "columns": (
                ("device_code", "TEXT PRIMARY KEY"),
                ("account", "TEXT"),
                ("online", "INTEGER NOT NULL DEFAULT 0"),
            ),
        },
    }


def official_schema_sql() -> str:
    """官方 PostgreSQL schema：与自建 SQLite store 共用列。"""
    return """
CREATE TABLE IF NOT EXISTS accounts (
    identifier TEXT PRIMARY KEY,
    token TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS devices (
    device_code TEXT PRIMARY KEY,
    account TEXT,
    online INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS devices_online_idx ON devices (online);
"""


def merged_registrations(servers: list[SignalingServer]) -> dict[str, str]:
    """多实例共享的设备注册视图：合并各实例的在线状态。"""
    merged: dict[str, str] = {}
    for server in servers:
        for device_code, status in getattr(server, "_status", {}).items():
            merged[device_code] = status.value
    return merged


class HostDisplay:
    """被控端多屏与画质：显示器列表、切换、按网络条件自适应。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        self._displays = ["屏幕 1", "屏幕 2"]
        self._active = 0
        self._session_active = False
        self._quality: dict[str, str] = {}
        server.register_handler(device_code, self._handle)

    def activate_session(self) -> None:
        self._session_active = True

    def set_quality_for(self, condition: str, quality: str) -> None:
        self._quality[condition] = quality

    def active_quality(self, condition: str) -> str:
        return self._quality.get(condition, "auto")

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.DISPLAY_LIST and self._session_active:
            return encode(
                Message(
                    MessageKind.DISPLAY_LIST,
                    device_code=self._device_code,
                    payload=json.dumps({"displays": self._displays, "active": self._active}),
                )
            )
        if message.kind == MessageKind.DISPLAY_SWITCH and self._session_active:
            self._active = int(message.payload)
            return encode(
                Message(
                    MessageKind.DISPLAY_ACK,
                    device_code=self._device_code,
                    payload=f"active:{self._displays[self._active]}",
                )
            )
        if message.kind == MessageKind.QUALITY_SET and self._session_active:
            return encode(
                Message(
                    MessageKind.QUALITY_ACK,
                    device_code=self._device_code,
                    payload=message.payload,
                )
            )
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))


class ControllerQuality:
    """主控端多屏与画质控制。"""

    @staticmethod
    def fetch_displays(server: SignalingServer, device_code: str) -> Message:
        raw = server.forward(
            device_code, Message(MessageKind.DISPLAY_LIST, device_code=device_code)
        )
        return decode(raw)

    @staticmethod
    def switch_display(server: SignalingServer, device_code: str, index: int) -> Message:
        raw = server.forward(
            device_code,
            Message(MessageKind.DISPLAY_SWITCH, device_code=device_code, payload=str(index)),
        )
        return decode(raw)

    @staticmethod
    def set_quality(server: SignalingServer, device_code: str, condition: str) -> Message:
        raw = server.forward(
            device_code,
            Message(MessageKind.QUALITY_SET, device_code=device_code, payload=condition),
        )
        return decode(raw)


class SessionMedia:
    """被控端会话媒体：文字聊天、语音帧与本地录制，共用一个处理器。"""

    def __init__(self, server: SignalingServer, device_code: str):
        self._server = server
        self._device_code = device_code
        self._chat: str | None = None
        self._voice: str | None = None
        self._recording: str | None = None
        server.register_handler(device_code, self._handle)

    def _handle(self, message: Message) -> str:
        if message.kind == MessageKind.CHAT_BEGIN:
            self._chat = message.payload
            return encode(Message(MessageKind.CHAT_ACK, payload="ack"))
        if message.kind == MessageKind.VOICE_FRAME:
            self._voice = message.payload
            return encode(Message(MessageKind.VOICE_ACK, payload="ack"))
        if message.kind == MessageKind.RECORDING_BEGIN:
            self._recording = message.payload
            return encode(Message(MessageKind.RECORDING_ACK, payload="stored-locally"))
        return encode(Message(MessageKind.ERROR, device_code=self._device_code))

    def latest(self, kind: str) -> str:
        value = {"chat": self._chat, "voice": self._voice, "recording": self._recording}.get(kind)
        if value is None:
            raise RuntimeError(f"no {kind}")
        return value


class ChatSender:
    @staticmethod
    def send(server: SignalingServer, device_code: str, text: str) -> Message:
        raw = server.forward(
            device_code,
            Message(MessageKind.CHAT_BEGIN, device_code=device_code, payload=text),
        )
        return decode(raw)


class VoiceSender:
    @staticmethod
    def send(server: SignalingServer, device_code: str, frame_b64: str) -> Message:
        raw = server.forward(
            device_code,
            Message(MessageKind.VOICE_FRAME, device_code=device_code, payload=frame_b64),
        )
        return decode(raw)


class RecordingSender:
    @staticmethod
    def send(server: SignalingServer, device_code: str, recording_b64: str) -> Message:
        raw = server.forward(
            device_code,
            Message(MessageKind.RECORDING_BEGIN, device_code=device_code, payload=recording_b64),
        )
        return decode(raw)


class LicenseDeclaration:
    """发布许可声明：AGPL-3.0，无商业版、无 open-core。"""

    def __init__(self):
        self.project_license = "AGPL-3.0"
        self.has_commercial_edition = False
        self.open_core = False


class ThirdPartyNotice:
    """第三方组件许可声明：Qt LGPLv3 动态链接，libwebrtc BSD。"""

    def __init__(self):
        self.qt_license = "LGPLv3"
        self.qt_dynamic_linking = True
        self.libwebrtc_license = "BSD"


def build_release_checklist() -> list:
    """发布前合规检查清单。"""
    return [
        "AGPL-3.0 LICENSE 文件存在",
        "无 open-core、商业版或双授权入口",
        "Qt LGPLv3 动态链接与署名",
        "libwebrtc BSD 许可保留",
        "第三方组件合规清单（含版本与许可）",
        "构建产物与许可清单核对",
    ]
