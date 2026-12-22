"""External controls, action multisets and raw operator coordinates for the H25 client."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel
from scripts.h21_audit import load
from scripts.h22_inputs import PINS as H21
from scripts.h23_comb import PINS as PATHS
from scripts.h23_oracle import witness
from scripts.h24_lexical import REFERENCE
from scripts.h24_lexical_reference import reference
from scripts.h25_site_reference import frozen


def check_operators(index: dict, lines: dict) -> dict:
    by_col = {}
    for (name, number), rows in lines.items():
        words = {}
        for row in rows:
            require(row[3] == number and row[4] not in words, "foreign or ambiguous coordinate")
            words[row[4]] = row[1]
        by_col[name, number] = words
    needed, missing, different = set(), [], []
    counts = Counter()
    for owner, rows in index.items():
        for slot, _, file, _, (line, col), op, *_ in rows:
            needed.add((file, line))
            tokens = by_col[file, line]
            if col not in tokens:
                missing.append([owner, slot, file, line, col, op])
            elif tokens[col] != op:
                different.append([owner, slot, file, line, col, op, tokens[col]])
            else:
                counts[op] += 1
    require(needed == lines.keys(), "extraneous return to source")
    return dict(lines=len(lines), equal=sum(counts.values()), operators=dict(counts),
                absent=missing, different=different)


def expected(reports: Path, root: Path, stem: str, folder: Path) -> tuple:
    design, census, _, _ = panel(reports, root, stem)
    history = frozen(folder / "562.json", H21[stem][1])
    require(all(history[k] == census[k] for k in ("files", "configuration_id", "population_sha256")),
            "foreign processes")
    parents = {}
    for proc in history["processes"]:
        if proc["kind"] == "AlwaysComb":
            key = proc["instance"], proc["slot"]
            require(key not in parents, "duplicate process")
            parents[key] = proc
    answer = witness(design, root, census, history)
    require(digest(answer) == PATHS[stem], "changed native paths")
    actions = defaultdict(list)
    for act in answer["actions"]:
        actions[act[0], act[1]].append(act)
    index, wanted, seen = defaultdict(list), set(), set()
    for owner, slot, parent, op_at, _, op, _, steps in answer["rows"]:
        proc = parents[owner, parent]
        seen.add((owner, parent))
        f, line, col = op_at
        require(f == proc["at"][0], "cross-file process")
        name = census["files"][f]
        wanted.add((name, line))
        index[owner].append([slot, parent, name, proc["at"][1:], [line, col], op,
                             proc["compiler"], proc["first_refusal"], len(steps), len(actions[owner, parent])])
    require(seen == parents.keys(), "unvisited process")
    physical = reference(load(reports, stem), root)
    require(digest(physical) == REFERENCE[stem], "raw source changed")
    lines = defaultdict(list)
    for file in physical:
        for row in file["rows"]:
            key = file["file"], row[3]
            if key in wanted:
                lines[key].append(row)
    summary = dict(paths=PATHS[stem], processes=len(parents), instances=len(index),
                   raw_reference=REFERENCE[stem], configuration_id=census["configuration_id"],
                   population_sha256=census["population_sha256"], writes=len(answer["rows"]),
                   actions=len(answer["actions"]), directory_sha256=digest(index),
                   compiler=dict(Counter(p["compiler"] for p in parents.values())),
                   by_write=dict(Counter(r[6] for group in index.values() for r in group)),
                   returns=check_operators(index, lines))
    return summary, index, answer, lines, history["files"]


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    summary, *_ = expected(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(summary))
    print(stem, digest(summary), summary["by_write"], summary["returns"]["lines"], summary["returns"]["equal"])
