import json
import unittest

from shared.protocol.messages import (
    Message,
    MessageKind,
    decode,
)
from shared.protocol.session import (
    ControllerQuality,
    HostDisplay,
    SignalingServer,
)


class MultiScreenQualityTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.host = HostDisplay(self.server, "ABCD EFGH JKLM")
        self.host.activate_session()

    def test_display_list_lists_screens(self):
        result = ControllerQuality.fetch_displays(self.server, "ABCD EFGH JKLM")

        self.assertEqual(result.kind, MessageKind.DISPLAY_LIST)
        payload = json.loads(result.payload)
        self.assertEqual(payload["displays"], ["屏幕 1", "屏幕 2"])
        self.assertEqual(payload["active"], 0)

    def test_switch_display_updates_active_screen(self):
        result = ControllerQuality.switch_display(self.server, "ABCD EFGH JKLM", 1)

        self.assertEqual(result.kind, MessageKind.DISPLAY_ACK)
        self.assertEqual(result.payload, "active:屏幕 2")

    def test_quality_adapts_to_network_condition(self):
        self.host.set_quality_for("high_bandwidth", "high")
        self.host.set_quality_for("low_bandwidth", "smooth")

        for condition in ("high_bandwidth", "low_bandwidth"):
            result = ControllerQuality.set_quality(self.server, "ABCD EFGH JKLM", condition)
            self.assertEqual(result.kind, MessageKind.QUALITY_ACK)

        self.assertEqual(self.host.active_quality("high_bandwidth"), "high")
        self.assertEqual(self.host.active_quality("low_bandwidth"), "smooth")


if __name__ == "__main__":
    unittest.main()
