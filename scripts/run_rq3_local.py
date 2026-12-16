"""One fixed offline 7G run. No arbitrary model, endpoint, command or input text."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPConnection
from pathlib import Path
import random
import socket
import stat
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import time

from rtlprep.census_query import file_sha
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts import run_agent_calibration_pr250 as controls
from scripts.oracle_evidence_representation import parse_json
from scripts.pilot_model_access import RUNTIME as ARCHIVE
from scripts.run_paired_evidence_model import MODEL, REVISION, RUNTIME, WEIGHTS
from scripts.run_rq3_dry import prepare, schedule

SPEC_SHA = "6a084f03fee2950fc32d8ca155f6d7fc16d6fcf4e0570c1a641242616ba528ea"
LAUNCHER = Path(__file__).with_name("rq3_local_server.py").resolve()
ALIAS = "rq3-local"
BLOCK = 3
CAP = 6000


def receipt(path: Path, data: dict) -> None:
    with path.open("xb") as f:
        f.write(encode(data))


class Local(HTTPConnection):
    def __init__(self, path: Path):
        super().__init__("localhost", timeout=120)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(str(self.path))


def call(path: Path, endpoint: str, data=None):
    client = Local(path)
    try:
        body = None if data is None else encode(data)
        client.request("GET" if body is None else "POST", endpoint, body,
                       {"Content-Type": "application/json"})
        response = client.getresponse()
        require(response.status == 200, f"server {endpoint} HTTP {response.status}")
        return parse_json(response.read(2**20))
    finally:
        client.close()


@contextmanager
def engine(server: Path, weights: Path):
    with TemporaryDirectory() as work:
        path = Path(work)/"pilot.sock"
        start = time.perf_counter_ns()
        with subprocess.Popen([sys.executable, "-ISB", str(LAUNCHER), str(server), str(weights)],
                              cwd=work, env={"HOME": work, "TMPDIR": work}, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=sys.stderr, close_fds=True) as proc:
            try:
                while True:
                    require(proc.poll() is None, "launcher or server stopped")
                    require(time.perf_counter_ns()-start < 90_000_000_000, "startup timeout")
                    if path.exists():
                        require(stat.S_ISSOCK(path.lstat().st_mode), "non-socket")
                        try:
                            if call(path, "/health").get("status") == "ok":
                                break
                        except (ConnectionRefusedError, ValueError):
                            pass
                    time.sleep(.05)
                props = call(path, "/props")
                require(props["build_info"] == RUNTIME and props["total_slots"] == 1
                        and props["default_generation_settings"]["n_ctx"] == 8192
                        and props["model_alias"] == ALIAS and Path(props["model_path"]) == weights,
                        "runtime identity")
                yield path, time.perf_counter_ns()-start
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(5)
                    except subprocess.TimeoutExpired:
                        proc.kill()


def count(path, messages):
    prompt = call(path, "/apply-template", {"messages": messages})["prompt"]
    result = call(path, "/tokenize", dict(content=prompt, add_special=True, parse_special=True))
    return len(result["tokens"])


def calibration_plan():
    require(file_sha(controls.SPEC) == SPEC_SHA, "calibration drift")
    spec = parse_json(controls.SPEC.read_bytes())
    cases = list(spec["cases"])
    random.Random(250).shuffle(cases)
    requests = {}
    for case in cases:
        messages = [{"role": "system", "content": controls.SYSTEM},
                    {"role": "user", "content": controls.prompt(case)}]
        requests[case["id"]] = dict(model=ALIAS, messages=messages,
                                   **controls.options(case["kind"], spec["output_token_cap"]))
    return spec, requests


def pilot_body(payload: bytes) -> dict:
    numbers = {"type": "array", "items": {"type": "integer"}}
    fields = dict(value={"type": ["integer", "null"]},
                  cause={"type": "string", "enum": ["reset", "load", "clear", "hold", "unknown_history"]},
                  writes=numbers, load_trace={"anyOf": [numbers, {"type": "null"}]}, citations=numbers)
    schema = dict(type="object", properties=fields, required=list(fields), additionalProperties=False)
    return dict(model=ALIAS, messages=[dict(role="user", content=payload.decode())],
                temperature=0.0, seed=250, max_tokens=192, cache_prompt=False,
                response_format=dict(type="json_schema", json_schema=dict(name="pilot", strict=True, schema=schema)))


def metadata() -> dict:
    return dict(model=MODEL, revision=REVISION, weights=WEIGHTS, runtime=RUNTIME, context=8192,
                spec=SPEC_SHA, archive=ARCHIVE.digest, launcher=file_sha(LAUNCHER),
                runner=file_sha(Path(__file__)), block=BLOCK)


def submit(server, weights, folder, key, body, cap):
    # Reserve before generating. Never resend a request with an uncertain outcome.
    dest = folder/key
    dest.mkdir()
    receipt(dest/"request.json", body)
    with engine(server, weights) as (path, startup):
        tokens = count(path, body["messages"])
        require(0 < tokens <= cap, "input budget")
        start = time.perf_counter_ns()
        result = call(path, "/v1/chat/completions", body)
        elapsed = time.perf_counter_ns()-start
        record = dict(response=result, startup_ns=startup, latency_ns=elapsed,
                      token_count=tokens, request_sha256=sha256(encode(body)).hexdigest())
        receipt(dest/"response.json", record)
        return record


def validate(record, body, cap):
    require(record["request_sha256"] == sha256(encode(body)).hexdigest(), "request drift")
    result = record["response"]
    usage = result["usage"]
    require(result["model"] == ALIAS and usage["prompt_tokens_details"]["cached_tokens"] == 0,
            "model or cache")
    require(0 < usage["prompt_tokens"] == record["token_count"] <= cap
            and 0 < usage["completion_tokens"] <= body["max_tokens"]
            and usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"],
            "usage")
    choice, = result["choices"]
    require(choice["finish_reason"] in ("stop", "length"), "finish reason")
    return choice


def gate(folder):
    spec, requests = calibration_plan()
    completions = {}
    for key, body in requests.items():
        dest = folder/key
        require((dest/"request.json").read_bytes() == encode(body), "control request")
        record = parse_json((dest/"response.json").read_bytes())
        validate(record, body, spec["input_token_cap"])
        completions[key] = record["response"]
    return controls.summarize(spec, completions)


def run(args, server, weights):
    spec, requests = calibration_plan()
    out = args.output
    if args.phase == "check":
        with engine(server, weights) as (path, startup):
            sizes = [count(path, body["messages"]) for body in requests.values()]
            require(all(0 < n <= spec["input_token_cap"] for n in sizes), "control sizes")
            print("Identity and isolation checks passed", startup, sizes)
        return
    if args.phase == "calibrate":
        out.mkdir(mode=0o700)
        receipt(out/"meta.json", metadata())
        for key, body in requests.items():
            submit(server, weights, out, key, body, spec["input_token_cap"])
        summary = gate(out)
        receipt(out/"calibration.json", summary)
        print(summary["exact"], summary["unknown_errors"], summary["qualified"])
        return
    require((out/"meta.json").read_bytes() == encode(metadata()), "configuration drift")
    summary = gate(out)
    require((out/"calibration.json").read_bytes() == encode(summary) and summary["qualified"],
            "calibration failed")
    inputs, costs = prepare(args.conditions)
    folder = out/"pilot"
    folder.mkdir()
    receipt(folder/"acquisitions.json", costs)
    for v, q, arm in schedule(BLOCK):
        key = f"{v}-{q}-{arm}"
        body = pilot_body(inputs[v, q, arm][1])
        record = submit(server, weights, folder, key, body, CAP)
        choice = validate(record, body, CAP)
        print(key, choice["finish_reason"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("check", "calibrate", "pilot"))
    for name in ("weights", "archive", "conditions", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    require(__debug__ and sys.platform == "linux", "checked Linux execution required")
    require(file_sha(args.weights) == WEIGHTS, "weight digest")
    with TemporaryDirectory() as tmp:
        with args.archive.open("rb") as f:
            require(sha256(f.read()).hexdigest() == ARCHIVE.digest, "runtime archive")
            f.seek(0)
            with tarfile.open(fileobj=f) as archive:
                archive.extractall(tmp, filter="data")
        run(args, Path(tmp)/"llama-b13072/llama-server", args.weights.resolve())
