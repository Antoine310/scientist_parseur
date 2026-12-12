"""Prepare and score four paired views on pinned, reserved OpenTitan RTL."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import re
from tempfile import TemporaryDirectory
from time import perf_counter

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import file_sha
from rtlprep.dependencies import build_dependency_graph
from rtlprep.evidence_catalog import require
from rtlprep.index import build_index
from rtlprep.runner import run_command
from scripts.check_paired_evidence_run import RUN, calibration
from scripts.prepare_heldout_rtl_views import PRIM, REVISION, ROOT, SYSTEM, compact, load, packet_views
from scripts.rtl_fixtures import blob_sha
from scripts.run_heldout_rtl_view_pilot import CONFIG as PREVIOUS, score_output
from scripts.run_local_agent_pr249 import call
from scripts.run_paired_evidence_model import response_format

DATA = ROOT / "benchmarks/reserved-rtl-pr303"
AND = "hw/ip/prim_generic/rtl/prim_and2.sv"
UNITS = {
    "prim_onehot_mux": ("M", {"Width": 2, "Inputs": 2}, (AND,)),
    "prim_edge_detector": ("E", {"Width": 1, "EnSync": 0}, ()),
}
PINS = {
    PRIM + "prim_onehot_mux.sv": "16d377d63440dfcfbaa87cd77d4216c132cb6cd6",
    PRIM + "prim_edge_detector.sv": "94b45cd7b86baca22865f155e405316fb9218c41",
    PRIM + "prim_assert.sv": "43030af17f400a136090f11b3320ccdf4decab93",
    PRIM + "prim_assert_dummy_macros.svh": "c4421093b987a8b4ede7c79b9503eb3f906492d4",
    PRIM + "prim_assert_sec_cm.svh": "0bf68441763f55e254edf6895d72420a8fe81195",
    PRIM + "prim_flop_macros.sv": "ce59bb29d45ea4045ac524466a36de21793a0678",
    AND: "8b27bdc063bdc6975b7c4bb52c9dc7a80531bef4",
    "LICENSE": "d645695673349e3947e8e5ae42332d0ac3164cd7",
}
MODES = ("raw", "text", "index", "semantic")
OPTIONS = {**PREVIOUS["options"], "seed": 303}
CONFIG = {**PREVIOUS, "options": OPTIONS}


def retrieve(lines, targets):
    needles = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in targets) + r")\b")
    selected = {neighbor for i, line in enumerate(lines) if needles.search(line)
                for neighbor in range(max(0, i - 1), min(len(lines), i + 2))}
    return sorted(selected)


def check_source(root):
    for relative, expected in PINS.items():
        path = root / relative
        require(path.resolve() == path and blob_sha(path) == expected, f"reserved RTL blob {relative}")


def elaborate(root, out, unit, parameters, deps):
    out.mkdir()
    ast_name = out / "ast.json"
    files = [root / n for n in (*deps, PRIM + f"{unit}.sv")]
    result = run_command(["slang", "--quiet", "--disable-instance-caching", "--top", unit, "-DSYNTHESIS",
                          f"-I{root / PRIM}", *[f"-G{k}={v}" for k, v in parameters.items()],
                          "--ast-json-source-info", "--ast-json", str(ast_name), *map(str, files)],
                         "elaboration", out, 60)
    require(result["status"] == "passed", f"reserved RTL elaboration failed: {unit}")
    ast = read_ast(ast_name)
    index = build_index(ast, expected_top=unit)
    graph = build_dependency_graph(ast, expected_top=unit, index=index)
    items = graph["expressions"]["items"]
    graph["expressions"]["items"] = [r for r in items if r["source"]
                                    and Path(r["source"]["file"]).name == f"{unit}.sv"]
    return ast, index, graph


def prepare(root, out):
    root, out = root.resolve(), out.resolve()
    require(not out.is_relative_to(root), "use a new report directory outside the reserved source tree")
    check_source(root)
    out.mkdir(parents=True)
    stats, profiles = {}, {}
    gold, tasks = load(DATA / "gold.json"), load(DATA / "questions.json")
    with TemporaryDirectory(prefix="views-", dir=out) as tmp:
        for unit, (prefix, parameters, deps) in UNITS.items():
            raw = (root / PRIM / f"{unit}.sv").read_text().splitlines()
            design = elaborate(root, Path(tmp) / unit, unit, parameters, deps)
            profiles[unit] = {"parameters": parameters, "defines": ["SYNTHESIS"],
                              "source": PRIM + f"{unit}.sv", "dependencies": list(deps)}
            for q in (row for row in tasks if row["unit"] == unit):
                def listing(indices):
                    pairs = [(f"{prefix}:{i + 1}", raw[i]) for i in indices if raw[i].strip()]
                    return "\n".join(f"{key} {line}" for key, line in pairs), [key for key, _ in pairs]

                views = {"raw": listing(range(len(raw))), "text": listing(retrieve(raw, q["targets"])),
                         **packet_views(unit, prefix, q["targets"], design)}
                buffer = {}
                folder = out / q["id"]
                folder.mkdir()
                for mode in MODES:
                    content, anchors = views[mode]
                    packet = {"messages": [
                        {"role": "system", "content": SYSTEM.replace(" default parameters", " stated parameters")},
                        {"role": "user", "content": q["question"] + f"\nAnswer type: {q['kind']} or null.\n\nView\n"
                         + (content if isinstance(content, str) else compact(content))},
                    ]}
                    file = folder / f"{mode}.json"
                    file.write_text(compact(packet) + "\n")
                    support = gold[q["id"]]["support"]
                    present = sum(bool(set(group) & set(anchors)) for group in support)
                    buffer[mode] = {"sha256": file_sha(file), "visible_anchors": anchors,
                                    "anchor_groups_present": present, "anchor_groups_required": len(support)}
                stats[q["id"]] = buffer
    check_source(root)
    (out / "receipt.json").write_text(json.dumps({"scope": "bounded_rtl_representation_trial",
        "revision": REVISION, "pins": PINS, "profiles": profiles, "questions_sha256": file_sha(DATA / "questions.json"),
        "gold_sha256": file_sha(DATA / "gold.json"), "packets": stats}, indent=2) + "\n")


def trials(packets):
    tasks = load(DATA / "questions.json")
    receipt = load(packets / "receipt.json")
    require(receipt["questions_sha256"] == file_sha(DATA / "questions.json")
            and receipt["gold_sha256"] == file_sha(DATA / "gold.json"), "reserved evaluation identity")
    order = [(q, mode) for q in tasks for mode in MODES]
    random.Random(OPTIONS["seed"]).shuffle(order)
    for task, mode in order:
        meta = receipt["packets"][task["id"]][mode]
        packet = packets / task["id"] / f"{mode}.json"
        require(meta["sha256"] == file_sha(packet), "reserved packet integrity")
        yield task, mode, meta, packet


def metadata(packets):
    return {"scope": "paired_retrieval_rtl_views", "configuration": CONFIG,
            "calibration_sha256": file_sha(RUN / "calibration-3b.json"),
            "packet_receipt_sha256": file_sha(packets / "receipt.json")}


def score(packets, campaign):
    require({k: v for k, v in campaign.items() if k != "trials"} == metadata(packets), "campaign metadata mismatch")
    gold = load(DATA / "gold.json")
    totals, results = {mode: Counter() for mode in MODES}, []
    for row, (task, mode, meta, _) in zip(campaign["trials"], trials(packets), strict=True):
        ident = task["id"]
        require((row["task"], row["mode"], row["packet_sha256"]) == (ident, mode, meta["sha256"])
                and type(row["elapsed_ms"]) is int and row["elapsed_ms"] >= 0, "trial binding or time")
        result = score_output(row["response"], task, gold[ident], meta["visible_anchors"], True)
        required = meta["anchor_groups_required"]
        anchored = required > 0 and meta["anchor_groups_present"] == required
        totals[mode].update({k: int(result[k]) for k in ("exact", "exact_and_supported", "unsupported_answer",
            "abstained", "input_tokens", "output_tokens", "invalid_citations")})
        totals[mode].update(tasks=1, completed=int(result["status"] == "completed"),
                            fully_anchored_answerable=int(anchored), elapsed_ms=row["elapsed_ms"])
        results.append({"task": ident, "mode": mode, **result, "fully_anchored_answerable": anchored,
                        "elapsed_ms": row["elapsed_ms"]})
    return {"scope": "paired_retrieval_rtl_views_scored", "totals": totals, "trials": results}


def run(packets, out, port):
    require(calibration()["3b"]["qualified"], "3B calibration gate")
    server = call(port, "props")
    require(server["build_info"] == CONFIG["runtime"] and server["model_alias"] == "rtlprep-heldout-303"
            and server["total_slots"] == 1 and server["default_generation_settings"]["n_ctx"] == CONFIG["context"],
            "local calibrated runtime identity")
    campaign = {**metadata(packets), "trials": []}
    out.mkdir(parents=True)
    path = out / "campaign.json"
    tmp = out / "campaign.tmp"
    for task, mode, meta, packet in trials(packets):
        start = perf_counter()
        response = call(port, "v1/chat/completions", {
            "model": server["model_alias"], **load(packet), **OPTIONS, "response_format": response_format(task["kind"]),
        })
        campaign["trials"].append({"task": task["id"], "mode": mode, "packet_sha256": meta["sha256"],
                                   "elapsed_ms": round(1000 * (perf_counter() - start)), "response": response})
        tmp.write_text(compact(campaign) + "\n")
        tmp.replace(path)
        print(task["id"], mode, response["usage"]["prompt_tokens"], flush=True)
    (out / "scores.json").write_text(json.dumps(score(packets, campaign), indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--packets", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--source-root", type=Path)
    group.add_argument("--campaign", type=Path)
    group.add_argument("--port", type=int)
    args = parser.parse_args()
    if args.source_root:
        prepare(args.source_root, args.out)
    elif args.port:
        run(args.packets, args.out, args.port)
    else:
        with args.out.open("x") as stream:
            json.dump(score(args.packets, load(args.campaign)), stream, indent=2)
            stream.write("\n")


if __name__ == "__main__":
    main()
