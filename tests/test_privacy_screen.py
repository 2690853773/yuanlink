import unittest

from shared.protocol.messages import (
    DeviceStatus,
    Message,
    MessageKind,
    decode,
    encode,
)
from shared.protocol.session import (
    ControllerPrivacy,
    HostPrivacy,
    SignalingServer,
)


class PrivacyScreenTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.host = HostPrivacy(self.server, "ABCD EFGH JKLM")

    def test_privacy_screen_hides_frame_but_keeps_session_state(self):
        self.host.activate_session()

        self.assertTrue(ControllerPrivacy.apply(self.server, "ABCD EFGH JKLM"))

        frame = ControllerPrivacy.fetch_frame(self.server, "ABCD EFGH JKLM")
        self.assertEqual(frame.kind, MessageKind.PRIVACY_APPLIED)

        self.assertTrue(ControllerPrivacy.fetch_status(self.server, "ABCD EFGH JKLM").status == DeviceStatus.ONLINE)

    def test_release_restores_frame(self):
        self.host.activate_session()
        ControllerPrivacy.apply(self.server, "ABCD EFGH JKLM")
        self.assertEqual(
            ControllerPrivacy.fetch_frame(self.server, "ABCD EFGH JKLM").kind,
            MessageKind.PRIVACY_APPLIED,
        )

        self.assertTrue(ControllerPrivacy.release(self.server, "ABCD EFGH JKLM"))

        frame = ControllerPrivacy.fetch_frame(self.server, "ABCD EFGH JKLM")
        self.assertEqual(frame.kind, MessageKind.DESKTOP_FRAME)


if __name__ == "__main__":
    unittest.main()
