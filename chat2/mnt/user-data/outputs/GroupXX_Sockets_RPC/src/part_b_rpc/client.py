"""
BIT 4209 Distributed Systems - Part B: RPC Implementation (XML-RPC)
Distributed Task Service - CLIENT

Uses xmlrpc.client.ServerProxy as the stub - all remote calls look like plain
Python method calls (e.g. proxy.add(2, 3)). There is no manual socket code
here, as required by the assignment.

Run:
    python client.py --host <SERVER_IP> --port 9000
"""

import argparse
import socket
import xmlrpc.client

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


def main():
    parser = argparse.ArgumentParser(description="Distributed Task Service - RPC Client")
    parser.add_argument("--host", required=True,
                         help="Server IP address (e.g. 192.168.1.10) - required, no hardcoded localhost")
    parser.add_argument("--port", type=int, default=9000, help="Server port (default 9000)")
    args = parser.parse_args()

    socket.setdefaulttimeout(5)  # same 5s timeout requirement as Part A

    url = f"http://{args.host}:{args.port}/RPC2"
    print("=" * 50)
    print(f"  Connecting to {url} ...")
    print("=" * 50)

    proxy = xmlrpc.client.ServerProxy(url, allow_none=True)

    try:
        proxy.system.listMethods()  # cheap call just to confirm reachability
    except socket.timeout:
        print("[ERROR] Connection attempt timed out. Is the server running and reachable?")
        return
    except (ConnectionRefusedError, OSError) as e:
        print(f"[ERROR] Could not connect to RPC server: {e}")
        return

    print("Connected! You can now invoke remote procedures.\n")

    while True:
        print(MENU)
        choice = input("Enter choice [1-9]: ").strip()

        try:
            if choice == "1":
                a, b = float(input("  a: ")), float(input("  b: "))
                print("  Result:", proxy.add(a, b))
            elif choice == "2":
                a, b = float(input("  a: ")), float(input("  b: "))
                print("  Result:", proxy.subtract(a, b))
            elif choice == "3":
                a, b = float(input("  a: ")), float(input("  b: "))
                print("  Result:", proxy.multiply(a, b))
            elif choice == "4":
                a, b = float(input("  a: ")), float(input("  b: "))
                print("  Result:", proxy.divide(a, b))
            elif choice == "5":
                s = input("  string: ")
                print("  Result:", proxy.reverse(s))
            elif choice == "6":
                s = input("  string: ")
                print("  Result:", proxy.word_count(s))
            elif choice == "7":
                s = input("  string: ")
                print("  Result:", proxy.to_uppercase(s))
            elif choice == "8":
                print("  History (most recent last):")
                for entry in proxy.get_history():
                    print("   ", entry)
            elif choice == "9":
                print("Closing connection...")
                break
            else:
                print("Invalid choice.")
        except xmlrpc.client.Fault as e:
            # This is the RPC framework's built-in error propagation in action
            print(f"  [RPC ERROR] {e.faultString}")
        except (socket.timeout, ConnectionRefusedError, OSError) as e:
            print(f"  [CONNECTION ERROR] {e}")
        except ValueError:
            print("  Please enter numeric values where required.")
        print()


if __name__ == "__main__":
    main()
