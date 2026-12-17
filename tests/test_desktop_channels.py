import json
import unittest

from shared.protocol.messages import (
    Message,
    MessageKind,
    decode,
    encode,
)
from shared.protocol.session import (
    ControllerDesktop,
    ControlledDesktop,
    SignalingServer,
)


class DesktopChannelTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.host = ControlledDesktop(self.server, "ABCD EFGH JKLM")

    def test_input_events_use_unreliable_channel(self):
        self.host.activate()
        self.host.set_input_handler(lambda payload: "ack")
        result = ControllerDesktop.send_input(
            self.server, "ABCD EFGH JKLM", {"type": "mouse_move", "x": 10, "y": 20}
        )

        self.assertEqual(result.kind, MessageKind.DESKTOP_INPUT)
        self.assertEqual(result.payload, "ack")

    def test_host_receives_input_events(self):
        self.host.activate()
        received = []
        self.host.set_input_handler(lambda payload: received.append(json.loads(payload)) or "ack")

        ControllerDesktop.send_input(
            self.server, "ABCD EFGH JKLM", {"type": "key", "key": "enter"}
        )

        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["type"], "key")

    def test_oversized_input_event_is_dropped(self):
        result = ControllerDesktop.send_input(
            self.server, "ABCD EFGH JKLM", {"type": "mouse_move", "x": 10, "y": 20, "junk": "x" * 4096}
        )

        self.assertEqual(result.kind, MessageKind.ERROR)

    def test_screen_frame_requires_active_session(self):
        result = ControllerDesktop.request_frame(self.server, "ABCD EFGH JKLM")

        self.assertEqual(result.kind, MessageKind.ERROR)

    def test_screen_frame_flows_after_session(self):
        self.host.set_frame_handler(lambda request: "frame:" + request.nonce)
        self.host.activate()
        result = ControllerDesktop.request_frame(self.server, "ABCD EFGH JKLM")

        self.assertEqual(result.kind, MessageKind.DESKTOP_FRAME)
        self.assertEqual(result.payload, "frame:frame-request")

    def test_frame_request_is_routed_to_host(self):
        self.host.set_frame_handler(lambda request: "frame:" + request.nonce)
        self.host.activate()

        result = ControllerDesktop.request_frame(self.server, "ABCD EFGH JKLM")

        self.assertEqual(result.payload, "frame:frame-request")


if __name__ == "__main__":
    unittest.main()
