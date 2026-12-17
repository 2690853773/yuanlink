import unittest

from shared.protocol.session import (
    BatchManifest,
    HostBatch,
    SignalingServer,
    WolValidator,
)


class WolBatchTests(unittest.TestCase):
    def test_wol_succeeds_with_full_prerequisites(self):
        missing = WolValidator.missing_prerequisites(
            {
                "ac_power": True,
                "wired_network": True,
                "nic_supported": True,
                "bios_enabled": True,
                "modern_standby": True,
            }
        )

        self.assertEqual(missing, [])

    def test_wol_reports_each_missing_prerequisite(self):
        missing = WolValidator.missing_prerequisites(
            {
                "ac_power": False,
                "wired_network": True,
                "nic_supported": True,
                "bios_enabled": True,
                "modern_standby": False,
            }
        )

        self.assertIn("ac_power", missing)
        self.assertIn("modern_standby", missing)

    def test_unsupported_scenarios_are_explicitly_unsupported(self):
        for scenario in ("mobile_network", "s5_power_off", "cross_nat"):
            reasons = WolValidator.missing_prerequisites(scenario)

            self.assertTrue(reasons)
            self.assertIn("unsupported", reasons[0])

    def test_batch_manifest_accepts_file_list(self):
        server = SignalingServer()
        HostBatch(server, "ABCD EFGH JKLM")
        manifest = BatchManifest.generate(["device-a", "device-b"], ["agent-setup.exe"])

        result = BatchManifest.submit(server, "ABCD EFGH JKLM", manifest)

        self.assertEqual(result.kind.value, "batch_ack")


if __name__ == "__main__":
    unittest.main()
