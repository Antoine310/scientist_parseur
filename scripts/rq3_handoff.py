"""Controller for public 7K messages. A single-message export and a fixed Linux rehearsal."""
import argparse
import asyncio
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from rtlprep.native_ledger import require
from scripts.audit_rq3_dry import compact, expected
from scripts.oracle_evidence_representation import parse_json
from scripts.rq3_agent_packets import build
from scripts.run_rq3_dry import BUNDLES, digest, prepare, snapshot

PROBE = Path(__file__).with_name("rq3_handoff_probe.py").resolve()
PACKETS = "9d9090930ba9181038644326eff5d0bb8dc9c9c1957554d1dc8cc9c784d7547d"
LIMIT = 65536


def packets(source: Path) -> dict:
    report = build(source)
    raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    require(digest(raw) == PACKETS, "unrecognized 7K report")
    return report["packets"]


def frame(obj: dict) -> bytes:
    data = compact(obj) + b"\n"
    require(len(data) <= LIMIT, "oversize frame")
    return data


class Session:
    """Case-local, exact-match response cache. Destroy on any protocol error."""

    def __init__(self, message: dict, replies: list):
        self.payload = frame(message)
        calls = message.get("allowed_calls", [])
        require(len(calls) == len(replies) and len(calls) in (0, 3), "scope")
        self.allowed = {frame({"call": call}): frame(reply)
                        for call, reply in zip(calls, replies, strict=True)}
        require(len(self.allowed) == len(calls), "duplicate capability")
        self.events = []
        self.closed = False

    def step(self, line: bytes) -> bytes | None:
        require(not self.closed, "closed session")
        self.closed = True
        require(0 < len(line) <= LIMIT and line.endswith(b"\n"), "invalid frame")
        if line in self.allowed:
            reply = self.allowed.pop(line)
            self.events.append(dict(call=digest(line[:-1]), response=digest(reply[:-1]),
                                    response_bytes=len(reply)-1))
            self.closed = False
            return reply
        expected_receipt = dict(witness=digest(self.payload[:-1]),
                                replies=[e["response"] for e in self.events])
        require(not self.allowed and line == frame(expected_receipt), "unauthorized call or receipt")
        return None


async def exchange(session: Session, cwd: Path) -> None:
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-ISB", str(PROBE), cwd=cwd, env={}, close_fds=True,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, limit=LIMIT)
    try:
        data = session.payload
        while data is not None:
            proc.stdin.write(data)
            await proc.stdin.drain()
            data = session.step(await proc.stdout.readline())
        proc.stdin.close()
        require(await proc.wait() == 0 and not await proc.stdout.read(1)
                and not await proc.stderr.read(1), "witness exit")
    finally:
        if proc.returncode is None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
            await proc.wait()


async def probe(session: Session, timeout: float = 10) -> str:
    require(not session.closed and not session.events, "used session")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        cwd = root/"participant"
        cwd.mkdir()
        for path in (root/"outside", cwd/"canary"):
            path.write_bytes(b"synthetic")
            require(path.read_bytes() == b"synthetic", "canary setup")
        try:
            await asyncio.wait_for(exchange(session, cwd), timeout)
        except asyncio.TimeoutError:
            return "timeout"
        except (ValueError, OSError, EOFError):
            return "integration_error"
        finally:
            session.closed = True
        return "receipt"


def rehearse(source: Path) -> dict:
    require(sys.platform == "linux" and __debug__, "checked Linux witness required")
    plan = packets(source)
    with redirect_stdout(sys.stderr):
        inputs, costs = prepare(source)
    rows = []
    with TemporaryDirectory() as tmp:
        snapshot(source, Path(tmp))
        for variant in BUNDLES:
            reconstructed = expected(Path(tmp)/variant)
            for q in "ABCD":
                key = variant+"-"+q
                raw = inputs[variant, q, "C"][1]
                require(raw == reconstructed[q, "C"][0], "MCP drift")
                replies = parse_json(raw)["mcp"]
                for arm in "ABCD":
                    message = plan[key]["arms"][arm]
                    session = Session(message, replies if arm == "D" else [])
                    status = asyncio.run(probe(session))
                    rows.append(dict(case=key, arm=arm, status=status,
                                     message=digest(session.payload[:-1]),
                                     message_bytes=len(session.payload)-1, events=session.events))
    passed = len(rows) == 64 and all(r["status"] == "receipt" for r in rows)
    return dict(schema="rq3_handoff_v1", inference=False, model_qualified=False,
                transport_passed=passed, probe=digest(PROBE.read_bytes()),
                filter=digest(PROBE.with_name("rq3_probe.py").read_bytes()),
                acquisition_calls=sum(c["calls"] for c in costs), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conditions", type=Path)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--rehearse", action="store_true")
    modes.add_argument("--export", nargs=2, metavar=("CASE", "ARM"))
    args = parser.parse_args()
    if args.rehearse:
        result = rehearse(args.conditions)
        print(json.dumps(result, sort_keys=True, indent=2))
        sys.exit(0 if result["transport_passed"] else 1)
    case, arm = args.export
    sys.stdout.buffer.write(frame(packets(args.conditions)[case]["arms"][arm]))
