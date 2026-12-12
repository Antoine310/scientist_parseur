"""Build source, index and engine views from pinned holdout units."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rtlprep.analysis_budgets import read_ast
from rtlprep.capture_audit import audit_capture
from rtlprep.capture_omissions import at
from rtlprep.census_query import file_sha
from rtlprep.composed_packed_casts import audit_packed_casts
from rtlprep.manifest import load_design
from rtlprep.runner import dependency_design
from scripts.rtl_fixtures import blob_sha
from scripts.run_integral_conversion_chains import ROOT

DATA = ROOT / "benchmarks/heldout-rtl-pr296"
REVISION = "fc1fb41c808f8d22a992c6e6240264126e4af788"
PRIM = "hw/ip/prim/rtl/"
FLOP = "hw/ip/prim_generic/rtl/prim_flop.sv"
UNITS = {
    "prim_packer": ("P", 299, (PRIM + "prim_util_pkg.sv", PRIM + "prim_packer.sv")),
    "prim_count": ("C", 162, (PRIM + "prim_count_pkg.sv", FLOP, PRIM + "prim_count.sv")),
}
PINS = {
    PRIM + "prim_packer.sv": "96f4b77626ee284491bc9e7e544fa3ae6d52e335",
    PRIM + "prim_count.sv": "5b941dbd11e9486f961a070eb99277ac203cf3b9",
    PRIM + "prim_count_pkg.sv": "f87139fc23819152d439010f5f37480353babb8e",
    PRIM + "prim_util_pkg.sv": "29293161b510f359a9891522cc39762a90cda93f",
    PRIM + "prim_assert.sv": "43030af17f400a136090f11b3320ccdf4decab93",
    PRIM + "prim_assert_dummy_macros.svh": "c4421093b987a8b4ede7c79b9503eb3f906492d4",
    PRIM + "prim_assert_sec_cm.svh": "0bf68441763f55e254edf6895d72420a8fe81195",
    PRIM + "prim_flop_macros.sv": "ce59bb29d45ea4045ac524466a36de21793a0678",
    FLOP: "066a8c6ad195202e77e2e516d3873d31cf7dd56b",
    "LICENSE": "d645695673349e3947e8e5ae42332d0ac3164cd7",
}
MODES = ("raw", "index", "semantic")
SYSTEM = (
    "Answer questions about the given SystemVerilog unit using only the supplied view and default parameters. "
    "When the answer is not established by that view, return null. Cite only supplied source labels such as "
    "P:123 or C:123. Give the shortest set of source labels that supports the answer."
)


def load(path):
    return json.loads(path.read_bytes())


def compact(data):
    return json.dumps(data, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def check_sources(root):
    for name, digest in PINS.items():
        path = root / name
        if not path.resolve().is_relative_to(root) or blob_sha(path) != digest:
            raise ValueError(f"holdout blob mismatch: {name}")


def elaborate(root, out, top, files):
    out.mkdir()
    manifest = out / "design.json"
    manifest.write_text(compact({"top": top, "sources": [str(root / name) for name in files],
                                 "include_dirs": [str(root / PRIM)], "defines": ["SYNTHESIS"]}))
    status = dependency_design(load_design(manifest), out, 100)
    if status["status"] != "passed":
        failure = status.get("error")
        if top != "prim_count" or failure != "AST JSON inexploitable : unproven_generate_instance_scope":
            raise ValueError(f"unexpected holdout analysis outcome: {status}")
        assert (out / "elaborated_ast.json").is_file()
        return {"status": "index_refused", "reason": "unproven_generate_instance_scope"}, None
    ast = read_ast(out / "elaborated_ast.json")
    index = load(out / "rtl_index.json")
    graph = load(out / "rtl_dependencies.json")
    return {"status": "available"}, (ast, index, graph)


def anchor(prefix, line):
    return f"{prefix}:{line}"


def packet_views(top, prefix, targets, design):
    if design is None:
        refusal = {"status": "index_refused", "reason": "unproven_generate_instance_scope"}
        return {mode: (refusal, []) for mode in ("index", "semantic")}
    ast, index, graph = design
    root, = [i for i in index["instances"] if i["path"] == top]
    ports = [{"anchor": anchor(prefix, p["source"]["line"]), "name": p["name"],
              "type": p["type"], "direction": p["direction"]} for p in root["ports"] if p["name"] in targets]
    expressions = [r for r in graph["expressions"]["items"] if r["target"].rsplit(".", 1)[-1] in targets]
    case = [r for r in audit_capture(ast, index, graph)["items"]
            if Path(r["source"]["file"]).name == f"{top}.sv"
            and any(s["source"]["line"] == r["source"]["line"] for s in expressions)]
    process_by_line = {}
    for row in case:
        if row["context"] == "continuous":
            continue
        path = row["ast_path"]
        while path:
            node = at(ast, path)
            if isinstance(node, dict) and node.get("kind") == "ProceduralBlock":
                process_by_line[row["source"]["line"]] = node["source_line"]
                break
            path = path.rpartition("/")[0]
    writers, expressions_view = [], []
    for row in expressions:
        line = row["source"]["line"]
        facts = {"anchor": anchor(prefix, line), "target": row["target"], "kind": row["assignment_kind"],
                 "procedure": row.get("procedure_kind"), "nonblocking": row.get("nonblocking")}
        if line in process_by_line:
            facts["procedure_anchor"] = anchor(prefix, process_by_line[line])
        writers.append(facts)
        expressions_view.append({**facts, **{k: row[k] for k in ("expression", "coverage", "guards", "events") if k in row}})
    scoped = [row for row in case if row["rhs_kind"] in ("ElementSelect", "RangeSelect", "Concatenation")]
    composed = audit_packed_casts(ast, index, scoped)
    origins = []
    for row in composed["items"]:
        if "candidate" not in row:
            continue
        data = row["candidate"]
        coordinates = [
            [p["target_bit"], p["origin"]["signal"], p["origin"]["bit"]]
            for p in data["positions_lsb_first"] if p["origin"]["kind"] == "bit"
        ]
        if len(coordinates) == len(data["positions_lsb_first"]):
            origins.append({"anchor": anchor(prefix, row["source"]["line"]), "target": data["target"]["signal"],
                            "coordinates": coordinates})
    base = {"status": "available", "ports": ports, "writers": writers}
    semantics = {**base, "expressions": expressions_view, "packed_bit_coordinates": origins,
                 "scope": "local_expression_and_source_positions"}
    visible = sorted({item[k] for item in ports + writers for k in ("anchor", "procedure_anchor") if k in item})
    return {"index": (base, visible), "semantic": (semantics, visible)}


def prepare(root, out):
    root, out = root.resolve(), out.resolve()
    if out.is_relative_to(root):
        raise ValueError("use an output directory outside the reserved source tree")
    check_sources(root)
    out.mkdir(parents=True)
    stats, configs = {}, {}
    tasks = load(DATA / "questions.json")["tasks"]
    with TemporaryDirectory(prefix="heldout-analysis-", dir=out) as layout:
        for unit, (prefix, span, files) in UNITS.items():
            status, design = elaborate(root, Path(layout) / unit, unit, files)
            source_lines = (root / files[-1]).read_text().splitlines()[:span]
            raw = [(anchor(prefix, i), line) for i, line in enumerate(source_lines, 1) if line.strip()]
            configs[unit] = {**status, "source": files[-1], "source_blob": PINS[files[-1]],
                             "visible_source_interval": [1, span], "dependencies": list(files[:-1]),
                             "defines": ["SYNTHESIS"], "configuration": "official_defaults"}
            for task in tasks:
                if task["design"] != unit:
                    continue
                case = out / task["id"]
                case.mkdir()
                views = {"raw": ("\n".join(f"{key} {line}" for key, line in raw), [key for key, _ in raw]),
                         **packet_views(unit, prefix, task["targets"], design)}
                stats[task["id"]] = {}
                for mode in MODES:
                    content, visible = views[mode]
                    text = content if isinstance(content, str) else compact(content)
                    packet = {"messages": [
                        {"role": "system", "content": SYSTEM},
                        {"role": "user", "content": task["question"] + f"\nAnswer type: {task['kind']} or null.\n\nView\n" + text},
                    ]}
                    file = case / f"{mode}.json"
                    file.write_text(compact(packet) + "\n")
                    stats[task["id"]][mode] = {"sha256": file_sha(file), "view_bytes": len(text.encode()),
                                              "visible_anchors": visible}
    check_sources(root)
    metadata = {"scope": "paired_heldout_rtl_views", "revision": REVISION, "designs": configs,
                "pins": PINS, "questions_sha256": file_sha(DATA / "questions.json"), "packets": stats}
    (out / "receipt.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    prepare(args.source_root, args.out)


if __name__ == "__main__":
    main()
