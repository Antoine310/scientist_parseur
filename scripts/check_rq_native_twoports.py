"""Reverse join over two directed port crossings."""
from collections import defaultdict
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_twoports import compose
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


def audit(rows, ports, graph):
    incoming = defaultdict(list)
    for i, p in enumerate(ports):
        if "sink" in p:
            incoming[p["sink"][0]].append(i)
    expected = set()
    for j, p in enumerate(ports):
        if "source" not in p:
            continue
        path, target = p["source"]
        block = graph.get(path, {"targets": [], "reads": []})
        reads = dict(block["reads"])
        writers = [s for s, t in block["targets"] if t == target]
        for i in incoming[path]:
            if i == j:
                continue
            symbol = ports[i]["sink"][1]
            if symbol == target:
                expected.add((i, j, None))
            expected.update((i, j, s) for s in writers if symbol in reads[s])
    assert len(rows) == len(expected)
    for row in rows:
        i, j = row["first"], row["second"]
        expected.remove((i, j, row["via"]))
        assert row["endpoint_pairs"] == len(ports[i]["writers"])*len(ports[j]["readers"])
        assert row["returns_to_instance"] == (ports[i]["source"][0] == ports[j]["sink"][0])
    assert not expected


def check(crossings, chains, out):
    out.mkdir(parents=True)
    for name in ("cv32e40p.json", "cva6-rv64.json"):
        ports, graph = load(crossings/name), load(chains/name)
        assert len(ports["items"]) == (782 if name == "cv32e40p.json" else 4108)
        result = compose(ports, graph)
        result.update(crossings_sha256=digest(ports), chains_sha256=digest(graph))
        audit(result["items"], ports["items"], graph["items"])
        raw = encode(result)
        assert len(raw) <= 32*1024*1024
        (out/name).write_bytes(raw)
        print(name, result["totals"], digest(result))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
