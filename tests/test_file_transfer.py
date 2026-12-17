import base64
import json
import unittest

from shared.protocol.messages import (
    Message,
    MessageKind,
    decode,
    encode,
)
from shared.protocol.session import (
    FileReceiver,
    FileSender,
    SignalingServer,
)


class FileTransferTests(unittest.TestCase):
    def setUp(self):
        self.server = SignalingServer()
        self.receiver = FileReceiver(self.server, "ABCD EFGH JKLM", "received.txt")

    def test_chunked_transfer_assembles_identical_file(self):
        content = b"hello yuanlink " * 64
        result = FileSender.transfer(
            self.server, "ABCD EFGH JKLM", "demo.txt", content, chunk_size=16
        )

        self.assertEqual(result.kind, MessageKind.FILE_ACK)
        self.assertEqual(result.payload, "complete")
        self.assertEqual(self.receiver.assemble(), content)

    def test_corrupted_chunk_is_rejected(self):
        content = b"abcdefghij"
        chunks = [content[i:i + 4] for i in range(0, len(content), 4)]
        for index, chunk in enumerate(chunks[:-1]):
            self.assertTrue(
                FileSender.send_chunk(self.server, "ABCD EFGH JKLM", index, chunk).payload
                == "ack"
            )

        spec = json.loads(FileSender._chunk_spec(len(chunks) - 1, chunks[-1]))
        data = base64.b64decode(spec["data"])
        data = bytearray(data)
        data[0] ^= 0xFF
        spec["data"] = base64.b64encode(bytes(data)).decode()
        raw = self.server.forward(
            "ABCD EFGH JKLM",
            Message(MessageKind.FILE_CHUNK, payload=json.dumps(spec)),
        )

        self.assertEqual(decode(raw).kind, MessageKind.ERROR)

    def test_resume_continues_from_received_offset(self):
        content = b"x" * 100
        self.assertEqual(FileSender.begin(self.server, "ABCD EFGH JKLM", len(content)).payload, "begin")
        self.assertTrue(
            FileSender.send_chunk(self.server, "ABCD EFGH JKLM", 0, content[0:25]).payload
            == "ack"
        )

        for offset in range(25, 100, 10):
            chunk = content[offset:offset + 10]
            result = FileSender.send_chunk(self.server, "ABCD EFGH JKLM", offset, chunk)
            self.assertEqual(result.payload, "ack")

        result = FileSender.finish(self.server, "ABCD EFGH JKLM")
        self.assertEqual(result.payload, "complete")
        self.assertEqual(self.receiver.assemble(), content)

    def test_directory_manifest_covers_all_files(self):
        manifest = {"demo.txt": 5, "notes.md": 3}
        result = FileSender.send_manifest(self.server, "ABCD EFGH JKLM", manifest)

        self.assertEqual(result.kind, MessageKind.DIR_ACK)
        self.assertEqual(self.receiver.manifest(), manifest)


if __name__ == "__main__":
    unittest.main()
