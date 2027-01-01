import unittest
import sys
import os
from io import BytesIO

sys.path.insert(0, os.path.join(
    os.path.dirname(__file__), "..", "code", "probe"
))

from protocol import (
    encode_ping, encode_pong, encode_error,
    read_message, parse_message
)


class TestProtocol(unittest.TestCase):

    # Test 1: Valid PING
    def test_ping(self):
        self.assertEqual(encode_ping(1), b"PING 000001\n")
        self.assertEqual(
            parse_message(b"PING 000001\n"), ("PING", 1)
        )

    # Test 2: Valid PONG
    def test_pong(self):
        self.assertEqual(encode_pong(1), b"PONG 000001\n")
        self.assertEqual(
            parse_message(b"PONG 000001\n"), ("PONG", 1)
        )

    # Test 3: Invalid message
    def test_invalid_message(self):
        with self.assertRaises(ValueError):
            parse_message(b"HELLO 000001\n")

    # Test 4: Oversized message
    def test_oversized(self):
        with self.assertRaisesRegex(ValueError, "ERR 02"):
            parse_message(b"A" * 65)

    # Test 5: Multiple messages
    def test_joined_messages(self):
        stream = BytesIO(b"PING 000001\nPING 000002\n")

        self.assertEqual(read_message(stream), b"PING 000001\n")
        self.assertEqual(read_message(stream), b"PING 000002\n")

    # Test 6: Invalid bytes
    def test_invalid_bytes(self):
        with self.assertRaises(ValueError):
            parse_message(b"\xff\xfe\n")

    # Test 7: Unexpected disconnection
    def test_disconnect(self):
        stream = BytesIO(b"")

        with self.assertRaises(ConnectionError):
            read_message(stream)

    # Test 8: Invalid ID format
    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            parse_message(b"PING 123\n")

    # Test 9: Error response
    def test_error(self):
        self.assertEqual(encode_error(1), b"ERR 01\n")
        self.assertEqual(
            parse_message(b"ERR 03\n"), ("ERR", 3)
        )

    # Test 10: Incomplete message
    def test_incomplete_message(self):
        stream = BytesIO(b"PING 000")

        with self.assertRaises(ConnectionError):
            read_message(stream)


if __name__ == "__main__":
    unittest.main(verbosity=2)