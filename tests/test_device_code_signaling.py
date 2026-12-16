import tempfile
import unittest
from pathlib import Path

from shared.protocol.messages import (
    DeviceStatus,
    Message,
    MessageKind,
    decode,
    encode,
)
from shared.protocol.session import (
    DEVICE_CODE_ALPHABET,
    ControlledHost,
    Controller,
    DeviceIdentity,
    SignalingServer,
)


class DeviceCodeSignalingTests(unittest.TestCase):
    def test_device_code_is_high_entropy_and_stable_after_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            identity_path = Path(directory) / "identity.json"
            first = DeviceIdentity.load_or_create(identity_path)
            second = DeviceIdentity.load_or_create(identity_path)
            other = DeviceIdentity.load_or_create(Path(directory) / "other-identity.json")

            self.assertEqual(first.device_code, second.device_code)
            characters = first.device_code.replace(" ", "")
            self.assertEqual(len(characters), 12)
            self.assertTrue(set(characters).issubset(set(DEVICE_CODE_ALPHABET)))
            self.assertNotEqual(first.device_code, other.device_code)

    def test_signaling_contract_message_sequence(self):
        server = SignalingServer()
        code = "ABCD EFGH JKLM"

        registered = decode(server.handle(encode(Message(MessageKind.REGISTER, device_code=code))))
        self.assertEqual(registered.kind, MessageKind.STATUS)
        self.assertEqual(registered.status, DeviceStatus.ONLINE)

        queried = decode(server.handle(encode(Message(MessageKind.QUERY, device_code=code))))
        self.assertEqual(queried.status, DeviceStatus.ONLINE)
        self.assertEqual(
            decode(server.handle(encode(Message(MessageKind.QUERY, device_code="ZZZZ ZZZZ ZZZZ")))).status,
            DeviceStatus.OFFLINE,
        )

        server.register_answerer(code, lambda offer: "answer:" + offer)
        answered = decode(server.handle(encode(Message(MessageKind.OFFER, device_code=code, sdp="offer-1"))))
        self.assertEqual(answered.kind, MessageKind.ANSWER)
        self.assertEqual(answered.sdp, "answer:offer-1")

        rejected = decode(server.handle(encode(Message(MessageKind.OFFER, device_code="ZZZZ ZZZZ ZZZZ", sdp="x"))))
        self.assertEqual(rejected.kind, MessageKind.ERROR)

    def test_controlled_host_registers_and_controller_sees_online_status(self):
        with tempfile.TemporaryDirectory() as directory:
            server = SignalingServer()
            controlled_host = ControlledHost(
                server, state_path=Path(directory) / "controlled-identity.json"
            )
            controlled_host.start()
            controller = Controller(server)

            self.assertEqual(controller.query(controlled_host.device_code), "online")
            self.assertEqual(controller.query("ZZZZ ZZZZ ZZZZ"), "offline")

    def test_offer_reaches_controlled_host_and_answer_is_returned(self):
        with tempfile.TemporaryDirectory() as directory:
            server = SignalingServer()
            controlled_host = ControlledHost(
                server,
                answer_prefix="answer-for:",
                state_path=Path(directory) / "controlled-identity.json",
            )
            controlled_host.start()
            controller = Controller(server)

            session = controller.connect(controlled_host.device_code, offer_sdp="test-offer")

            self.assertTrue(session.established)
            self.assertEqual(session.answer_sdp, "answer-for:test-offer")
            self.assertEqual(session.device_code, controlled_host.device_code)


if __name__ == "__main__":
    unittest.main()
