import socket
import time
import argparse
from protocol import encode_ping, read_message, parse_message


# Connect to server
def start_client(ip, port, count, timeout):

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(timeout)

    try:
        client.connect((ip, port))
        print("Connected to server")

        stream = client.makefile("rb")

        # Send requests one by one
        for number in range(1, count + 1):

            message = encode_ping(number)

            # Start timer
            start = time.perf_counter()

            client.sendall(message)

            # Receive reply
            data = read_message(stream)

            end = time.perf_counter()

            command, reply_id = parse_message(data)

            # Check server response
            if command == "PONG" and reply_id == number:

                rtt = (end - start) * 1000

                print("PING", number,
                      "Received PONG",
                      "RTT:", round(rtt, 3), "ms")

            else:
                print("Invalid response:", command, reply_id)
                break

            time.sleep(1)

        stream.close()

    except socket.timeout:
        print("Connection timed out")

    except ConnectionError:
        print("Connection failed or closed")

    except ValueError:
        print("Invalid message received")

    except OSError as error:
        print("Network error:", error)

    finally:
        client.close()
        print("Client closed")


# Main program
if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=10)

    args = parser.parse_args()

    start_client(args.host, args.port, args.count, args.timeout)