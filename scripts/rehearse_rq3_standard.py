"""Loopback HTTP only. Send the 7O packets to a deterministic synthetic responder."""
import argparse
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from threading import Thread

from rtlprep.native_ledger import require
from scripts.audit_rq3_dry import compact
from scripts.oracle_evidence_representation import parse_json
from scripts.rq3_api import execute
from scripts.rq3_standard import COUNT, GENERATE, RATES, Standard, ordered, post, quote
from scripts.run_rq3_dry import digest


def fixture(path: str, raw: bytes) -> bytes:
    obj = parse_json(raw)
    require(obj["model"] in RATES and type(obj["input"]) is str and obj["tools"] == [], "envelope")
    if path == COUNT:
        require(set(obj) == {"model", "input", "tools"}, "count fields")
        return compact(dict(object="response.input_tokens", input_tokens=1000))
    require(path == GENERATE and obj == dict(
        model=obj["model"], input=obj["input"], tools=[], tool_choice="none", store=False,
        reasoning={"effort": "medium"}, max_output_tokens=2048, stream=False, background=False,
        prompt_cache_options={"mode": "explicit"}, service_tier="default", truncation="disabled"),
        "incorrect generation profile")
    message = dict(type="message", role="assistant", status="completed",
                   content=[dict(type="output_text", text='{"fixture":true}')])
    return compact(dict(object="response", id="mock_"+digest(raw), status="completed",
                        model=obj["model"], service_tier="default", output=[message],
                        usage=dict(input_tokens=1000, output_tokens=100, total_tokens=1100,
                                   input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0),
                                   output_tokens_details=dict(reasoning_tokens=40))))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        if self.headers.get("Authorization") is not None or not 0 < size < 65536:
            self.send_error(400)
            return
        data = self.rfile.read(size)
        result = fixture(self.path, data)
        self.server.calls.append((self.path, digest(data)))
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(result)))
        self.end_headers()
        self.wfile.write(result)


@contextmanager
def loopback():
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.calls = []
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def transport(path, data):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            return post(conn, path, data, {})

        try:
            yield transport, server.calls
        finally:
            server.shutdown()
            thread.join()


def rehearse(source: Path, dest: Path) -> dict:
    trials = ordered(source)
    dest.mkdir(mode=0o700)
    results = {}
    with loopback() as (transport, calls):
        for model in RATES:
            provider = Standard(model, transport, simulated=True)
            args = dest/model, trials, provider, quote(model)["full_including_pilot"]
            before = len(calls)
            pilot = execute(*args, "start", limit=3)
            require(pilot["received"] == 3 and len(calls) == before+6, "pilot")
            full = execute(*args, "resume")
            require(full["records"][:3] == pilot["records"] and full["received"] == 48, "resume")
            require(full == execute(*args, "audit"), "offline replay")
            require(len(set(calls[before:])) == 96 and
                    [p for p, _ in calls[before:]] == [COUNT, GENERATE]*48, "HTTP sequence")
            results[model] = dict(received=48, synthetic_nusd=full["spent_nusd"])
    return dict(simulated=True, inference=False, requests=len(calls), models=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    print(json.dumps(rehearse(**vars(parser.parse_args())), sort_keys=True))
