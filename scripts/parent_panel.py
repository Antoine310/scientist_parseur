"""One checked copy of an original structural fixture per configuration."""
from hashlib import sha256
from pathlib import Path

from rtlprep.native_ledger import require

ROOT = Path(__file__).resolve().parents[1]/"benchmarks/o8fg"
PIN = "2ba6ed3e69299137cdd7e28762c85d2037e1f6bafd603a98d4faf9411425bb94"


def sources(tag: int, root=ROOT) -> dict[str, bytes]:
    require(type(tag) is int and tag in (0, 1), "profile")
    raw = (root/"SHA256SUMS").read_bytes()
    require(sha256(raw).hexdigest() == PIN, "manifest drift")
    files = {}
    for line in raw.decode().splitlines():
        checksum, name = line.split()
        path = root/name
        buf = path.read_bytes()
        require(not path.is_symlink() and sha256(buf).hexdigest() == checksum, "source drift")
        files[name] = buf
    require(set(files) == {p.name for p in root.iterdir()}-{"SHA256SUMS"}, "inventory drift")
    require(files["fabric.sv"].count(b"TAG = 0") == 1, "profile selector")
    if tag:
        files["fabric.sv"] = files["fabric.sv"].replace(b"TAG = 0", b"TAG = 1")
    return files


def manifest(tag):
    return {k: sha256(v).hexdigest() for k, v in sources(tag).items()}
