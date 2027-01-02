"""Local tests. No VM or external network needed."""
import csv
import io
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code" / "probe"))
import client
import server
from protocol import read_message


class ProbeTests(unittest.TestCase):
    def setUp(self):
        server.requests.clear()

    def test_split_message(self):
        # A tiny buffer forces several reads to assemble one complete line.
        with io.BufferedReader(io.BytesIO(b"PING 000001\n"), 3) as stream:
            self.assertEqual(read_message(stream), b"PING 000001\n")

    def test_shared_limit_and_recovery(self):
        with patch("server.time.monotonic", side_effect=[0, 0.1, 0.2, 1.1]):
            self.assertTrue(server.allowed("client1", 1))
            self.assertFalse(server.allowed("client1", 1))
            self.assertTrue(server.allowed("client2", 1))
            self.assertTrue(server.allowed("client1", 1))

    def exchange(self, request):
        local, peer = socket.socketpair()
        with peer, ThreadPoolExecutor(1) as pool:
            peer.settimeout(2)
            job = pool.submit(server.handle_client, local, ("local", 1), 1, 1)
            peer.sendall(request)
            with peer.makefile("rb") as stream:
                lines = stream.readlines()
            job.result()
            return lines

    def test_bad_command(self):
        self.assertEqual(self.exchange(b"BAD\n"), [b"ERR 01\n"])

    def test_oversized(self):
        self.assertEqual(self.exchange(b"x"*64 + b"\n"), [b"ERR 02\n"])

    def test_rate_limit_closes_connection(self):
        lines = self.exchange(b"PING 000001\nPING 000002\n")
        self.assertEqual(lines, [b"PONG 000001\n", b"ERR 03\n"])

    def client_row(self, reply):
        with tempfile.TemporaryDirectory() as folder, patch("client.socket.socket") as factory:
            path = Path(folder) / "test.csv"
            stream = factory.return_value.makefile.return_value
            stream.readline.side_effect = [reply]
            client.start_client("127.0.0.1", 5000, 1, 1, "test", 1, str(path))
            with path.open(newline="") as file:
                row = next(csv.DictReader(file))
            self.assertGreaterEqual(float(row["Elapsed_ms"]), 0)
            return row

    def test_wrong_id(self):
        row = self.client_row(b"PONG 000002\n")
        self.assertEqual(row["Success"], "No")
        self.assertEqual(row["Error"], "Wrong response")
        self.assertEqual(row["RTT_ms"], "")

    def test_timeout(self):
        row = self.client_row(socket.timeout())
        self.assertEqual(row["Error"], "Timeout")
        self.assertEqual(row["Success"], "No")

    def test_matched_reply(self):
        row = self.client_row(b"PONG 000001\n")
        self.assertEqual(row["Success"], "Yes")
        self.assertGreaterEqual(float(row["Elapsed_ms"]), float(row["RTT_ms"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
