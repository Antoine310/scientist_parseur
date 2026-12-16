"""Measure advertised tools with an ephemeral loopback sink, never a real provider."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread

from rtlprep.native_ledger import require

BASE = ("shell_tool", "unified_exec", "multi_agent", "apps", "plugins", "tool_suggest")
EXTENDED = BASE + ("goals", "view_image", "image_generation", "sleep_tool")
MARKER = "EXERCISE_7M"


def observe(payload: dict) -> dict:
    require(payload.get("model") == "local-witness" and isinstance(payload.get("tools"), list),
            "unexpected provider request")
    require(isinstance(payload.get("input"), list), "missing messages")
    require(any(m.get("role") == "user" and any(part.get("text") == MARKER
                for part in m.get("content", [])) for m in payload["input"]), "missing witness")
    tools = sorted(t.get("name") or t["type"] for t in payload["tools"])
    return dict(tools=tools, zero_advertised_tools=not tools,
                input_roles=[m.get("role") for m in payload["input"]])


class Sink(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        if self.path != "/v1/responses" or not 0 < size <= 2**20:
            self.send_error(400)
            return
        try:
            self.server.observations.append(observe(json.loads(self.rfile.read(size))))
        except (ValueError, KeyError, TypeError, AttributeError):
            self.server.observations.append(None)
        self.send_error(400, "end of local witness")


def run(binary: str, disabled: tuple) -> dict:
    with TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Sink) as server:
        server.observations = []
        cwd, home = Path(tmp)/"task", Path(tmp)/"home"
        cwd.mkdir(mode=0o700)
        home.mkdir(mode=0o700)
        config = f"""model_provider="witness"
model="local-witness"
web_search="disabled"
[model_providers.witness]
name="witness"
base_url="http://127.0.0.1:{server.server_port}/v1"
wire_api="responses"
request_max_retries=0
stream_max_retries=0
[features]
"""
        (home/"config.toml").write_text(config + "".join(f"{key}=false\n" for key in disabled))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            result = subprocess.run(
                [binary, "exec", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
                 "--json", MARKER], env=dict(HOME=str(home), CODEX_HOME=str(home), PATH="/usr/bin:/bin"),
                cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=30)
        finally:
            server.shutdown()
            thread.join()
        require(result.returncode != 0 and len(server.observations) == 1
                and server.observations[0] is not None, "inconclusive sink")
        return dict(disabled=disabled, **server.observations[0])


if __name__ == "__main__":
    cli = shutil.which("codex")
    require(cli is not None, "missing CLI")
    version = subprocess.check_output([cli, "--version"], text=True, timeout=10).strip()
    require(version == "codex-cli 0.172.0-alpha.2", "unqualified CLI version")
    print(json.dumps(dict(version=version, model_qualified=False,
                          profiles=[run(cli, profile) for profile in (BASE, EXTENDED)]), indent=2))
