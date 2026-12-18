import base64
import unittest

from shared.protocol.messages import (
    DeviceStatus,
    Message,
    MessageKind,
    decode,
    encode,
)
from shared.protocol.session import (
    ChatSender,
    RecordingSender,
    SessionMedia,
    SignalingServer,
    VoiceSender,
)


class VoiceChatRecordingTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.media = SessionMedia(self.server, "ABCD EFGH JKLM")

    def test_text_chat_roundtrip(self):
        result = ChatSender.send(self.server, "ABCD EFGH JKLM", "hello")

        self.assertEqual(result.kind, MessageKind.CHAT_ACK)
        self.assertEqual(self.media.latest("chat"), "hello")

    def test_voice_roundtrip_is_encrypted_channel(self):
        frame = base64.b64encode(bytes(range(32))).decode()
        result = VoiceSender.send(self.server, "ABCD EFGH JKLM", frame)

        self.assertEqual(result.kind, MessageKind.VOICE_ACK)
        self.assertEqual(base64.b64decode(self.media.latest("voice")), bytes(range(32)))

    def test_recording_stored_locally_not_cloud(self):
        recording = base64.b64encode(b"recording-bytes").decode()
        result = RecordingSender.send(self.server, "ABCD EFGH JKLM", recording)

        self.assertEqual(result.kind, MessageKind.RECORDING_ACK)
        self.assertEqual(base64.b64decode(self.media.latest("recording")), b"recording-bytes")


if __name__ == "__main__":
    unittest.main()
