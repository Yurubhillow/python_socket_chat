"""
BIT 4209 Distributed Systems - Part A: Raw TCP Sockets
Distributed Task Service - CLIENT

Connects to the server by IP + port (no hardcoded localhost) and provides an
interactive menu to invoke every remote operation.

Run:
    python client.py --host <SERVER_IP> --port 55555
"""

import socket
import json
import struct
import argparse

TIMEOUT_SECONDS = 5  # assignment requirement: 500s client-side timeout


def send_framed(sock, payload_dict):
    data = json.dumps(payload_dict).encode("utf-8")
    header = struct.pack(">I", len(data))
    sock.sendall(header + data)


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def recv_framed(sock):
    header = recv_exact(sock, 4)
    if header is None:
        return None
    (length,) = struct.unpack(">I", header)
    data = recv_exact(sock, length)
    if data is None:
        return None
    return json.loads(data.decode("utf-8"))


MENU = """
Choose an operation:
 1) add(a, b)
 2) subtract(a, b)
 3) multiply(a, b)
 4) divide(a, b)
 5) reverse(s)
 6) word_count(s)
 7) to_uppercase(s)
 8) get_history()
 9) quit
"""

MAPPING = {
    "1": "add", "2": "subtract", "3": "multiply", "4": "divide",
    "5": "reverse", "6": "word_count", "7": "to_uppercase",
    "8": "get_history", "9": "quit",
}


def build_request():
    print(MENU)
    choice = input("Enter choice [1-9]: ").strip()
    op = MAPPING.get(choice)

    if op is None:
        print("Invalid choice.\n")
        return None

    if op in ("add", "subtract", "multiply", "divide"):
        try:
            a = float(input("  a: "))
            b = float(input("  b: "))
        except ValueError:
            print("Please enter numeric values.\n")
            return None
        return {"op": op, "args": [a, b]}

    if op in ("reverse", "word_count", "to_uppercase"):
        s = input("  string: ")
        return {"op": op, "args": [s]}

    return {"op": op, "args": []}


def main():
    parser = argparse.ArgumentParser(
        description="Distributed Task Service - Socket Client")
    parser.add_argument("--host", required=True,
                        help="Server IP address (e.g. 192.168.1.10) - required, no hardcoded localhost")
    parser.add_argument("--port", type=int, default=55555,
                        help="Server port (default 55555)")
    args = parser.parse_args()

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(TIMEOUT_SECONDS)

    print("=" * 50)
    print(f"  Connecting to {args.host}:{args.port} ...")
    print("=" * 50)

    try:
        client.connect((args.host, args.port))
    except socket.timeout:
        print(
            "[ERROR] Connection attempt timed out. Is the server running and reachable?")
        return
    except (ConnectionRefusedError, OSError) as e:
        print(f"[ERROR] Could not connect to server: {e}")
        return

    print("Connected! You can now invoke remote operations.\n")

    try:
        while True:
            request = build_request()
            if request is None:
                continue

            try:
                send_framed(client, request)
            except (BrokenPipeError, ConnectionResetError):
                print("[ERROR] Server connection lost while sending request.")
                break

            if request["op"] == "quit":
                print("Closing connection...")
                break

            try:
                response = recv_framed(client)
            except socket.timeout:
                print("[ERROR] Server did not respond within 5 seconds.\n")
                continue
            except (ConnectionResetError, json.JSONDecodeError):
                print("[ERROR] Server sent a malformed or broken response.")
                break

            if response is None:
                print("[ERROR] Server closed the connection unexpectedly.")
                break

            if response["status"] == "ok":
                result = response["result"]
                if isinstance(result, list):
                    print("  History (most recent last):")
                    for entry in result:
                        print(f"    {entry}")
                else:
                    print(f"  Result: {result}")
            else:
                print(
                    f"  Error [{response.get('error_code')}]: {response.get('message')}")
            print()
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        client.close()
        print("Client closed.")


if __name__ == "__main__":
    main()
