"""
BIT 4209 Distributed Systems - Part A: Raw TCP Sockets
Distributed Task Service - SERVER

Protocol (see report/protocol design or README.md for full spec):
    - Each message is length-prefixed: 4-byte big-endian length header,
      followed by that many bytes of UTF-8 JSON.
    - Request : {"op": "<operation>", "args": [...]}
    - Response: {"status": "ok", "result": <value>}
             or {"status": "error", "error_code": "...", "message": "..."}

Run:
    python server.py --host 0.0.0.0 --port 55555
"""

import socket
import threading
import json
import struct
import argparse
from datetime import datetime

# ---------------------------------------------------------------------------
# Shared state: history of the last 10 operations performed by ANY client.
# Protected by a lock because multiple client threads write to it at once.
# ---------------------------------------------------------------------------
history = []
history_lock = threading.Lock()
HISTORY_MAX = 10


def add_to_history(client_addr, op, args, result):
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "client": f"{client_addr[0]}:{client_addr[1]}",
        "op": op,
        "args": args,
        "result": result,
    }
    with history_lock:
        history.append(entry)
        if len(history) > HISTORY_MAX:
            history.pop(0)


def get_history_snapshot():
    with history_lock:
        return list(history)


# ---------------------------------------------------------------------------
# Framing helpers (length-prefixed messages)
# ---------------------------------------------------------------------------
def send_framed(sock, payload_dict):
    data = json.dumps(payload_dict).encode("utf-8")
    header = struct.pack(">I", len(data))
    sock.sendall(header + data)


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None  # connection closed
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


# ---------------------------------------------------------------------------
# The actual remote operations
# ---------------------------------------------------------------------------
def op_add(args):
    return args[0] + args[1]


def op_subtract(args):
    return args[0] - args[1]


def op_multiply(args):
    return args[0] * args[1]


def op_divide(args):
    if args[1] == 0:
        raise ZeroDivisionError("division by zero")
    return args[0] / args[1]


def op_reverse(args):
    return args[0][::-1]


def op_word_count(args):
    return len(args[0].split())


def op_to_uppercase(args):
    return args[0].upper()


OPS = {
    "add": op_add,
    "subtract": op_subtract,
    "multiply": op_multiply,
    "divide": op_divide,
    "reverse": op_reverse,
    "word_count": op_word_count,
    "to_uppercase": op_to_uppercase,
}


# ---------------------------------------------------------------------------
# Per-client handler - runs in its own thread so multiple clients
# can be served concurrently (assignment requirement: >= 3 concurrent clients).
# ---------------------------------------------------------------------------
def handle_client(conn, addr):
    print(f"[+] Client connected: {addr[0]}:{addr[1]}")
    try:
        while True:
            try:
                request = recv_framed(conn)
            except (ConnectionResetError, json.JSONDecodeError, struct.error):
                print(f"[!] Malformed request from {addr[0]}:{addr[1]}")
                break

            if request is None:
                break  # client closed connection

            op = request.get("op")
            args = request.get("args", [])

            if op == "quit":
                send_framed(conn, {"status": "ok", "result": "bye"})
                break

            if op == "get_history":
                send_framed(
                    conn, {"status": "ok", "result": get_history_snapshot()})
                continue

            if op not in OPS:
                send_framed(conn, {
                    "status": "error",
                    "error_code": "UNKNOWN_OP",
                    "message": f"Unknown operation '{op}'",
                })
                continue

            try:
                result = OPS[op](args)
                send_framed(conn, {"status": "ok", "result": result})
                add_to_history(addr, op, args, result)
            except ZeroDivisionError:
                send_framed(conn, {
                    "status": "error",
                    "error_code": "DIV_BY_ZERO",
                    "message": "Cannot divide by zero",
                })
            except (IndexError, TypeError, ValueError) as e:
                send_framed(conn, {
                    "status": "error",
                    "error_code": "BAD_ARGS",
                    "message": f"Invalid arguments: {e}",
                })
            except Exception as e:
                send_framed(conn, {
                    "status": "error",
                    "error_code": "SERVER_ERROR",
                    "message": str(e),
                })
    except (ConnectionResetError, BrokenPipeError):
        print(f"[!] Client {addr[0]}:{addr[1]} disconnected abruptly")
    finally:
        conn.close()
        print(f"[-] Client disconnected: {addr[0]}:{addr[1]}")


def main():
    parser = argparse.ArgumentParser(
        description="Distributed Task Service - Socket Server")
    parser.add_argument("--host", default="0.0.0.0",
                        help="Bind address (default 0.0.0.0 = all interfaces)")
    parser.add_argument("--port", type=int, default=55555,
                        help="Port to listen on (default 55555)")
    args = parser.parse_args()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((args.host, args.port))
    # backlog of 5 is plenty for "at least 3 concurrent clients"
    server.listen(5)

    print("=" * 50)
    print("  Distributed Task Service - SOCKET SERVER")
    print(f"  Listening on {args.host}:{args.port}")
    print("=" * 50)

    try:
        while True:
            conn, addr = server.accept()
            t = threading.Thread(target=handle_client,
                                 args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("\n[!] Server shutting down...")
    finally:
        server.close()


if __name__ == "__main__":
    main()
