import socket
import argparse
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from protocol import read_message, parse_message, encode_pong, encode_error


requests = {}
lock = threading.Lock()
LIMIT = 20


# Check rate limit
def allowed(ip):
    with lock:
        now = time.monotonic()

        if ip not in requests:
            requests[ip] = []

        recent = []

        for request_time in requests[ip]:
            if now - request_time < 1:
                recent.append(request_time)

        requests[ip] = recent

        if len(requests[ip]) >= LIMIT:
            return False

        requests[ip].append(now)
        return True


# Handle one client
def handle_client(client, address, timeout):
    print("Client connected:", address)

    client.settimeout(timeout)
    stream = client.makefile("rb")

    try:
        while True:
            data = read_message(stream)
            message, number = parse_message(data)

            if message == "PING":

                if not allowed(address[0]):
                    client.sendall(encode_error(3))
                    print("Rate limit exceeded:", address[0])
                    break

                print("Received PING:", number)

                reply = encode_pong(number)
                client.sendall(reply)

                print("Sent PONG:", number)

            else:
                client.sendall(encode_error(1))
                break

    except ValueError as error:
        try:
            if str(error) == "ERR 02":
                client.sendall(encode_error(2))
            else:
                client.sendall(encode_error(1))
        except OSError:
            pass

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
    server.settimeout(1)

    print("Server started on", ip, port)
    print("Waiting for clients...")

    pool = ThreadPoolExecutor(max_workers=workers)

    try:
        while True:
            try:
                client, address = server.accept()
            except socket.timeout:
                continue

            pool.submit(handle_client, client, address, timeout)

    except KeyboardInterrupt:
        print("\nServer stopped")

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