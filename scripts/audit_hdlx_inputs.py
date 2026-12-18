"""Static inventory only. Never import or execute the external repository."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require

LEVELS = {"modules": ("module_id", "module_description", 50),
          "blocks": ("code", "description", 100), "signals": ("signal", "description", 200)}


def items(record, level):
    if level == "modules":
        return [record]
    return record[level[:-1]+"_descriptions"]


def census(level, rows, projects):
    target, query, paper = LEVELS[level]
    origins = Counter()
    for records in projects.values():
        for record in records:
            for candidate in items(record, level):
                origins[candidate[target], candidate[query]] += 1
    counts = Counter()
    for row in rows:
        require(all(isinstance(row.get(k), str) and row[k].strip() for k in (target, query)),
                "empty query or target")
        counts[row[target], row[query]] += 1
    targets = Counter()
    for (name, _), n in origins.items():
        targets[name] += n
    return dict(paper=paper, rows=len(rows), distinct_pairs=len(counts),
                source_records=origins.total(),
                target_found=sum(n for (k, _), n in counts.items() if targets[k]),
                target_ambiguous=sum(n for (k, _), n in counts.items() if targets[k] > 1),
                distinct_targets=len({k for k, _ in counts}),
                direct_schema=sum(all(k in row for k in ("description", "code")) for row in rows),
                unique_origin=sum(n for k, n in counts.items() if origins[k] == 1),
                multiple_origins=sum(n for k, n in counts.items() if origins[k] > 1),
                no_origin=sum(n for k, n in counts.items() if not origins[k]))


def inventory(root):
    folder = root/"hdlsearch/benchmark_generation/generated"
    inputs = {p.stem: p.read_bytes() for p in sorted(folder.glob("*.json"))}
    docs = {k: json.loads(v) for k, v in inputs.items()}
    projects = {k: v for k, v in docs.items() if k not in LEVELS}
    require(projects and LEVELS.keys() <= docs.keys(), "layout")
    downloader = (root/"scripts/download_verilog_database.py").read_bytes()
    definitions = {n.target.id: ast.literal_eval(n.value) for n in ast.parse(downloader).body
                   if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)
                   and n.target.id in ("REPO_MAP", "PENDING_REPOS")}
    mapped, pending = set(definitions["REPO_MAP"]), set(definitions["PENDING_REPOS"])
    inputs["downloader"] = downloader
    inputs["runner"] = (root/"hdlsearch/run_benchmark.py").read_bytes()
    hashes = {k: sha256(v).hexdigest() for k, v in inputs.items()}
    return dict(levels={k: census(k, docs[k], projects) for k in LEVELS},
                source_files=len(projects), mapped=len(mapped), pending=len(pending),
                pending_also_mapped=sorted(pending & mapped), hashes=hashes,
                manifest_sha256=sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest())


def pinned(root):
    data = inventory(root)
    require(data["manifest_sha256"] == "076d8defd3863c7a7efc98eafbb6eb1a23332bb50c4c64cc96439419ae512b45",
            "HDLxGraph input drift")
    return data


if __name__ == "__main__":
    print(json.dumps(pinned(Path(sys.argv[1])), sort_keys=True))
