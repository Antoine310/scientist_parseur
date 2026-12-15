"""Public pilot only. Exercise a fixed isolated receipt probe, never a model."""
import argparse
import asyncio
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.pilot_conditions import verify
from scripts.oracle_evidence_representation import parse_json
from scripts.score_rq3_pilot import PLAN, PROMPT_SHA

# Per-variant commitments to the 11 files of #416, including relative names.
BUNDLES = {
    "w4-0": "260a232eafedfd505fae3e21af70be78aef935e9d99c6ca257db41694aafa90c",
    "w4-1": "4d674190fec9421eda8e178b048357d27a6ef097f722e071124fee3e9a871cfc",
    "w8-0": "580039cb77216bb2591942da92bb0fe8a95281a86c0f82cb1f2239403c10988b",
    "w8-1": "411e80a8a69f55a40c4cda7673d8d668ae3a4f17ebcecf43418009562d075736",
}
ORDERS = tuple("".join(p) for p in permutations("ABC"))
PROBE = Path(__file__).with_name("rq3_probe.py").resolve()
PROMPT = PROBE.parents[1]/"docs/rq3-response.md"


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def schedule(block: int) -> list:
    require(type(block) is int and block in range(6), "block")
    order = ORDERS[block]
    return sorted(PLAN, key=lambda x: (x[0], x[1], order.index(x[2])))


def snapshot(source: Path, dest: Path) -> None:
    require(not source.is_symlink() and source.is_dir()
            and {p.name for p in source.iterdir()} == set(BUNDLES), "pilot variants")
    for variant, expected in BUNDLES.items():
        folder = source/variant
        require(not folder.is_symlink(), "linked bundle")
        verify(folder)
        hashes = {}
        for arm in "ABC":
            target = dest/variant/arm
            target.mkdir(parents=True)
            for path in (folder/arm).iterdir():
                data = path.read_bytes()
                hashes[f"{arm}/{path.name}"] = digest(data)
                (target/path.name).write_bytes(data)
        require(digest(encode(hashes)) == expected, "changed public bundle")


def packets(prompt: str, rtl: str, question: str, index: dict, replies: list) -> dict:
    common = dict(instruction=prompt, rtl=rtl, question=question)
    return {"A": encode(common), "B": encode(dict(common, index=index)),
            "C": encode(dict(common, index=index, mcp=replies))}


def prepare(source: Path) -> tuple[dict, list]:
    from scripts.check_rq_native_conditions import replay
    require(__debug__, "run with Python checks enabled")
    prompt = PROMPT.read_bytes()
    require(digest(prompt) == PROMPT_SHA, "response contract")
    inputs, costs = {}, []
    with TemporaryDirectory() as tmp:
        snapshot(source, Path(tmp))
        for variant in BUNDLES:
            folder = Path(tmp)/variant
            rtl = (folder/"A/pilot.sv").read_bytes()
            questions = parse_json((folder/"A/questions.json").read_bytes())
            index = parse_json((folder/"B/index.json").read_bytes())
            tools = parse_json((folder/"C/tools.json").read_bytes())
            start = perf_counter_ns()
            replies = asyncio.run(asyncio.wait_for(replay(folder/"C", tools), timeout=45))
            costs.append(dict(variant=variant, acquisition_ns=perf_counter_ns()-start,
                              calls=len(replies), reply_bytes=sum(len(encode(r)) for r in replies)))
            for q in questions["questions"]:
                arms = packets(prompt.decode(), rtl.decode(), q["question"], index, replies)
                for arm, payload in arms.items():
                    inputs[variant, q["id"], arm] = (digest(rtl), payload)
    require(set(inputs) == set(PLAN), "trial population")
    return inputs, costs


def probe(payload: bytes, limit: int, timeout: int) -> tuple[str, str | None]:
    if len(payload) > limit:
        return "budget_exceeded", None
    with TemporaryDirectory() as tmp:
        (Path(tmp)/"canary").touch()
        try:
            proc = subprocess.run([sys.executable, "-ISB", str(PROBE)], cwd=tmp, env={},
                                  input=payload, capture_output=True, timeout=timeout, close_fds=True)
        except subprocess.TimeoutExpired:
            return "timeout", None
        except OSError:
            return "integration_error", None
    if proc.returncode or proc.stderr or proc.stdout != digest(payload).encode():
        return "integration_error", None
    return "response", encode({"dry_run_sha256": digest(payload)}).decode()


