import base64
import json
import unittest

from shared.protocol.messages import (
    Message,
    MessageKind,
    decode,
    encode,
)
from shared.protocol.session import (
    ClipboardReceiver,
    ClipboardSender,
    SignalingServer,
)


class ClipboardSyncTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.receiver = ClipboardReceiver(self.server, "ABCD EFGH JKLM")

    def test_text_clipboard_roundtrip(self):
        result = ClipboardSender.send(
            self.server, "ABCD EFGH JKLM", "text", "plain", "hello clipboard"
        )

        self.assertEqual(result.kind, MessageKind.CLIPBOARD_ACK)
        self.assertEqual(self.receiver.latest(), "hello clipboard")

    def test_image_clipboard_roundtrip(self):
        image = bytes(range(256))
        result = ClipboardSender.send(
            self.server,
            "ABCD EFGH JKLM",
            "image",
            "png",
            base64.b64encode(image).decode(),
        )

        self.assertEqual(result.kind, MessageKind.CLIPBOARD_ACK)
        self.assertEqual(base64.b64decode(self.receiver.latest()), image)

    def test_file_clipboard_type_is_rejected(self):
        result = ClipboardSender.send(
            self.server, "ABCD EFGH JKLM", "file", "octet-stream", "ignored"
        )

        self.assertEqual(result.kind, MessageKind.ERROR)


if __name__ == "__main__":
    unittest.main()
