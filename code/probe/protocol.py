MAX_LINE = 64


# Create PING message
def encode_ping(number):

    if number < 0 or number > 999999:
        raise ValueError("Invalid ID")

    message = "PING " + str(number).zfill(6) + "\n"

    return message.encode("ascii")


# Create PONG message
def encode_pong(number):

    if number < 0 or number > 999999:
        raise ValueError("Invalid ID")

    message = "PONG " + str(number).zfill(6) + "\n"

    return message.encode("ascii")


# Create error message
def encode_error(code):

    if code not in (1, 2, 3):
        raise ValueError("Invalid error code")

    message = "ERR 0" + str(code) + "\n"

    return message.encode("ascii")


# Read message
def read_message(stream):

    data = stream.readline(MAX_LINE + 1)

    if not data:
        raise ConnectionError("Client disconnected")

    if len(data) > MAX_LINE:
        raise ValueError("ERR 02")

    if not data.endswith(b"\n"):
        raise ConnectionError("Incomplete message")

    return data


# Check and separate message
def parse_message(data):

    if len(data) > MAX_LINE:
        raise ValueError("ERR 02")

    if not data.endswith(b"\n"):
        raise ValueError("ERR 01")

    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        raise ValueError("ERR 01")

    # Remove newline
    text = text[:-1]

    # Separate command and number
    parts = text.split(" ")

    if len(parts) != 2:
        raise ValueError("ERR 01")

    command = parts[0]
    number = parts[1]

    if command == "PING" or command == "PONG":

        if len(number) == 6 and number.isdigit():
            return command, int(number)

    elif command == "ERR":

        if number in ("01", "02", "03"):
            return command, int(number)

    raise ValueError("ERR 01")