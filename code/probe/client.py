import socket
import time
import argparse
import csv
import os

from protocol import encode_ping, read_message, parse_message


def start_client(ip, port, count, timeout, condition, run, filename):

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(timeout)

    # Create experiments folder
    os.makedirs("experiments", exist_ok=True)

    path = os.path.join("experiments", filename)

    # Create CSV file
    with open(path, "x", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([
            "Condition", "Run", "ID", "Success",
            "RTT_ms", "Connection_ms", "Error", "Elapsed_ms"
        ])

        connection_time = ""
        number = 0
        stream = None

        try:
            # Measure connection time
            run_start = time.perf_counter()

            client.connect((ip, port))

            end = time.perf_counter()

            connection_time = round((end - run_start) * 1000, 3)

            print("Connected to server")
            print("Connection time:", connection_time, "ms")

            stream = client.makefile("rb")

            for number in range(1, count + 1):

                message = encode_ping(number)

                # Measure RTT
                start = time.perf_counter()

                client.sendall(message)

                data = read_message(stream)

                end = time.perf_counter()

                command, reply_id = parse_message(data)

                if command == "PONG" and reply_id == number:

                    rtt = round((end - start) * 1000, 3)

                    print("PING", number, "RTT:", rtt, "ms")

                    # Save successful result
                    writer.writerow([
                        condition, run, number, "Yes",
                        rtt, connection_time, "", round((end - run_start) * 1000, 3)
                    ])

                else:
                    if command == "ERR":
                        error = "ERR " + str(reply_id).zfill(2)
                    else:
                        error = "Wrong response"

                    print(error)

                    writer.writerow([
                        condition, run, number, "No",
                        "", connection_time, error,
                    round((time.perf_counter() - run_start) * 1000, 3)
                    ])

                    break

                if number < count:
                    time.sleep(0.2)

        except socket.timeout:

            print("Timeout")

            writer.writerow([
                condition, run, number, "No",
                "", connection_time, "Timeout",
                    round((time.perf_counter() - run_start) * 1000, 3)
            ])

        except (OSError, ValueError) as error:

            print("Error:", error)

            writer.writerow([
                condition, run, number, "No",
                "", connection_time, str(error),
                    round((time.perf_counter() - run_start) * 1000, 3)
            ])

        finally:
            if stream is not None:
                stream.close()

            client.close()

            print("Client closed")
            print("Results saved in", path)


# Main program
if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--condition", default="baseline")
    parser.add_argument("--run", type=int, default=1)
    parser.add_argument("--file", default="test.csv")

    args = parser.parse_args()

    start_client(
        args.host, args.port, args.count,
        args.timeout, args.condition,
        args.run, args.file
    )
    