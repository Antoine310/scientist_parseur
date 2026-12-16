"""Offline evaluator-side preparation only. Never dispatch to a shared agent."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from rtlprep.native_ledger import require
from scripts.audit_rq3_dry import compact, expected
from scripts.oracle_evidence_representation import parse_json
from scripts.pilot_access import assignments, audit
from scripts.run_rq3_dry import BUNDLES, PROMPT, PROMPT_SHA, digest, snapshot


def projection(source: str, index: dict, sites: list) -> dict:
    """Only for the four hash-bound public fixtures. Guards use the fixture grammar."""
    lines = source.splitlines()
    require(len(lines) == 14 and lines[8].strip() == "else begin" and
            [s.strip() for s in lines[11:]] == ["end", "end", "endmodule"], "block shape")
    event = re.fullmatch(r"  always_ff @\(posedge (\w+)\) begin", lines[6])
    require(event is not None, "event")
    names = {}
    for entry in index["declarations"]["pilot"]:
        file_id, line, col = entry["declaration"]
        name = entry["name"]
        require(file_id == 0 and line in (1, 2, 3) and col > 0 and
                lines[line-1][col-1:].startswith(name), "declaration")
        widths = re.findall(r"\[(\d+):0\]", lines[line-1])
        width = 1 if line == 1 else int(widths[0])+1
        require(line == 1 or len(set(widths)) == 1, "mixed widths")
        signal = dict(line=line, column=col, bits=width,
                      role="output" if name == "q" else "internal" if line == 3 else "input")
        require(names.setdefault(name, signal) == signal, "ambiguous declaration")
    rows = assignments(lines, sites)
    require(set(names) == set("clk reset load clear invert d q chosen step result".split())
            and event[1] == "clk" and len({names[k]["bits"] for k in ("d", "q", "chosen",
                                                                      "step", "result")}) == 1,
            "signal profile")
    calculations, writes = [], []
    for line, item in sorted(rows.items()):
        expr = dict(line=line, target=item["lhs"][0], expression="".join(item["rhs"]))
        if item["operator"] == "=":
            calculations.append(expr)
            continue
        guard = re.match(r"    if \((\w+)\) ", lines[line-1])
        require(guard is not None, "write guard")
        conditions = {guard[1]: 1} if line == 8 else {"reset": 0, guard[1]: 1}
        writes.append(dict(expr, when=conditions))
    require(len(writes) == 3 and writes[0]["when"] == {"reset": 1}
            and {tuple(sorted(w["when"])) for w in writes[1:]} ==
            {("clear", "reset"), ("load", "reset")}, "guard profile")
    return dict(file="pilot.sv", domain="binary_stable_inputs", signals=names,
                continuous=calculations, event=dict(line=7, posedge=event[1]),
                nba_in_source_order=writes, resolution="last_enabled_write_else_hold")


def envelopes(common: dict, facts: dict, tools: list) -> dict:
    require(set(common) == {"instruction", "question", "rtl"}, "message fields")
    shared = dict(instruction=common["instruction"], question=common["question"])
    b = dict(shared, representation=facts)
    return dict(A=common, B=b, C=dict(common, representation=facts), D=dict(b, allowed_calls=tools))


def build(source: Path) -> dict:
    require(digest(PROMPT.read_bytes()) == PROMPT_SHA, "prompt")
    packets, sizes = {}, Counter()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        snapshot(source, root)
        for v in BUNDLES:
            folder = root/v
            base = expected(folder)
            rich = parse_json(base["A", "C"][0])
            page, *paths = rich["mcp"]
            audit(folder/"C", page, paths)
            facts = projection(rich["rtl"], rich["index"], page["items"])
            tools = [dict(name="rtl_native_sites", arguments=dict(family="assignment"))]
            tools.extend(dict(name="rtl_native_chain", arguments=dict(instance=p["instance"],
                                                                      slot=p["slot"])) for p in paths)
            for q in "ABCD":
                raw, sha = base[q, "A"]
                arms = envelopes(parse_json(raw), facts, tools)
                require(compact(arms["A"]) == raw, "control drift")
                packets[f"{v}-{q}"] = dict(source_sha256=sha, arms=arms)
                sizes.update({a: len(compact(msg)) for a, msg in arms.items()})
    return dict(schema="rq3_agent_preparation_v1", dispatch=False, bytes=sizes, packets=packets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conditions", type=Path)
    print(json.dumps(build(parser.parse_args().conditions), sort_keys=True, indent=2))
