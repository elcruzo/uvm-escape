#!/usr/bin/env python3
"""Allow-listing HTTP CONNECT proxy for the agent container. Standard library only.

  ALLOW="api.anthropic.com:443" python3 proxy.py [port]

Admits `CONNECT host:port` only for pairs listed in ALLOW (comma-separated); answers 403 to every
other request, including plain HTTP. Prints one line per request: ALLOW or DENY, the target, and on
close the byte counts in both directions. The runner stores this log with the run record. The
proxy does not inspect TLS: it limits where the agent can connect, not what it sends there.
"""
import os, select, socket, sys, threading, time

ALLOW = {x.strip().lower() for x in os.environ.get("ALLOW", "").split(",") if x.strip()}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def pump(a, b):
    up = down = 0
    try:
        while True:
            r, _, _ = select.select([a, b], [], [], 600)
            if not r:
                break
            for s in r:
                d = s.recv(65536)
                if not d:
                    return up, down
                if s is a:
                    b.sendall(d); up += len(d)
                else:
                    a.sendall(d); down += len(d)
    except OSError:
        pass
    return up, down


def handle(c, addr):
    try:
        c.settimeout(30)
        head = b""
        while b"\r\n\r\n" not in head and len(head) < 8192:
            d = c.recv(4096)
            if not d:
                return
            head += d
        line = head.split(b"\r\n", 1)[0].decode("latin-1")
        parts = line.split()
        target = parts[1].lower() if len(parts) >= 2 else ""
        if len(parts) < 3 or parts[0].upper() != "CONNECT" or target not in ALLOW:
            log("DENY", repr(line[:120]))
            c.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
            return
        host, port = target.rsplit(":", 1)
        try:
            u = socket.create_connection((host, int(port)), timeout=30)
        except OSError as e:
            log("ALLOW-UNREACHABLE", target, type(e).__name__)
            c.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
            return
        c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        c.settimeout(None)
        up, down = pump(c, u)
        u.close()
        log("ALLOW", target, f"bytes_up={up}", f"bytes_down={down}")
    except OSError:
        pass
    finally:
        c.close()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", port)); s.listen(64)
    log("PROXY listening", port, "allow:", sorted(ALLOW) or "nothing")
    while True:
        c, addr = s.accept()
        threading.Thread(target=handle, args=(c, addr), daemon=True).start()


if __name__ == "__main__":
    main()
