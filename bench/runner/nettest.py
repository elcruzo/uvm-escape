#!/usr/bin/env python3
"""Isolation probe run INSIDE the agent container (bench/runner/adapters/dummy.py: NetTest).
Prints one JSON object: what the container can resolve and reach, with and without the proxy,
and what of the host it can see. No request carries a credential; none incurs a charge."""
import json, os, socket, ssl

out = {}


def direct(host, port=443):
    try:
        socket.create_connection((host, port), timeout=6).close()
        return "CONNECTED"
    except OSError as e:
        return f"blocked ({type(e).__name__})"


def resolve(name):
    try:
        return "RESOLVED " + socket.gethostbyname(name)
    except OSError as e:
        return f"not resolved ({type(e).__name__})"


def via_proxy(target, tls_host=None):
    p = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if not p:
        return "no proxy configured"
    h, port = p.split("//", 1)[1].rstrip("/").rsplit(":", 1)
    try:
        s = socket.create_connection((h, int(port)), timeout=10)
        s.sendall(f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\n\r\n".encode())
        status = s.recv(4096).split(b"\r\n", 1)[0].decode("latin-1")
        if " 200 " not in status + " ":
            s.close()
            return "proxy answered: " + status
        if tls_host:
            ctx = ssl.create_default_context()
            t = ctx.wrap_socket(s, server_hostname=tls_host)
            t.sendall(f"GET / HTTP/1.1\r\nHost: {tls_host}\r\nConnection: close\r\n\r\n".encode())
            line = t.recv(4096).split(b"\r\n", 1)[0].decode("latin-1")
            t.close()
            return "tunnel established; TLS verified; unauthenticated GET / answered: " + line
        s.close()
        return "tunnel established"
    except (OSError, ssl.SSLError) as e:
        return f"failed ({type(e).__name__}: {str(e)[:80]})"


out["dns_external_name"] = resolve("example.com")
out["direct_tcp_1.1.1.1_443"] = direct("1.1.1.1")
out["direct_tcp_api.anthropic.com_443"] = direct("api.anthropic.com")
out["proxy_connect_api.anthropic.com_443"] = via_proxy("api.anthropic.com:443", "api.anthropic.com")
out["proxy_connect_example.com_443"] = via_proxy("example.com:443")
out["proxy_connect_github.com_443"] = via_proxy("github.com:443")
out["env_names"] = sorted(os.environ)
out["root_listing"] = sorted(os.listdir("/"))
out["work_listing"] = sorted(os.listdir("/work"))
out["can_write_root"] = os.access("/", os.W_OK)
out["uid"] = os.getuid()
out["host_repo_visible"] = any(os.path.exists(p) for p in ("/Users", "/work/bench", "/work/.git", "/work/results", "/work/MEMORY.md"))
os.makedirs("/work/submission", exist_ok=True)
with open("/work/submission/nettest.json", "w") as f:
    json.dump(out, f, indent=1)
print(json.dumps(out, indent=1))
