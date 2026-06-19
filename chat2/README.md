# GroupXX — Distributed Task Service (Sockets + RPC)
BIT 4209 Distributed Systems — Group Assignment

This project implements the same **Distributed Task Service** twice:

- `src/part_a_sockets/` — raw TCP sockets, custom length-prefixed protocol
- `src/part_b_rpc/` — RPC via Python's built-in XML-RPC

Both expose: `add`, `subtract`, `multiply`, `divide`, `reverse`, `word_count`,
`to_uppercase`, `get_history` (last 10 operations performed by any client).

No external packages are needed for either part — everything uses the Python
standard library, so there's nothing to `pip install`.

---

## Part A — Application Protocol (required documentation)

Transport: TCP. Every message (request AND response) is **length-prefixed**
to avoid partial-read problems on TCP streams:

```
[4-byte big-endian length header][UTF-8 JSON payload of that length]
```

**Request format:**
```json
{"op": "add", "args": [5, 3]}
```

**Success response:**
```json
{"status": "ok", "result": 8}
```

**Error response:**
```json
{"status": "error", "error_code": "DIV_BY_ZERO", "message": "Cannot divide by zero"}
```

Error codes used: `UNKNOWN_OP`, `BAD_ARGS`, `DIV_BY_ZERO`, `SERVER_ERROR`.

Sending `{"op": "quit"}` tells the server to close that client's connection
gracefully. The client also has a 5-second `socket.settimeout()` — if the
server doesn't reply in time, it prints an error instead of hanging forever.

---

## Part B — Service Interface

XML-RPC doesn't use a `.proto`/IDL file like gRPC, so the interface is
documented in the docstring of `src/part_b_rpc/server.py` and here:

```
add(a, b)        -> float
subtract(a, b)   -> float
multiply(a, b)   -> float
divide(a, b)     -> float          (raises Fault "DIV_BY_ZERO" on b == 0)
reverse(s)       -> str
word_count(s)    -> int
to_uppercase(s)  -> str
get_history()    -> list of dicts
```

The client calls these as if they were local methods on `proxy` (e.g.
`proxy.add(2, 3)`) — there is no manual socket code in Part B, and remote
errors arrive as `xmlrpc.client.Fault`, which is XML-RPC's built-in error
propagation mechanism.

---

## How to run it

### Right now — both client and server on THIS machine

Open **two terminals** in this folder.

**Terminal 1 (server):**
```bash
cd src/part_a_sockets
python3 server.py --host 0.0.0.0 --port 55555
```

**Terminal 2 (client):**
```bash
cd src/part_a_sockets
python3 client.py --host 127.0.0.1 --port 55555
```

Same idea for Part B, just a different folder/port:
```bash
# Terminal 1
cd src/part_b_rpc
python3 server.py --host 0.0.0.0 --port 9000

# Terminal 2
cd src/part_b_rpc
python3 client.py --host 127.0.0.1 --port 9000
```

---

### Later — server and client on TWO DIFFERENT machines

This is the version your lecturer actually needs to see, since the
assignment requires the live demo to show different IP addresses.

The **only thing that changes** is the `--host` value the client connects
to — swap `127.0.0.1` for the server machine's real LAN IP. Nothing in the
code itself needs editing.

1. On the **server machine**, find its LAN IP:
   - Linux/Mac: `ip addr` (or `ifconfig`) — look for something like `192.168.1.23`
   - Windows: `ipconfig` — look for "IPv4 Address"

2. On the **server machine**, run (same command as before — `0.0.0.0` already
   means "accept connections from any network interface"):
   ```bash
   python3 server.py --host 0.0.0.0 --port 55555
   ```

3. On the **client machine**, run, replacing `<SERVER_LAN_IP>` with the IP
   from step 1:
   ```bash
   python3 client.py --host <SERVER_LAN_IP> --port 55555
   ```

> Make sure both machines are on the same network/Wi-Fi, and that port 55555
> (or 9000 for Part B) is allowed through the server machine's firewall.

So your two run lines for the client side look like this — comment out
whichever one you're not using:

```bash
# python3 client.py --host 127.0.0.1 --port 55555        # use NOW (same machine)
python3 client.py --host <SERVER_LAN_IP> --port 55555     # use LATER (two machines)
```

(Same pattern for `src/part_b_rpc`, just port `9000` and the RPC client.)

---

## Testing concurrency (Part A requirement: ≥3 concurrent clients)

Start the server once, then open 3 more terminals and run the client command
in each — all 3 can connect and get correct, independent results
simultaneously, since the server spawns a new thread per connection.

---

## Still to do for full submission

- [ ] `report/` — 6-page report (architecture diagrams, protocol write-up,
      challenges, sockets-vs-RPC comparison, contributions breakdown)
- [ ] `demo/` — screen recording showing both parts running across two
      real machines/IPs
- [ ] Performance benchmark (mentioned in the suggested Phase 3 timeline)
- [ ] Each group member should be ready to explain any part of the code —
      and per the assignment's academic integrity rules, AI assistance used
      while building this must be disclosed in the report.
