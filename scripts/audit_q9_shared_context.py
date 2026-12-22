"""Independent Q9 reader. Compare complete reconstructed C and R messages."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.compact_paths import expand as expand_paths
from rtlprep.offline_tokens import tokenizer


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def read(folder, record, enc):
    code = record["message_sha256"]
    data = (folder/"messages"/(code+".txt")).read_bytes()
    assert len(data) == record["bytes"] and sha256(data).hexdigest() == code
    assert len(enc.encode(data.decode(), disallowed_special=())) == record["input_tokens"]
    return data


def reconstruct(data):
    assert data["format"] == "shared_context_v1"
    result = {}
    for name in ("controls", "outputs", "paths", "decisions"):
        group = data["groups"][name]
        pages = []
        for record in group["rows"]:
            choices = [{}]
            if name == "decisions":
                choices = [{"slot": i} for i in record["slots"]]
                record = record["page"]
            for extra in choices:
                page = {}
                for part in (extra, record, group["common"], data["origin"]):
                    assert page.keys().isdisjoint(part)
                    page.update(part)
                pages.append(page)
        result[name] = pages
    assert sha256(canonical(result)).hexdigest() == data["digest"]
    return result


def audit(base, out, ranks):
    enc = tokenizer(ranks)
    raw = (base/"manifest.json").read_bytes()
    manifest = json.loads((out/"manifest.json").read_bytes())
    assert manifest["source"] == sha256(raw).hexdigest()
    records = manifest["records"]
    times = json.loads((out/"timing.json").read_bytes())
    assert set(records) == set(times) == {f+str(i) for f in ("delta", "relay") for i in range(8)}
    names = set()
    for family, source in json.loads(raw)["families"].items():
        costs = []
        for i in range(8):
            key = family+str(i)
            assert set(times[key]) == {"pack_ns", "restore_ns"} and min(times[key].values()) > 0
            rows = {r["arm"]: r for r in source["records"] if r["case"] == key}
            assert records[key]["arm"] == "D" and records[key]["original"] == rows["C"]["message_sha256"]
            rows["D"] = records[key]
            names.add(rows["D"]["message_sha256"]+".txt")
            prompt, packed = read(out, rows["D"], enc).split(b"\n\n", 1)
            body = reconstruct(json.loads(packed))
            assert prompt+b"\n\n"+canonical(body) == read(base, rows["C"], enc)
            body["paths"] = [expand_paths(p) if "format" in p else p for p in body["paths"]]
            assert prompt+b"\n\n"+canonical(body) == read(base, rows["R"], enc)
            costs.append([rows[k]["input_tokens"] for k in "FTRCD"])
        print(family, "FTRCD", list(map(sum, zip(*costs))), "D-C", [d-c for *_, c, d in costs])
    assert names == {p.name for p in (out/"messages").iterdir()}


if __name__ == "__main__":
    audit(*(Path(x) for x in sys.argv[1:]))
