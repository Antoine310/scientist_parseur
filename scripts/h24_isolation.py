"""One fixed reader per run, with only a request pipe and no source access."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode


# Only the probe and one independent standard-library reader enter the fresh cwd.
# Import before the filter, parse the request only after the two denial tests.
BOOT = """
import json, os, resource, socket, sys
sys.path.insert(0, ".")
import reader
from rq3_probe import restrict, check_denial
resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
restrict()
check_denial(lambda: os.open("canary", os.O_RDONLY))
check_denial(socket.socket)
request = json.loads(sys.stdin.buffer.read())
reply = reader.read(request)
data = json.dumps(reply, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()
if len(data) > (160 << 20):
    os._exit(3)
sys.stdout.buffer.write(data)
sys.stdout.buffer.flush()
os._exit(0)
"""


def isolated(name: str, request: dict) -> dict:
    require(name in {"lexical", "relation", "coordinate"}, "unknown reader")
    here = Path(__file__).parent
    payload = encode(request)
    require(len(payload) <= 144 << 20, "reader input limit")
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        (folder/"reader.py").write_bytes((here/f"h24_{name}_reader.py").read_bytes())
        if name == "coordinate":
            (folder/"h24_lexical_reader.py").write_bytes((here/"h24_lexical_reader.py").read_bytes())
        (folder/"rq3_probe.py").write_bytes((here/"rq3_probe.py").read_bytes())
        (folder/"canary").write_bytes(b"denial required")
        process = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", BOOT],
                                 env={}, close_fds=True, cwd=folder, input=payload,
                                 capture_output=True, timeout=220)
    if process.returncode:
        raise RuntimeError(f"reader failed ({process.returncode}): {process.stderr[-512:]!r}")
    return json.loads(process.stdout)
