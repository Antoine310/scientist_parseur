"""Grade a separate consumer against native reference walks and frozen historical evidence."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_baseline import BASE, indexed
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h21_audit import load
from scripts.h22_inputs import PINS as H21
from scripts.h24_isolation import isolated
from scripts.h24_lexical import pinned
from scripts.h24_relation_reference import run as reference


PINS = {
    "cv32e40p": "81975f15e8e584140b3134a036b3650463040dfd0664f201e86eae194205a0ca",
    "cva6-rv64": "4f501e6ce8c6e452cb98a5c74346dfebfd88486dd6b0e0edca20223ffee4f89e",
}


def grade_blocks(answer: dict, expected: dict) -> dict:
    def normalize(row):
        return row[:-1] + [[[pos, role, digest([header, labels])]
                            for pos, role, header, labels in row[-1]]]

    rows = sorted(map(normalize, answer["rows"]), key=lambda r: (r[0], r[1]))
    actions = sorted(map(normalize, answer["actions"]), key=encode)
    require(encode(dict(rows=rows, actions=actions)) == encode(expected), "control or action changed")
    path = Counter()
    for row in rows:
        path.update(step[1] for step in row[-1])
    return dict(processes=len({(r[0], r[2]) for r in rows}), writes=len(rows),
                with_control=sum(bool(r[-1]) for r in rows), steps=dict(path),
                actions=dict(Counter(r[2] for r in actions)), reply_sha256=digest(answer))


def grade_context(answer: dict, expected: dict) -> dict:
    require(answer == expected and digest(answer) == digest(expected), "site or context drift")
    groups = defaultdict(Counter)
    repeated = Counter()
    for _, rows, others in answer["owners"].values():
        for group, items in (("families", rows), ("outside", others)):
            counts = groups[group]
            for row in items:
                target, _, parent, fact = row[-4:]
                counts["total"] += 1
                counts["linked"] += target >= 0
                counts["no_syntax"] += target == -2
                counts["detached"] += target == -1
                counts["with_declaration"] += parent is not None
                counts["identities"] += fact is not None
                if group == "families" and target >= 0:
                    repeated[target] += 1
    return dict(groups=dict(groups), declarations=len(answer["declarations"]),
                macro_tokens=len(answer["macros"]), shared_targets=sum(n > 1 for n in repeated.values()),
                shared_visits=sum(n for n in repeated.values() if n > 1), reply_sha256=digest(answer))


def grade_records(answer: dict, inventory: dict, positions: dict) -> dict:
    expected = {(o, s): (f, status) for o, s, f, _, _, status, *_ in inventory["rows"] if f in BASE}
    require(len(expected) == sum(row[2] in BASE for row in inventory["rows"]), "duplicate reference")
    counts, missing, wrong, negatives = defaultdict(Counter), [], [], []
    for owner, rows in answer.items():
        for slot, family, state, value in rows:
            key = owner, slot
            require(type(slot) is int and key in expected, "foreign or duplicate record")
            needed, truth = expected.pop(key)
            require(family == needed, "wrong family")
            tally = counts[family]
            tally["total"] += 1
            status = "absent" if state is None else "exact" if state == truth else "different"
            tally[status] += 1
            if status == "absent":
                missing.append([owner, slot, family, "status"])
            elif status == "different":
                wrong.append([owner, slot, family, truth, state])
            if truth.startswith(("refused/", "unresolved/")):
                tally["negative"] += 1
                tally["negative_"+status] += 1
                negatives.append([owner, slot, family, truth, state])
            if family == "conversion":
                if value is None:
                    tally["fields_absent"] += 1
                    missing.append([owner, slot, family, "fields"])
                elif encode(value) != encode(positions[key]):
                    tally["fields_different"] += 1
                    wrong.append([owner, slot, family, positions[key], value])
                else:
                    tally["fields_exact"] += 1
                    tally["fields_refused" if "refusal" in value else "fields_fixed"] += 1
            else:
                require(value is None, "foreign conversion receipt")
    require(not expected, "missing record")
    return dict(families=dict(counts), missing_sha256=digest(sorted(missing)),
                differences=wrong, negatives=sorted(negatives), reply_sha256=digest(answer))


def relations(folder: Path, stem: str, expected: dict, views: dict) -> dict:
    blocks = pinned(folder, stem, 565)
    syntax = pinned(folder, stem, 566)
    history = pinned(folder, stem, 564)
    raw = (folder/"561.json").read_bytes()
    require(sha256(raw).hexdigest() == H21[stem][0], "wrong history")
    inventory = json.loads(raw)
    require(all(v[k] == syntax[k] for k in ("configuration_id", "population_sha256")
                for v in (blocks, history, inventory, views["census"], views["positions"])), "crossed inputs")
    require(syntax["census"] == views["census"], "foreign census")
    instances = syntax["census"]["instances"]
    comb = grade_blocks(isolated("relation", dict(query="blocks", blocks=blocks["blocks"])),
                        expected["blocks"])
    fields = ("tokens", "nodes", "outside", "implicit", "names", "links")
    request = dict(query="context", instances=instances, **{k: syntax[k] for k in fields})
    context = grade_context(isolated("relation", request), expected["context"])
    positions = indexed(views["positions"])
    core = dict(query="records", instances=instances)
    primary = isolated("relation", dict(core, supplement=syntax["supplement"]))
    baseline = grade_records(primary, inventory, positions)
    # H22 stores a wide row. Restrict its independent mode to the declared four columns.
    more = dict(core, history={o: [r[:4] for r in rows] for o, rows in history["rows"].items()},
                positions=views["positions"]["items"])
    combined = grade_records(isolated("relation", more), inventory, positions)
    return dict(schema="h24_relations_v1", configuration_id=syntax["configuration_id"],
                population_sha256=syntax["population_sha256"], reference=PINS[stem],
                blocks=comb, context=context, syntax=baseline, historical=combined)


def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    expected = reference(reports, root, stem, folder)
    require(digest(expected) == PINS[stem], "oracle drift")
    return relations(folder, stem, expected, load(reports, stem))


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["blocks"]["writes"], result["context"]["declarations"])
    for mode in ("syntax", "historical"):
        print(mode, len(result[mode]["differences"]), result[mode]["families"])
