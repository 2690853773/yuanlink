import json
import os
import socket
import subprocess
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CODE = "TEST ABCD EFGH"
QTBIN = ROOT / ".tools" / "Qt" / "6.8.3" / "mingw_64" / "bin"
MINGWBIN = ROOT / ".tools" / "Qt" / "Tools" / "mingw1310_64" / "bin"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


class NativeIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.processes = []
        store_path = ROOT / "yuancheng-server.db"
        if store_path.exists():
            store_path.unlink()

    def tearDown(self):
        for process in self.processes:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

    def test_rust_signaling_with_qt_controlled_host(self):
        port = free_port()
        environment = os.environ.copy()
        environment["SIGNALING_PORT"] = str(port)
        environment["QT_QPA_PLATFORM"] = "offscreen"
        environment["PATH"] = f"{QTBIN}{os.pathsep}{MINGWBIN}{os.pathsep}{environment['PATH']}"
        server = subprocess.Popen(
            [str(ROOT / "server/target/debug/yuanlink-server.exe")],
            cwd=ROOT,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.processes.append(server)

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
        for attempt in range(2):
            deadline = time.time() + 30
            while time.time() < deadline and first is None:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=1) as connection:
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
            if first is not None:
                break
            for process in self.processes:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
            self.processes.clear()
            if attempt == 0:
                server = subprocess.Popen(
                    [str(ROOT / "server/target/debug/yuanlink-server.exe")],
                    cwd=ROOT,
                    env=environment,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                )
                self.processes.append(server)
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
                time.sleep(2)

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

        def exchange_account(kind):
            with socket.create_connection(("127.0.0.1", port), timeout=3) as connection:
                connection.settimeout(3)
                connection.sendall(
                    (
                        json.dumps(
                            {
                                "kind": kind,
                                "device_code": CODE,
                                "sdp": json.dumps(
                                    {"identifier": "user@example.com", "token": "token-1"}
                                ),
                            }
                        )
                        + "\n"
                    ).encode()
                )
                buffer = b""
                deadline = time.time() + 5
                while not buffer.endswith(b"\n") and time.time() < deadline:
                    chunk = connection.recv(4096)
                    if not chunk:
                        break
                    buffer += chunk
                return json.loads(buffer.decode().strip())

        for attempt in range(3):
            try:
                exchange_account("account_register")
                result = exchange_account("account_verify")
                break
            except (OSError, ValueError):
                if attempt == 2:
                    raise
                time.sleep(0.5)

        self.assertEqual(result["kind"], "account_result")
        self.assertEqual(result["sdp"], "ok")


if __name__ == "__main__":
    unittest.main()
