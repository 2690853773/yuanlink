import json
import unittest

from shared.protocol.messages import (
    DeviceStatus,
    Message,
    MessageKind,
    decode,
)
from shared.protocol.session import (
    ControllerPeripheral,
    ControllerTerminal,
    HostTerminal,
    SignalingServer,
)


class TerminalPeripheralTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.host = HostTerminal(self.server, "ABCD EFGH JKLM")
        self.host.set_peripheral_handler(lambda event: {"mapped": event["axis"]})

    def test_terminal_channel_is_reliable_and_ordered(self):
        self.host.activate_session()
        for command in ("ls", "pwd", "echo done"):
            result = ControllerTerminal.send(self.server, "ABCD EFGH JKLM", command)

            self.assertEqual(result.kind, MessageKind.TERMINAL_DATA)
            self.assertEqual(result.payload, f"out:{command}")

    def test_peripheral_events_use_low_latency_channel(self):
        self.host.activate_session()
        result = ControllerPeripheral.send(
            self.server, "ABCD EFGH JKLM", {"type": "gamepad", "axis": 0.5}
        )

        self.assertEqual(result.kind, MessageKind.PERIPHERAL_ACK)
        self.assertEqual(json.loads(result.payload), {"mapped": 0.5})

    def test_unauthorized_channel_is_rejected(self):
        result = ControllerTerminal.send(self.server, "ABCD EFGH JKLM", "ls")

        self.assertEqual(result.kind, MessageKind.ERROR)


if __name__ == "__main__":
    unittest.main()
