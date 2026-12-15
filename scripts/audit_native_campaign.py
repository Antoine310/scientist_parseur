"""Differential read-only audit of GitHub ZIPs. Never extract or execute contents."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read_archive(repo, run, sha, key):
    def get(path):
        return subprocess.check_output(["gh", "api", f"repos/{repo}/actions/{path}"], timeout=45)

    name = "rtlprep-rq-native-"+key
    entry, = json.loads(get(f"runs/{run}/artifacts?name={name}"))["artifacts"]
    assert entry["workflow_run"]["head_sha"] == sha and entry["workflow_run"]["id"] == run
    assert entry["name"] == name and not entry["expired"] and entry["size_in_bytes"] <= 32*1024*1024
    raw = get(f"artifacts/{entry['id']}/zip")
    assert len(raw) == entry["size_in_bytes"] and "sha256:"+sha256(raw).hexdigest() == entry["digest"]
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist()) == len(set(z.namelist())) <= 128
        assert sum(item.file_size for item in z.infolist()) <= 96*1024*1024
        assert z.testzip() is None
        print("ZIP", run, key, entry["id"], entry["digest"], flush=True)
        return {k: z.read(k) for k in z.namelist() if not k.endswith("/")}


def written(data):
    rejected = {(r["instance"], r["slot"]): r["reason"] for r in data["adapters"]["items"]
                if r["role"] == "body"}
    table = Counter()
    for row in data["written"]["items"]:
        assert rejected.pop((row["instance"], row["slot"])) == row["previous"]
        table[row["previous"], row["status"]] += 1
        if row["status"] == "refused":
            assert "reason" in row and "words" not in row
            continue
        coords, words = zip(*row["words"])
        assert len({c[0] for c in coords}) == 1 and all(a < b for a, b in zip(coords, coords[1:]))
        assert 0 < row["pivot"] < len(words)-1 and words[row["pivot"]].endswith("=")
    assert not rejected
    print("WRITTEN", sorted(table.items()))


def routes(data):
    graph = data["chains"]["items"]
    ports = data["crossings"]["items"]
    by_source, by_sink = defaultdict(set), defaultdict(set)
    for i, p in enumerate(ports):
        if "source" in p:
            by_source[tuple(p["source"])].add(i)
            by_sink[tuple(p["sink"])].add(i)
    expected = {(i, j, None) for signal in by_source.keys() & by_sink.keys()
                for i in by_sink[signal] for j in by_source[signal] if i != j}
    for path, block in graph.items():
        reads = dict(block["reads"])
        for slot, out in block["targets"]:
            for symbol in reads[slot]:
                expected.update((i, j, slot) for i in by_sink[path, symbol] for j in by_source[path, out] if i != j)
    totals = Counter()
    for row in data["twoports"]["items"]:
        i, j, via = row["first"], row["second"], row["via"]
        expected.remove((i, j, via))
        n = len(ports[i]["writers"])*len(ports[j]["readers"])
        assert row["endpoint_pairs"] == n
        totals["shared" if via is None else "assignment"] += 1
        totals["with_endpoints"] += int(bool(n))
        totals["endpoint_pairs"] += n
        totals["returns"] += int(ports[i]["source"][0] == ports[j]["sink"][0])
    assert not expected and totals == data["twoports"]["totals"]
    print("ROUTES", dict(totals))


def precedence(data):
    actual = {(r["instance"], *r["sites"]): r for r in data["precedence"]["items"]}
    assert len(actual) == len(data["precedence"]["items"])
    stats = Counter()
    for path, block in data["chains"]["items"].items():
        owners = dict(data["processes"]["relations"].get(path, []))
        facts = {r["slot"]: r for r in data["writes"]["items"][path]}
        arms = defaultdict(dict)
        for i, j, side in block["guards"]:
            arms[i][j] = side
        for i, _, links in block["disagreements"]:
            arms[i].update(links)
        for (a, x), (b, y) in combinations(sorted(block["targets"]), 2):
            if x != y or owners.get(a) is None or owners[a] != owners.get(b):
                continue
            row = actual.pop((path, a, b))
            assert row["symbol"] == x and row["process"] == owners[a]
            conflicts = sorted(j for j in arms[a].keys() & arms[b].keys() if arms[a][j] != arms[b][j])
            status = row["status"]
            stats[status] += 1
            if conflicts:
                assert status == "opposite_arms" and row["evidence"] == conflicts
            elif status == "blocking_order":
                i, j = row["evidence"]
                assert {i, j} == {a, b} and facts[i]["operator"] == facts[j]["operator"] == "="
                assert facts[i]["span"][1] < facts[j]["span"][0]
            else:
                assert status == "unknown" and not row["evidence"]
    assert not actual and stats == data["precedence"]["totals"]
    print("ORDER", dict(stats))

def pilot(pilot_zip, conditions):
    assert set(pilot_zip) == {f"w{w}-{c}.json" for w in (4, 8) for c in (0, 1)}
    required = set()
    for name, raw in pilot_zip.items():
        data = json.loads(raw)
        width, priority = map(int, name[1:-5].split("-"))
        truth = []
        for mask in range(16):
            for d in (0, 2):
                q = 5
                value = (-d if mask & 1 else d+1) % (1 << width)
                if mask & 8:
                    q = 0
                else:
                    actions = [(4, value), (2, 0)]
                    for bit, val in (actions if priority else actions[::-1]):
                        if mask & bit:
                            q = val
                truth.append(q)
        assert data["observations"] == truth+[0] and data["verilator"] == "5.040"
        assert [x["value"] for x in data["oracle"]] == [0, 0 if priority else 3, 5, None]
        prefix = name[:-5]+"/"
        common = {}
        for tag in "ABC":
            files = ["pilot.sv", "questions.json"]
            if tag != "A":
                files.append("index.json")
            if tag == "C":
                files += ["tools.json", "delivery.json", "chains.json"]
            for f in files:
                k = prefix+tag+"/"+f
                required.add(k)
                assert common.setdefault(f, conditions[k]) == conditions[k]
        assert sha256(common["pilot.sv"]).hexdigest() == data["public"]["source_sha256"]
        assert json.loads(common["questions.json"]) == data["public"]
        assert all(set(q) == {"id", "question"} for q in data["public"]["questions"])
        for f, checksum in json.loads(common["tools.json"])["sha256"].items():
            assert sha256(common[f]).hexdigest() == checksum
        assert len(json.loads(common["delivery.json"])["items"]) == 6
        paths = json.loads(common["chains.json"])["items"]["pilot"]["paths"]
        assert sum(map(len, paths.values())) == 2
    assert required == set(conditions)
    print("PILOT", len(pilot_zip), len(conditions), "132 checked")


def main(manifest):
    repo = os.environ["GITHUB_REPOSITORY"]
    z = {}
    for run, sha, keys in json.loads(Path(manifest).read_text()):
        assert isinstance(run, int) and len(sha) == 40
        for key in keys:
            assert key.isalpha() and key not in z
            z[key] = read_archive(repo, run, sha, key)
    for name in ("cv32e40p.json", "cva6-rv64.json"):
        data = {k: json.loads(v[name]) for k, v in z.items() if k not in ("pilot", "conditions")}
        assert all(len({item[k] for item in data.values()}) == 1 for k in ("configuration_id", "population_sha256"))
        print(name)
        written(data)
        routes(data)
        precedence(data)
    pilot(z["pilot"], z["conditions"])
    print("AUDIT_OK", len(z))


if __name__ == "__main__":
    main(sys.argv[1])
