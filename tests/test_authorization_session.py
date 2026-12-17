import unittest

from shared.protocol.messages import (
    DeviceStatus,
    Message,
    MessageKind,
    decode,
    encode,
)
from shared.protocol.session import (
    ControllerSession,
    ControlledHostSession,
    SignalingServer,
)


class AuthorizationSessionTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.host = ControlledHostSession(self.server, "ABCD EFGH JKLM")

    def test_session_not_established_without_user_confirmation(self):
        result = ControllerSession.request(self.server, "ABCD EFGH JKLM")

        self.assertEqual(result.kind, MessageKind.SESSION_PROMPT)
        confirmed = ControllerSession.confirm(self.server, "ABCD EFGH JKLM")
        self.assertEqual(confirmed.kind, MessageKind.SESSION_ACCEPT)
        self.assertEqual(confirmed.status, DeviceStatus.ONLINE)

    def test_second_connection_rejected_while_session_active(self):
        ControllerSession.request(self.server, "ABCD EFGH JKLM")
        ControllerSession.confirm(self.server, "ABCD EFGH JKLM")

        second = ControllerSession.request(self.server, "ABCD EFGH JKLM")

        self.assertEqual(second.kind, MessageKind.SESSION_REJECT)
        self.assertEqual(second.status, DeviceStatus.OFFLINE)

    def test_second_connection_rejected_while_prompt_pending(self):
        ControllerSession.request(self.server, "ABCD EFGH JKLM")

        second = ControllerSession.request(self.server, "ABCD EFGH JKLM")

        self.assertEqual(second.kind, MessageKind.SESSION_REJECT)

    def test_close_frees_session_slot(self):
        ControllerSession.request(self.server, "ABCD EFGH JKLM")
        ControllerSession.confirm(self.server, "ABCD EFGH JKLM")
        ControllerSession.close(self.server, "ABCD EFGH JKLM")

        third = ControllerSession.request(self.server, "ABCD EFGH JKLM")

        self.assertEqual(third.kind, MessageKind.SESSION_PROMPT)

    def test_confirm_without_prompt_is_rejected(self):
        result = ControllerSession.confirm(self.server, "ABCD EFGH JKLM")

        self.assertEqual(result.kind, MessageKind.SESSION_REJECT)

    def test_unknown_device_cannot_open_session(self):
        result = ControllerSession.request(self.server, "ZZZZ ZZZZ ZZZZ")

        self.assertEqual(result.kind, MessageKind.ERROR)


if __name__ == "__main__":
    unittest.main()
