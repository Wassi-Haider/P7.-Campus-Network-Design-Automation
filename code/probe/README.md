# P7 TCP lab

Run from the repository root with Python 3.10 or newer. The client, server and tests use only the standard library. On Ubuntu use python3 in place of py.

## Local test
Run the server and client in separate terminals.

    py code/probe/server.py --host 127.0.0.1 --port 5000 --workers 5 --limit 20
    py code/probe/client.py --count 5 --file local_check.csv

Choose a fresh filename for each run. Press Ctrl+C in the server terminal to stop accepting connections. Existing workers finish or time out.

## Routed lab
Use the isolated lab with forwarding enabled on the router (10.1.5.1/26 and 10.1.5.65/27). Copy the current probe scripts to each VM before testing changes. From the folder with the scripts run the server on 10.1.5.70 and clients on 10.1.5.10 and 10.1.5.11.

    python3 server.py --host 10.1.5.70 --port 5000
    python3 client.py --host 10.1.5.70 --count 100 --condition baseline --run 1 --file baseline_client1_run1.csv

Use client2 in the second filename. Each client pauses 200 ms between replies and new requests. The rate cap is shared per source IP over one second. The server reserves a worker before accepting a socket. Extra connections wait in the OS backlog.

## Messages and measurements
Each ASCII line ends with LF. PING 000001 expects PONG 000001. ERR 01 means invalid syntax, ERR 02 means over 64 bytes including LF and ERR 03 means the rate limit was exceeded. Connections close after a protocol error. Use synthetic data because messages are plaintext.

RTT_ms covers send to full reply. Connection_ms covers TCP setup. Elapsed_ms measures time since starting the connection, including pauses. For a completed run divide successful replies by the final Elapsed_ms in seconds. Earlier CSV files lack this column, so the original graphs estimate rate from connection time, RTTs and pauses. Failed attempts leave RTT blank.

## Check and reproduce
    py -m unittest discover -s tests -p "test_pro*.py" -v
    py -m pip install -r code/probe/requirements.txt
    py experiments/plot_results.py

Pillow is only required for plotting. The plotting script regenerates the original summary and graphs from the 24 archived files.
