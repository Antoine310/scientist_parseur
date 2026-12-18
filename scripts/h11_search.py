"""Signal-first classical retrieval. No access to evaluator keys."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes

QUESTIONS = Path(__file__).resolve().parents[1]/"benchmarks/h11/questions.json"


def snapshot(reports, root):
    def read(name, pin):
        buf = (reports/name/"cva6-rv64.json").read_bytes()
        require(sha256(buf).hexdigest() == pin, "report drift")
        return json.loads(buf)
    data = read("rq-nba-decisions", "a1aa076158681902c1b813cd407981150bace4502a22e2bf98f291651aa335a1")
    ledger = read("rq-native-ports", "f51c2ebdec648e381704e6616d4e865a449f966f611ff93bd869558b6773a28c")
    from scripts.price_cpu_ports import reconcile
    reconcile(data, ledger)
    require(sorted(data["checksums"]) == data["files"], "manifest")
    files = {f: source_bytes(root, f, checksum).decode().splitlines()
             for f, checksum in data["checksums"].items()}
    return files, data


def hits(files, pattern):
    regex = re.compile(pattern)
    for name, lines in files.items():
        for i, line in enumerate(lines, 1):
            if match := regex.search(line.split("//")[0]):
                yield name, i, match


def search(files, signal):
    require(re.fullmatch(r"[a-zA-Z_]\w*", signal), "simple identifier")
    keep = defaultdict(set)
    ports = set()
    for name, i, match in hits(files, rf"\.(\w+)\s*\(\s*{signal}\s*\)"):
        keep[name].add(i)
        if match[1].endswith("_o"):
            ports.add(match[1])
    if ports:
        pattern = r"\b(?:" + "|".join(sorted(ports)) + r")\s*<?=([^=]|$)"
        for name, i, _ in hits(files, pattern):
            keep[name].add(i)
    return keep


def numbered(files, keep, radius):
    out = []
    for name in sorted(keep):
        lines = files[name]
        indices = range(1, len(lines)+1) if radius is None else sorted({
            j for i in keep[name] for j in range(max(1, i-radius), min(len(lines), i+radius)+1)})
        out.append(name)
        out.extend(f"{i} {lines[i-1]}" for i in indices)
    return "\n".join(out)
