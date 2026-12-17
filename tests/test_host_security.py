import unittest

from shared.protocol.session import (
    ControllerAuth,
    HostSecurity,
    SignalingServer,
    backoff_delay,
)


class HostSecurityTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.host = HostSecurity(self.server, "ABCD EFGH JKLM")

    def _auth(self, password):
        controller = ControllerAuth(self.server, "ABCD EFGH JKLM", password)
        return controller.start()

    def test_temporary_password_still_works(self):
        self.assertTrue(self._auth(self.host.temporary_password))

    def test_unattended_fixed_password_accepted(self):
        self.host.enable_unattended("fixed-secret")
        self.assertTrue(self._auth("fixed-secret"))
        self.assertFalse(self._auth("wrong-fixed"))

    def test_whitelist_rejects_unknown_requester(self):
        self.host.allow_requester("trusted-host")
        controller = ControllerAuth(self.server, "ABCD EFGH JKLM", self.host.temporary_password)
        controller._password = "ok"

        result = self.host.handle_auth_request(
            {"password": self.host.temporary_password, "nonce": "n1", "requester": "unknown"}
        )
        self.assertFalse(result)
        self.assertTrue(self.host.handle_auth_request(
            {"password": self.host.temporary_password, "nonce": "n2", "requester": "trusted-host"}
        ))

    def test_backoff_delay_doubles_and_resets(self):
        self.assertEqual(backoff_delay(0), 1)
        self.assertEqual(backoff_delay(1), 2)
        self.assertEqual(backoff_delay(4), 16)
        self.assertEqual(backoff_delay(7), 128)

    def test_failed_attempts_increase_and_reset(self):
        self.assertEqual(self.host.failed_attempts, 0)
        self.host.record_failure()
        self.host.record_failure()
        self.assertEqual(self.host.failed_attempts, 2)
        self.host.record_success()
        self.assertEqual(self.host.failed_attempts, 0)


if __name__ == "__main__":
    unittest.main()