def atomic(path: Path, data: bytes) -> None:
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(path)


def execute(dest: Path, inputs: dict, costs: list, block: int, limit: int, timeout: int) -> dict:
    import fcntl
    plan = schedule(block)
    require(type(limit) is int and type(timeout) is int and 0 < limit <= 65536 and 0 < timeout <= 30, "probe limits")
    meta = dict(schema="rq3_dry_v1", inference=False, order=ORDERS[block], block=block,
                byte_limit=limit, timeout_seconds=timeout, response_contract_sha256=PROMPT_SHA,
                probe_sha256=digest(PROBE.read_bytes()), runner_sha256=digest(Path(__file__).read_bytes()),
                bundles=BUNDLES, python=sys.version, tokens=None, model_cost=None)
    expected = []
    for key in plan:
        v, q, c = key
        source, payload = inputs[key]
        expected.append(dict(variant=v, question=q, condition=c, source_sha256=source,
                             input_sha256=digest(payload), input_bytes=len(payload)))
    meta["plan_sha256"] = digest(encode(expected))
    dest.mkdir(mode=0o700, exist_ok=True)
    require(not dest.is_symlink(), "linked output")
    require(all(not (dest/name).is_symlink() for name in (".lock", "run.json", "journal.json")),
            "linked checkpoint")
    with (dest/".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return checkpoint(dest, meta, expected, [inputs[k][1] for k in plan], costs)


def checkpoint(dest: Path, meta: dict, expected: list, payloads: list, costs: list) -> dict:
    path = dest/"run.json"
    if path.exists():
        state = parse_json(path.read_bytes())
        checksum = state.pop("sha256")
        require(checksum == digest(encode(state)) and state["meta"] == meta, "checkpoint mismatch")
        rows = state["trials"]
        require(len(rows) <= len(expected), "extra trial")
        for row, identity in zip(rows, expected):
            require(all(row[k] == v for k, v in identity.items()), "trial mismatch")
            require(row["status"] in ("response", "integration_error", "timeout", "budget_exceeded"),
                    "invalid status")
            require((identity["input_bytes"] > meta["byte_limit"]) == (row["status"] == "budget_exceeded"),
                    "budget mismatch")
            require(row["confirmed_bytes"] == (identity["input_bytes"] if row["status"] == "response" else None)
                    and type(row["elapsed_ns"]) is int and row["elapsed_ns"] >= 0, "invalid measurements")
            raw = encode({"dry_run_sha256": identity["input_sha256"]}).decode()
            require(row["raw"] == (raw if row["status"] == "response" else None), "invalid receipt")
    else:
        require({p.name for p in dest.iterdir()} == {".lock"}, "use a fresh directory")
        rows = []
        state = dict(meta=meta, trials=rows, acquisitions=[])

    def save():
        atomic(path, encode(dict(state, sha256=digest(encode(state)))))

    state["acquisitions"].append(dict(completed_before=len(rows), measurements=costs))
    save()
    for i in range(len(rows), len(expected)):
        start = perf_counter_ns()
        status, raw = probe(payloads[i], meta["byte_limit"], meta["timeout_seconds"])
        elapsed = perf_counter_ns()-start
        rows.append(dict(expected[i], status=status, raw=raw, elapsed_ns=elapsed,
                         confirmed_bytes=len(payloads[i]) if status == "response" else None))
        save()
    fields = ("variant", "question", "condition", "source_sha256", "status", "raw")
    atomic(dest/"journal.json", encode([{k: row[k] for k in fields} for row in rows]))
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conditions", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--block", type=int, choices=range(6), required=True)
    parser.add_argument("--byte-limit", type=int, default=16384)
    parser.add_argument("--timeout", type=int, default=5)
    args = parser.parse_args()
    state = execute(args.output, *prepare(args.conditions), args.block, args.byte_limit, args.timeout)
    require(all(row["status"] == "response" for row in state["trials"]), "incomplete dry run")
