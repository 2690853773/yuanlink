import json
import secrets
import unittest

from shared.protocol.messages import (
    DeviceStatus,
    Message,
    MessageKind,
    decode,
    encode,
)
from shared.protocol.session import (
    ControlledHostAuth,
    ControllerAuth,
    SignalingServer,
    TemporaryPasswordPolicy,
)


class E2EEncryptionTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.server_events = []
        self.original_forward = self.server.forward

        def recording_forward(device_code, message):
            self.server_events.append(encode(message))
            return self.original_forward(device_code, message)

        self.server.forward = recording_forward

    def test_handshake_derives_shared_key_and_auth_succeeds(self):
        host = ControlledHostAuth(self.server, "ABCD EFGH JKLM")
        controller = ControllerAuth(self.server, "ABCD EFGH JKLM", host.temporary_password)

        self.assertTrue(controller.start())

    def test_server_never_sees_the_password(self):
        host = ControlledHostAuth(self.server, "ABCD EFGH JKLM")
        password = host.temporary_password
        controller = ControllerAuth(self.server, "ABCD EFGH JKLM", password)

        self.assertTrue(controller.start())
        for event in self.server_events:
            self.assertNotIn(password, event)

    def test_wrong_password_is_rejected(self):
        host = ControlledHostAuth(self.server, "ABCD EFGH JKLM")
        controller = ControllerAuth(self.server, "ABCD EFGH JKLM", "wrong-password")

        self.assertFalse(controller.start())

    def test_temporary_password_is_random_per_start(self):
        first = TemporaryPasswordPolicy()
        second = TemporaryPasswordPolicy()

        self.assertNotEqual(first.generate(), second.generate())
        self.assertNotEqual(first.generate(), first.generate())

    def test_replayed_auth_request_is_rejected(self):
        host = ControlledHostAuth(self.server, "ABCD EFGH JKLM")
        controller = ControllerAuth(self.server, "ABCD EFGH JKLM", host.temporary_password)

        self.assertTrue(controller.start())
        captured = [event for event in self.server_events if '"auth_request"' in event]
        self.assertEqual(len(captured), 1)
        replayed = self.server.forward("ABCD EFGH JKLM", decode(captured[0]))
        result = decode(replayed)
        self.assertEqual(result.kind, MessageKind.AUTH_RESULT)
        self.assertNotEqual(result.status, DeviceStatus.ONLINE.value)

    def test_unknown_device_auth_is_rejected(self):
        host = ControlledHostAuth(self.server, "ABCD EFGH JKLM")
        controller = ControllerAuth(self.server, "ZZZZ ZZZZ ZZZZ", "7Kp2Qx")

        self.assertFalse(controller.start())


if __name__ == "__main__":
    unittest.main()
