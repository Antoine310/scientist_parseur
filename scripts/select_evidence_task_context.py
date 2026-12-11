"""Measure explicit design-name selection on the paired evidence development tasks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import load_catalog, require
from scripts.prepare_evidence_representation_tasks import questions
from scripts.run_evidence_representation_pilot import CASES, ROOT, compact

ORACLE = {
    "cva6_wait": (["CVA6"], 4),
    "ibex_word_difference": (["Ibex"], 4),
    "three_core_agreement": (["CV32E40P", "CVA6", "Ibex"], 10),
    "total_loads": (["CVA6", "Ibex"], 8),
    "cv32_retirement_cycle": (["CV32E40P"], 2),
    "ibex_cva6_internal_timing": (["CVA6", "Ibex"], 8),
    "encoder_proof": ([], 1),
    "encoder_zero_payload": ([], 1),
}
ANSWERS = ROOT / "benchmarks/evidence_representation_answers.json"
ANSWER_SHA = "f338d35274c1e755b0eb1cc1fa95c845cc352ec2189fc3e4978a26b5a3f9ca50"


def load_case(case):
    name, expected, ident, count = CASES[case]
    path = ROOT / "evidence" / name
    catalog, digest = load_catalog(path)
    require(expected == digest, "selection catalog SHA256")
    items = [row for row in catalog["items"] if ident is None or row["id"] == ident]
    require(len(items) == count, "selection population")
    return path, digest, ident, {**catalog, "items": items}


def named_designs(question, items):
    known = list(dict.fromkeys(row["subject"]["design"] for row in items))
    return [name for name in known
            if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", question, re.IGNORECASE)]


def select(catalog, question, *, max_bytes=16384):
    require(type(max_bytes) is int and max_bytes > 0, "selection byte budget")
    designs = named_designs(question, catalog["items"])
    items = [row for row in catalog["items"] if not designs or row["subject"]["design"] in designs]
    selected = {**catalog, "items": items}
    raw = compact(selected).encode()
    require(len(raw) <= max_bytes, "whole selection exceeds the byte budget")
    return designs, raw


def run(out):
    require(file_sha(ANSWERS) == ANSWER_SHA, "selection support oracle SHA256")
    support = json.loads(ANSWERS.read_bytes())["answers"]
    facts = {}
    payloads = {}
    for question in questions():
        key = question["id"]
        _, digest, _, full = load_case(question["case"])
        names, raw = select(full, question["question"])
        selected = json.loads(raw)["items"]
        ids = [row["id"] for row in selected]
        require((names, len(ids)) == ORACLE[key], "selection disagrees with predeclared population")
        required = support[key]["citations"]
        require(set(required) <= set(ids), "selection omitted an oracle citation")
        payloads[key] = raw
        facts[key] = {
            "catalog_sha256": digest, "case": question["case"], "named_designs": names,
            "full_items": len(full["items"]), "selected_item_ids": ids,
            "omitted_item_ids": [row["id"] for row in full["items"] if row["id"] not in ids],
            "catalog_bytes": len(compact(full).encode()), "selected_bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "answerable_support_covered": bool(required),
        }

    out.mkdir(parents=True)
    for key, raw in payloads.items():
        (out / f"{key}.json").write_bytes(raw)
    result = {"scope": "public_design_name_selection_without_claim_promotion", "questions": facts}
    (out / "selection.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run(args.out)


if __name__ == "__main__":
    main()
