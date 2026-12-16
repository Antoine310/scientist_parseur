"""Public 7I packets. Keep source numbering and structural paths independently ablatable."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rtlprep.native_ledger import require
from scripts.audit_rq3_dry import compact, expected
from scripts.oracle_evidence_representation import parse_json
from scripts.run_rq3_dry import BUNDLES, PROMPT, PROMPT_SHA, digest, snapshot


def numbered(source: str) -> str:
    return "".join(f"L{i} {line}" for i, line in enumerate(source.splitlines(True), 1))


def line_paths(source: str, delivery: dict, chains: dict) -> list:
    """Resolve two-edge pilot paths only. Never export AST slots as line numbers."""
    for doc in (delivery, chains):
        require(doc["files"] == ["pilot.sv"] and
                doc["checksums"] == {"pilot.sv": digest(source.encode())}, "source binding")
    require(delivery["configuration_id"] == chains["configuration_id"], "configuration")
    group = chains["items"]["pilot"]
    lines = source.splitlines()
    anchors = {}
    seen = set()
    for item in delivery["items"]:
        slot = item["slot"]
        require(slot not in seen, "duplicate slot")
        seen.add(slot)
        if str(slot) not in group["writes"]:
            continue
        require(item == group["writes"][str(slot)] and item["status"] == "physical"
                and item["instance"] == "pilot" and item["family"] == "assignment", "write mismatch")
        (file, line, col), (end_file, end, _) = item["span"]
        require(file == end_file == 0 and line == end and 1 <= line <= len(lines)
                and col > 0 and line not in anchors.values(), "ambiguous location")
        fragment = lines[line-1][col-1:]
        tokens = item["lhs"] + [item["operator"]] + item["rhs"]
        require("".join(fragment.split()) == "".join(tokens) + ";", "assignment text")
        anchors[slot] = line
    paths = []
    used = set()
    for target, triples in group["paths"].items():
        for path in triples:
            require(len(path) == 3 and str(path[-1]) == target and
                    all(slot in anchors for slot in path), "unresolved path")
            paths.append([f"L{anchors[slot]}" for slot in path])
            used.update(path)
    require(paths and used == set(anchors) and set(map(str, used)) == set(group["writes"]),
            "incomplete path projection")
    return sorted(paths)


def build(conditions: Path) -> dict:
    require(digest(PROMPT.read_bytes()) == PROMPT_SHA, "prompt drift")
    sizes = Counter()
    packets = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        snapshot(conditions, root)
        for variant in BUNDLES:
            folder = root/variant
            inputs = expected(folder)
            source = (folder/"A/pilot.sv").read_text()
            delivery, chains = (parse_json((folder/"C"/name).read_bytes())
                                for name in ("delivery.json", "chains.json"))
            paths = line_paths(source, delivery, chains)
            for q in "ABCD":
                base = parse_json(inputs[q, "A"][0])
                require(base["rtl"] == source, "different source")
                numbered_base = dict(base, rtl=numbered(source))
                enriched = dict(numbered_base, chemins_structurels_sans_execution_ni_priorite=paths)
                arms = dict(N=numbered_base, P=enriched)
                packets[f"{variant}-{q}"] = dict(source_sha256=inputs[q, "A"][1], arms=arms)
                for arm in "ABC":
                    sizes[arm] += len(inputs[q, arm][0])
                for arm, payload in arms.items():
                    sizes[arm] += len(compact(payload))
    return dict(schema="rq3_public_projection_v1", bytes=sizes, packets=packets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conditions", type=Path)
    print(compact(build(parser.parse_args().conditions)).decode())
