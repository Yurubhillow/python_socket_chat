"""
BIT 4209 Distributed Systems - Part B: RPC Implementation (XML-RPC)
Distributed Task Service - SERVER

Service interface exposed (XML-RPC has no .proto file the way gRPC does, so
the interface is documented here and in README.md instead):

    add(a: float, b: float)        -> float
    subtract(a: float, b: float)   -> float
    multiply(a: float, b: float)   -> float
    divide(a: float, b: float)     -> float   (raises xmlrpc.client.Fault on /0)
    reverse(s: str)                -> str
    word_count(s: str)             -> int
    to_uppercase(s: str)           -> str
    get_history()                  -> list[dict]

Run:
    python server.py --host 0.0.0.0 --port 9000
"""

import argparse
import threading
from datetime import datetime
from xmlrpc.server import SimpleXMLRPCServer, SimpleXMLRPCRequestHandler
from socketserver import ThreadingMixIn
import xmlrpc.client

# ---------------------------------------------------------------------------
# Shared state: history of the last 10 operations performed by ANY client.
# ---------------------------------------------------------------------------
history = []
history_lock = threading.Lock()
HISTORY_MAX = 10


def log_op(op, args, result):
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "op": op,
        "args": list(args),
        "result": result,
    }
    with history_lock:
        history.append(entry)
        if len(history) > HISTORY_MAX:
            history.pop(0)


class ThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    """ThreadingMixIn gives us one thread per request -> concurrent clients,
    same requirement as Part A."""
    daemon_threads = True


class RequestHandler(SimpleXMLRPCRequestHandler):
    rpc_paths = ("/RPC2",)


class TaskService:
    """This class IS the 'service interface' - every public method becomes
    a remotely callable procedure once registered with the server."""

    def add(self, a, b):
        result = a + b
        log_op("add", (a, b), result)
        return result

    def subtract(self, a, b):
        result = a - b
        log_op("subtract", (a, b), result)
        return result

    def multiply(self, a, b):
        result = a * b
        log_op("multiply", (a, b), result)
        return result

    def divide(self, a, b):
        if b == 0:
            # XML-RPC's built-in error propagation mechanism: raising a Fault
            # here automatically becomes an xmlrpc.client.Fault on the client.
            raise xmlrpc.client.Fault(1, "DIV_BY_ZERO: Cannot divide by zero")
        result = a / b
        log_op("divide", (a, b), result)
        return result

    def reverse(self, s):
        result = s[::-1]
        log_op("reverse", (s,), result)
        return result

    def word_count(self, s):
        result = len(s.split())
        log_op("word_count", (s,), result)
        return result

    def to_uppercase(self, s):
        result = s.upper()
        log_op("to_uppercase", (s,), result)
        return result

    def get_history(self):
        with history_lock:
            return list(history)


def main():
    parser = argparse.ArgumentParser(description="Distributed Task Service - RPC Server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind address (default 0.0.0.0)")
    parser.add_argument("--port", type=int, default=9000, help="Port to listen on (default 9000)")
    args = parser.parse_args()

    server = ThreadedXMLRPCServer(
        (args.host, args.port), requestHandler=RequestHandler, allow_none=True
    )
    server.register_introspection_functions()
    server.register_instance(TaskService())

    print("=" * 50)
    print("  Distributed Task Service - RPC SERVER (XML-RPC)")
    print(f"  Listening on {args.host}:{args.port}")
    print("=" * 50)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[!] Server shutting down...")


if __name__ == "__main__":
    main()
