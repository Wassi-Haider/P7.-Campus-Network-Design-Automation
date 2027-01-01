import unittest
import sys
import os
from io import BytesIO

# Access protocol.py
folder = os.path.dirname(__file__)
path = os.path.join(folder, "..", "code", "probe")
sys.path.insert(0, path)

from protocol import (
    encode_ping, encode_pong, encode_error,
    read_message, parse_message
)


class TestProtocol(unittest.TestCase):

    # Test 1: PING message
    def test_ping(self):
        result = encode_ping(1)
        self.assertEqual(result, b"PING 000001\n")

        result = parse_message(b"PING 000001\n")
        self.assertEqual(result, ("PING", 1))

    # Test 2: PONG message
    def test_pong(self):
        result = encode_pong(1)
        self.assertEqual(result, b"PONG 000001\n")

        result = parse_message(b"PONG 000001\n")
        self.assertEqual(result, ("PONG", 1))

    # Test 3: Wrong command
    def test_invalid_message(self):
        with self.assertRaises(ValueError):
            parse_message(b"HELLO 000001\n")

    # Test 4: Message too long
    def test_oversized(self):
        message = b"A" * 65

        with self.assertRaisesRegex(ValueError, "ERR 02"):
            parse_message(message)

    # Test 5: Two messages together
    def test_joined_messages(self):
        data = BytesIO(b"PING 000001\nPING 000002\n")

        first = read_message(data)
        second = read_message(data)

        self.assertEqual(first, b"PING 000001\n")
        self.assertEqual(second, b"PING 000002\n")

    # Test 6: Invalid bytes
    def test_invalid_bytes(self):
        with self.assertRaises(ValueError):
            parse_message(b"\xff\xfe\n")

    # Test 7: Disconnected client
    def test_disconnect(self):
        data = BytesIO(b"")

        with self.assertRaises(ConnectionError):
            read_message(data)

    # Test 8: Wrong ID length
    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            parse_message(b"PING 123\n")

    # Test 9: Error message
    def test_error(self):
        result = encode_error(1)
        self.assertEqual(result, b"ERR 01\n")

        result = parse_message(b"ERR 03\n")
        self.assertEqual(result, ("ERR", 3))

    # Test 10: Incomplete message
    def test_incomplete_message(self):
        data = BytesIO(b"PING 000")

        with self.assertRaises(ConnectionError):
            read_message(data)


if __name__ == "__main__":
    unittest.main(verbosity=2)