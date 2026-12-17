import unittest

from shared.protocol.session import (
    AccountService,
    SignalingServer,
)


class AccountDeviceBindingTests(unittest.TestCase):
    def test_register_and_verify_with_email_or_phone(self):
        service = AccountService()

        token = service.register("user@example.com", "code-123")

        self.assertTrue(service.verify("user@example.com", token))
        self.assertFalse(service.verify("user@example.com", "wrong-token"))

    def test_anonymous_connection_does_not_require_account(self):
        server = SignalingServer()
        from shared.protocol.messages import decode

        reply = decode(server.handle('{"kind":"query_device","device_code":"ABCD EFGH JKLM"}'))
        self.assertEqual(reply.kind.value, "device_status")
        self.assertEqual(reply.status.value, "offline")

    def test_device_binding_is_voluntary_and_one_to_one(self):
        service = AccountService()
        token = service.register("user@example.com", "code-123")
        service.verify("user@example.com", token)

        service.bind_device("user@example.com", "ABCD EFGH JKLM")
        self.assertEqual(service.list_devices("user@example.com"), ["ABCD EFGH JKLM"])

        with self.assertRaises(ValueError):
            service.bind_device("other@example.com", "ABCD EFGH JKLM")

    def test_unbind_frees_device_for_anonymous_use(self):
        service = AccountService()
        token = service.register("user@example.com", "code-123")
        service.verify("user@example.com", token)
        service.bind_device("user@example.com", "ABCD EFGH JKLM")

        service.unbind_device("user@example.com", "ABCD EFGH JKLM")

        self.assertEqual(service.list_devices("user@example.com"), [])

    def test_settings_sync_across_devices(self):
        service = AccountService()
        token = service.register("user@example.com", "code-123")
        service.verify("user@example.com", token)

        service.sync_settings("user@example.com", {"theme": "dark"})
        self.assertEqual(service.settings("user@example.com"), {"theme": "dark"})


if __name__ == "__main__":
    unittest.main()
