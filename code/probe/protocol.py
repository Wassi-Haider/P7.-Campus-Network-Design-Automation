import re

MAX_LINE = 64


# Create a PING request
def encode_ping(request_id):
    if not 0 <= request_id <= 999999:
        raise ValueError("Invalid request ID")

    return f"PING {request_id:06d}\n".encode("ascii")


# Create a PONG response
def encode_pong(request_id):
    if not 0 <= request_id <= 999999:
        raise ValueError("Invalid request ID")

    return f"PONG {request_id:06d}\n".encode("ascii")


# Create an error response
def encode_error(code):
    if code not in (1, 2, 3):
        raise ValueError("Invalid error code")

    return f"ERR {code:02d}\n".encode("ascii")


# Read one complete message from a buffered stream
def read_message(stream):
    data = stream.readline(MAX_LINE + 1)

    if not data:
        raise ConnectionError("Connection closed")

    if len(data) > MAX_LINE:
        raise ValueError("ERR 02")

    if not data.endswith(b"\n"):
        raise ConnectionError("Incomplete message")

    return data


# Validate and separate incoming messages
def parse_message(data):
    if len(data) > MAX_LINE:
        raise ValueError("ERR 02")

    match = re.fullmatch(
        rb"(PING|PONG) ([0-9]{6})\n", data
    )

    if match:
        message_type = match.group(1).decode("ascii")
        request_id = int(match.group(2))

        return message_type, request_id

    error = re.fullmatch(rb"ERR (01|02|03)\n", data)

    if error:
        return "ERR", int(error.group(1))

    raise ValueError("ERR 01")