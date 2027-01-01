import socket
import argparse
from concurrent.futures import ThreadPoolExecutor
from protocol import read_message, parse_message, encode_pong, encode_error


# Communicate with one client
def handle_client(client, address, timeout):

    print("Client connected:", address)

    client.settimeout(timeout)
    stream = client.makefile("rb")

    try:
        while True:

            # Receive message from client
            data = read_message(stream)

            # Separate message and ID
            message, number = parse_message(data)

            # Check if message is PING
            if message == "PING":

                print("Received PING:", number)

                # Create and send reply
                reply = encode_pong(number)
                client.sendall(reply)

                print("Sent PONG:", number)

            else:
                client.sendall(encode_error(1))
                break

    except ValueError as error:

        if str(error) == "ERR 02":
            client.sendall(encode_error(2))
        else:
            client.sendall(encode_error(1))

        print("Invalid message")

    except socket.timeout:
        print("Client timed out")

    except OSError:
        print("Client disconnected")

    finally:
        stream.close()
        client.close()


# Start server
def start_server(ip, port, timeout, workers):

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    server.bind((ip, port))
    server.listen(workers)

    print("Server started on", ip, port)
    print("Waiting for clients...")

    pool = ThreadPoolExecutor(max_workers=workers)

    try:
        while True:

            # Accept a new client
            client, address = server.accept()

            # Handle multiple clients
            pool.submit(handle_client, client, address, timeout)

    except KeyboardInterrupt:
        print("Server stopped")

    finally:
        server.close()
        pool.shutdown()


# Main program
if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--workers", type=int, default=5)

    args = parser.parse_args()

    start_server(args.host, args.port, args.timeout, args.workers)