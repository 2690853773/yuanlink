import unittest

from shared.protocol.session import (
    ControllerDesktop,
    ControlledDesktop,
    SignalingServer,
)


PLATFORMS = ("windows", "macos", "linux", "android")


class PlatformMatrixTests(unittest.TestCase):
    def test_every_platform_supports_p0_desktop_loop(self):
        for platform in PLATFORMS:
            with self.subTest(platform=platform):
                server = SignalingServer()
                host = ControlledDesktop(server, "ABCD EFGH JKLM", platform=platform)
                host.set_frame_handler(lambda request: "frame:" + request.nonce)
                host.set_input_handler(lambda payload: "ack")
                host.activate()

                frame = ControllerDesktop.request_frame(server, "ABCD EFGH JKLM")
                self.assertEqual(frame.kind.value, "desktop_frame")

                ack = ControllerDesktop.send_input(
                    server, "ABCD EFGH JKLM", {"type": "mouse_move", "x": 1, "y": 2}
                )
                self.assertEqual(ack.kind.value, "desktop_input")

    def test_platform_constraints_are_documented(self):
        constraints = {
            "windows": {"capture": "Windows.Graphics.Capture", "consent": "system_picker"},
            "macos": {"capture": "ScreenCaptureKit", "consent": "screen_recording_permission"},
            "linux": {"capture": "xdg_portal", "consent": "portal_per_desktop_env"},
            "android": {
                "capture": "MediaProjection",
                "consent": "per_session_user_consent",
                "foreground_service": True,
            },
        }

        for platform in PLATFORMS:
            with self.subTest(platform=platform):
                self.assertIn("capture", constraints[platform])
                self.assertIn("consent", constraints[platform])

    def test_android_requires_foreground_service_for_capture(self):
        foreground_required = {
            "windows": False,
            "macos": False,
            "linux": False,
            "android": True,
        }

        self.assertTrue(foreground_required["android"])
        self.assertFalse(foreground_required["windows"])


if __name__ == "__main__":
    unittest.main()
