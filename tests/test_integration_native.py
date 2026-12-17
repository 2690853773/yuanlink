import json
import os
import socket
import subprocess
import tempfile
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CODE = "TEST ABCD EFGH"


class NativeIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.processes = []

    def tearDown(self):
        for process in self.processes:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

    def test_rust_signaling_with_qt_controlled_host(self):
        server = subprocess.Popen(
            [str(ROOT / "server/target/debug/yuanlink-server.exe")],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.processes.append(server)

        environment = os.environ.copy()
        environment["QT_QPA_PLATFORM"] = "offscreen"
        controlled = subprocess.Popen(
            [
                str(ROOT / "client/build/yuanlink-client.exe"),
                "--controlled",
                f"--device-code={CODE}",
            ],
            cwd=ROOT,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.processes.append(controlled)

        first = None
        second = None
        deadline = time.time() + 15
        while time.time() < deadline and first is None:
            try:
                with socket.create_connection(("127.0.0.1", 21116), timeout=1) as connection:
                    connection.settimeout(2)
                    connection.sendall(
                        (json.dumps({"kind": "query_device", "device_code": CODE}) + "\n").encode()
                    )
                    raw_first = connection.recv(4096)
                    first = json.loads(raw_first.decode().strip())
                    if first.get("status") != "online":
                        first = None
                        continue
                    connection.sendall(
                        (
                            json.dumps(
                                {
                                    "kind": "offer",
                                    "device_code": CODE,
                                    "sdp": "integration-offer",
                                }
                            )
                            + "\n"
                        ).encode()
                    )
                    raw_second = connection.recv(4096)
                    second = json.loads(raw_second.decode().strip())
            except (OSError, ValueError):
                first = None
                time.sleep(0.2)

        if first is None:
            logs = []
            for process in self.processes:
                process.terminate()
                output = process.communicate(timeout=5)[0] or b""
                logs.append(output.decode(errors="replace"))
            self.fail(f"被控端未在时限内上线。子进程日志：\n{logs}")
        self.assertEqual(first["status"], "online")
        self.assertEqual(second["kind"], "answer")
        self.assertEqual(second["sdp"], "answer:integration-offer")


if __name__ == "__main__":
    unittest.main()
