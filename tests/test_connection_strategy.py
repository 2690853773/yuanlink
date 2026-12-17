import unittest

from shared.protocol.messages import MessageKind
from shared.protocol.session import (
    ControllerConnection,
    HostNetwork,
    SignalingServer,
)


class ConnectionStrategyTests(unittest.TestCase):
    def test_direct_session_when_host_reachable(self):
        server = SignalingServer()
        host = HostNetwork(server, "ABCD EFGH JKLM", reachable=True)

        session = ControllerConnection.connect(server, "ABCD EFGH JKLM")

        self.assertEqual(session.mode, "direct")
        self.assertTrue(session.alive)

    def test_relay_fallback_when_direct_fails(self):
        server = SignalingServer()
        host = HostNetwork(server, "ABCD EFGH JKLM", reachable=False)

        session = ControllerConnection.connect(server, "ABCD EFGH JKLM")

        self.assertEqual(session.mode, "relay")
        self.assertTrue(session.alive)

    def test_ice_restart_restores_session_after_network_change(self):
        server = SignalingServer()
        host = HostNetwork(server, "ABCD EFGH JKLM", reachable=False)
        session = ControllerConnection.connect(server, "ABCD EFGH JKLM")
        self.assertEqual(session.mode, "relay")

        host.set_reachable(True)
        restarted = ControllerConnection.restart(server, "ABCD EFGH JKLM", session)

        self.assertEqual(restarted.mode, "direct")
        self.assertTrue(restarted.alive)

    def test_relay_session_still_established_after_restart(self):
        server = SignalingServer()
        host = HostNetwork(server, "ABCD EFGH JKLM", reachable=False)
        session = ControllerConnection.connect(server, "ABCD EFGH JKLM")

        host.set_reachable(False)
        restarted = ControllerConnection.restart(server, "ABCD EFGH JKLM", session)

        self.assertEqual(restarted.mode, "relay")
        self.assertNotEqual(restarted.generation, session.generation)


if __name__ == "__main__":
    unittest.main()
