#!/usr/bin/python3
"""Show Steam's on-screen keyboard when a text field is clicked with the mouse.

Connects to Steam's local CEF debugger (127.0.0.1:8080, enabled only while
~/.local/share/Steam/.cef-enable-remote-debugging exists) and evaluates
inject.js in every Steam UI window. Standard library only; writes nothing and
lives entirely in the user's home directory.

Usage:  steam_mouse_osk.py          keep running (service)
        steam_mouse_osk.py --once   single pass, then exit
"""

import base64
import json
import os
import socket
import struct
import sys
import time
import urllib.request

HOST = "127.0.0.1"
PORT = int(os.environ.get("STEAM_CEF_PORT", "8080"))
POLL_SECONDS = 2.0
# Windows already handled are re-checked now and then: if Steam reloads one,
# the injected script is gone and has to be evaluated again.
RECHECK_SECONDS = 15.0
HERE = os.path.dirname(os.path.abspath(__file__))

# No proxy: this only ever talks to the local machine.
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def list_targets():
    with _opener.open(f"http://{HOST}:{PORT}/json", timeout=2) as resp:
        return json.load(resp)


def is_steam_ui(target):
    """Only Steam UI windows, not web pages (store etc.)."""
    if target.get("type") != "page" or not target.get("webSocketDebuggerUrl"):
        return False
    url = target.get("url", "")
    return url.startswith("https://steamloopback.host/") or url.startswith("about:blank")


def _send_frame(sock, opcode, payload):
    header = bytes([0x80 | opcode])
    n = len(payload)
    if n < 126:
        header += bytes([0x80 | n])
    elif n < 65536:
        header += bytes([0x80 | 126]) + struct.pack(">H", n)
    else:
        header += bytes([0x80 | 127]) + struct.pack(">Q", n)
    mask = os.urandom(4)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    sock.sendall(header + mask + masked)


def _read_exact(stream, n):
    data = stream.read(n)
    if data is None or len(data) != n:
        raise ConnectionError("connection closed by the debugger")
    return data


def _read_message(stream, sock):
    """Return the next text message, or None if the server closes."""
    chunks = []
    while True:
        b1, b2 = _read_exact(stream, 2)
        opcode = b1 & 0x0F
        length = b2 & 0x7F
        if length == 126:
            (length,) = struct.unpack(">H", _read_exact(stream, 2))
        elif length == 127:
            (length,) = struct.unpack(">Q", _read_exact(stream, 8))
        mask = _read_exact(stream, 4) if b2 & 0x80 else None
        payload = _read_exact(stream, length) if length else b""
        if mask:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        if opcode == 0x8:  # close
            return None
        if opcode == 0x9:  # ping
            _send_frame(sock, 0xA, payload)
            continue
        if opcode == 0xA:  # pong
            continue
        chunks.append(payload)
        if b1 & 0x80:
            return b"".join(chunks).decode("utf-8", "replace")


def evaluate(ws_url, expression):
    """Evaluate `expression` in the given window and return its value."""
    path = "/" + ws_url.split("/", 3)[3]
    # The host in the URL is ignored: connections only ever go to localhost.
    with socket.create_connection((HOST, PORT), timeout=3) as sock:
        key = base64.b64encode(os.urandom(16)).decode()
        sock.sendall(
            (
                f"GET {path} HTTP/1.1\r\n"
                f"Host: {HOST}:{PORT}\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\n"
                "Sec-WebSocket-Version: 13\r\n\r\n"
            ).encode()
        )
        stream = sock.makefile("rb")
        status = stream.readline()
        if b" 101 " not in status:
            raise ConnectionError(f"handshake rejected: {status!r}")
        while stream.readline() not in (b"\r\n", b"\n", b""):
            pass

        request = {
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {"expression": expression, "returnByValue": True},
        }
        _send_frame(sock, 0x1, json.dumps(request).encode())
        while True:
            message = _read_message(stream, sock)
            if message is None:
                raise ConnectionError("connection closed before the reply")
            reply = json.loads(message)
            if reply.get("id") == 1:
                return reply.get("result", {}).get("result", {}).get("value")


def main():
    with open(os.path.join(HERE, "inject.js"), encoding="utf-8") as fh:
        script = fh.read()
    once = "--once" in sys.argv[1:]
    last_checked = {}  # window id -> time of the last check

    while True:
        try:
            targets = [t for t in list_targets() if is_steam_ui(t)]
        except Exception:
            targets = []  # Steam not running or debugging off: retry later.

        now = time.monotonic()
        alive = set()
        for target in targets:
            tid = target.get("id")
            alive.add(tid)
            if now - last_checked.get(tid, -RECHECK_SECONDS) < RECHECK_SECONDS:
                continue
            try:
                result = evaluate(target["webSocketDebuggerUrl"], script)
            except Exception as exc:
                print(f"window {target.get('title')!r}: {exc}", flush=True)
                continue
            last_checked[tid] = now
            if result == "installed":
                print(f"hooked window {target.get('title')!r}", flush=True)
        for tid in list(last_checked):
            if tid not in alive:
                del last_checked[tid]

        if once:
            return
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
