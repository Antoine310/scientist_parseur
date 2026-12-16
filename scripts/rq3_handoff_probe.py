"""Fixed Linux witness. No participant code or model in this process."""
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import sys


def receive() -> bytes:
    line = sys.stdin.buffer.readline(65537)
    if not line.endswith(b"\n") or len(line) > 65536:
        os._exit(2)
    return line[:-1]


def send(obj: dict) -> None:
    data = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("ascii")
    sys.stdout.buffer.write(data + b"\n")
    sys.stdout.buffer.flush()


def main() -> None:
    # The controller launches this file with -ISB, a clean env and closed auxiliary FDs.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from rq3_probe import check_denial, restrict

    restrict()
    check_denial(lambda: os.open("canary", os.O_RDONLY))
    check_denial(lambda: os.open("../outside", os.O_RDONLY))
    check_denial(socket.socket)
    payload = receive()
    message = json.loads(payload)
    hashes = []
    for call in message.get("allowed_calls", []):
        send({"call": call})
        hashes.append(sha256(receive()).hexdigest())
    send({"witness": sha256(payload).hexdigest(), "replies": hashes})
    os._exit(0)


if __name__ == "__main__":
    main()
