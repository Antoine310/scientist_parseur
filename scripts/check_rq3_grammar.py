"""Generate offline character tests for the pinned 7G grammar, without sampling."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from rtlprep.native_ledger import require
from scripts.audit_rq3_local import collect, read
from scripts.run_rq3_local import pilot_body
from scripts.run_rq3_dry import digest


def cases(records: list) -> list:
    checks = []
    for trial in records:
        choice, = trial["measurement"]["response"]["choices"]
        key = trial["key"]
        text = choice["message"]["content"]
        if choice["finish_reason"] == "length":
            checks.append((key, "original", text, "prefix"))
            continue
        require(choice["finish_reason"] == "stop", "unsupported finish")
        checks.append((key, "original", text, "complete"))
        if key.split("-")[-2] == "D":
            require(json.loads(text)["value"] == 2 and text.count('"value": 2,') == 1,
                    "changed history case")
            for replacement, state in [('null', 'complete'), ('"null"', 'rejected'),
                                       ('false', 'rejected'), ('2.5', 'rejected')]:
                changed = text.replace('"value": 2,', f'"value": {replacement},')
                checks.append((key, replacement, changed, state))
    return checks


def check(records: list, probe: Path) -> dict:
    schema = pilot_body(b"")["response_format"]["json_schema"]["schema"]
    tests = cases(records)
    lines = [schema] + [text for _, _, text, _ in tests]
    data = "".join(json.dumps(x, sort_keys=True) + "\n" for x in lines).encode()
    result = subprocess.run([probe.resolve(strict=True)], input=data, capture_output=True,
                            timeout=30, check=True)
    require(digest(result.stderr) == "a51548a028634815f99ccede3490078b1ecbef2eac785febefead1a96727cc43",
            "different generated grammar")
    counts = Counter()
    for (key, label, _, expected), status in zip(tests, result.stdout.decode().splitlines(), strict=True):
        require(status == expected, f"{key} {label} {status}")
        counts[label + "/" + status] += 1
    return dict(grammar_sha256=digest(result.stderr), input_sha256=digest(data), counts=counts)


def slot_matches(records: list, conditions: Path) -> dict:
    """Compare exact ordered lists, without assigning a cause or rescoring."""
    counts = Counter()
    for trial in records:
        variant, _, arm = trial["key"].rsplit("-", 2)
        choice, = trial["measurement"]["response"]["choices"]
        if arm == "A" or choice["finish_reason"] != "stop":
            continue
        cited = json.loads(choice["message"]["content"])["citations"]
        folder = conditions/variant/arm
        declarations = read(folder/"index.json")["declarations"]["pilot"]
        counts[arm + "_scored"] += 1
        counts[arm + "_declaration_slots"] += cited == [d["slot"] for d in declarations]
        if arm == "C":
            paths = read(folder/"chains.json")["items"]["pilot"]["paths"]
            counts["C_path_slots"] += any(cited in choices for choices in paths.values())
    return dict(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("conditions", type=Path)
    parser.add_argument("probe", type=Path, help="trusted local build of rq3_grammar_probe.cpp")
    args = parser.parse_args()
    records = collect(args.run, args.conditions)["pilot"]
    print(json.dumps(dict(check(records, args.probe), slots=slot_matches(records, args.conditions)),
                     sort_keys=True))
