"""Tests d'intégration réels : sautés si l'exécutable slang n'est pas installé."""
import shutil
from pathlib import Path

import pytest

from rtlprep.manifest import load_design
from rtlprep.runner import analyze

pytestmark = pytest.mark.skipif(shutil.which("slang") is None, reason="slang non installé")
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("example,top,expected_paths", [
    ("counter", "counter", {"counter"}),
    ("hierarchy", "hierarchy_top", {
        "hierarchy_top", "hierarchy_top.first", "hierarchy_top.second"
    }),
])
def test_real_slang_ast(tmp_path, example, top, expected_paths):
    import json

    d = load_design(ROOT / "examples" / example / "design.json")
    result = analyze(d, tmp_path / example, timeout=90)
    assert result["status"] == "passed", result
    summary = json.loads(Path(result["summary"]).read_text(encoding="utf-8"))
    assert summary["top"] == top
    assert expected_paths.issubset({i["hierarchy_path"] for i in summary["instances"]})
    assert summary["instance_count"] == len(expected_paths)
    by_path = {entry["hierarchy_path"]: entry for entry in summary["instances"]}
    assert len(by_path) == len(expected_paths)
    assert by_path[top]["module"] == top
    if example == "counter":
        ports = {port["name"]: port["direction"] for port in by_path[top]["ports"]}
        assert ports == {"clk": "In", "rst_n": "In", "enable": "In", "count": "Out"}
    else:
        for instance in ("first", "second"):
            leaf = by_path[f"hierarchy_top.{instance}"]
            assert leaf["module"] == "leaf"
            assert {p["name"]: p["direction"] for p in leaf["ports"]} == {
                "enable": "In", "status": "Out"
            }


def test_real_slang_structured_index(tmp_path):
    import json
    from rtlprep.runner import index_design
    from rtlprep.index import get_signal_info, get_module_summary

    d = load_design(ROOT / "examples/hierarchy/design.json")
    result = index_design(d, tmp_path, timeout=90)
    assert result["status"] == "passed", result
    idx = json.loads(Path(result["index"]).read_text(encoding="utf-8"))
    assert idx["schema_version"] == 1
    assert idx["counts"]["modules"] == 2
    assert idx["counts"]["instances"] == 3
    assert [x["path"] for x in idx["instances"]] == [
        "hierarchy_top", "hierarchy_top.first", "hierarchy_top.second"
    ]
    assert get_module_summary(idx, "leaf")["instance_paths"] == [
        "hierarchy_top.first", "hierarchy_top.second"
    ]
    for name in ("first", "second"):
        path = f"hierarchy_top.{name}"
        info = get_signal_info(idx, path, "status")
        assert info["ports"][0]["direction"] == "Out"
        assert info["declarations"][0]["kind"] == "Variable"
        # Vérifie la provenance provenant de slang, pas d'une regex.
        assert info["ports"][0]["source"]["file"].endswith("leaf.sv")
        assert info["ports"][0]["source"]["line"] >= 1
    assert idx["instances"][0]["source"]["file"].endswith("top.sv")


def test_real_slang_dependency_graph(tmp_path):
    """Contrôle sémantique des vrais nœuds slang : data/control/event/ports."""
    import json
    from rtlprep.runner import dependency_design
    from rtlprep.dependencies import trace_dependencies

    d = load_design(ROOT / "examples/dependencies/design.json")
    result = dependency_design(d, tmp_path, timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    edges = {(e["source"], e["target"], e["kind"]) for e in graph["edges"]}
    expected = {
        ("dependency_top.a", "dependency_top.child.a", "port_input"),
        ("dependency_top.b", "dependency_top.child.b", "port_input"),
        ("dependency_top.sel", "dependency_top.child.sel", "port_input"),
        ("dependency_top.child.a", "dependency_top.child.and_result", "data"),
        ("dependency_top.child.b", "dependency_top.child.and_result", "data"),
        ("dependency_top.child.and_result", "dependency_top.child.y", "data"),
        ("dependency_top.child.sel", "dependency_top.child.y", "control"),
        ("dependency_top.child.y", "dependency_top.interm", "port_output"),
        ("dependency_top.interm", "dependency_top.out", "data"),
        ("dependency_top.enable", "dependency_top.count", "control"),
        ("dependency_top.rst_n", "dependency_top.count", "control"),
        ("dependency_top.clk", "dependency_top.count", "event"),
        ("dependency_top.rst_n", "dependency_top.count", "event"),
        ("dependency_top.count", "dependency_top.count", "data"),
    }
    assert expected.issubset(edges), sorted(expected - edges)
    assert graph["counts"]["warnings"] == 0, graph["warnings"]
    assert "dependency_top.a" in trace_dependencies(
        graph, "dependency_top.out", "fanin", max_depth=6
    )["visited_nodes"]


def test_real_slang_case_concat_bit_select_and_generate(tmp_path):
    """Toutes les dépendances attendues viennent du compilateur slang réel."""
    import json
    from rtlprep.runner import dependency_design
    from rtlprep.dependencies import trace_dependencies

    d = load_design(ROOT / "examples/advanced/design.json")
    result = dependency_design(d, tmp_path, timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    edges = {(e["source"], e["target"], e["kind"]) for e in graph["edges"]}
    expected = {
        ("advanced_logic.data_a", "advanced_logic.merged", "data"),
        ("advanced_logic.data_b", "advanced_logic.merged", "data"),
        ("advanced_logic.data_a", "advanced_logic.picked", "data"),
        ("advanced_logic.idx", "advanced_logic.picked", "data"),
        ("advanced_logic.sel", "advanced_logic.result", "control"),
        ("advanced_logic.merged", "advanced_logic.result", "data"),
        ("advanced_logic.data_a", "advanced_logic.result", "data"),
        ("advanced_logic.data_b", "advanced_logic.result", "data"),
        ("advanced_logic.data_a", "advanced_logic.mode_result", "data"),
        ("advanced_logic.data_b", "advanced_logic.mode_result", "data"),
    }
    assert expected.issubset(edges), sorted(expected - edges)
    assert graph["counts"]["warnings"] == 1, graph["warnings"]
    assert "Sélection de bits/plage" in graph["warnings"][0]["reason"]
    assert "advanced_logic.data_a" in trace_dependencies(
        graph, "advanced_logic.result", "fanin", max_depth=3
    )["visited_nodes"]


def test_real_slang_alternative_generate_branch(tmp_path):
    """Avec USE_XOR=0, slang doit élaborer la branche OR et non XOR."""
    import json
    from rtlprep.runner import dependency_design

    d = load_design(ROOT / "examples/advanced/alternative_design.json")
    result = dependency_design(d, tmp_path, timeout=90)
    assert result["status"] == "passed", result
    ast = json.loads((tmp_path / "elaborated_ast.json").read_text(encoding="utf-8"))
    root = next(x for x in ast["design"]["members"] if x.get("kind") == "Instance")
    child = next(x for x in root["body"]["members"]
                 if x.get("kind") == "Instance" and x.get("name") == "dut")
    blocks = [x for x in child["body"]["members"] if x.get("kind") == "GenerateBlock"]
    active = [x for x in blocks if x.get("isUninstantiated") is not True]
    assert len(active) == 1, blocks
    assigns = [x["assignment"] for x in active[0]["members"]
               if x.get("kind") == "ContinuousAssign"]
    assert len(assigns) == 1
    assert assigns[0]["right"]["kind"] == "BinaryOp"
    assert assigns[0]["right"]["op"] == "BinaryOr"

    graph = json.loads((tmp_path / "rtl_dependencies.json").read_text(encoding="utf-8"))
    edges = {(e["source"], e["target"], e["kind"]) for e in graph["edges"]}
    assert ("alternative_top.dut.data_a",
            "alternative_top.dut.mode_result", "data") in edges
    assert ("alternative_top.dut.data_b",
            "alternative_top.dut.mode_result", "data") in edges


def test_real_slang_csr_operator_difference_is_visible_in_expressions(tmp_path):
    """Vérifie que slang distingue OU/ET même avec un graphe de liens identique."""
    import json
    from rtlprep.runner import dependency_design

    trees = []
    edges = []
    for name in ("design.json", "buggy_design.json"):
        d = load_design(ROOT / "examples/security_csr" / name)
        out = tmp_path / name
        result = dependency_design(d, out, timeout=90)
        assert result["status"] == "passed", result
        graph = json.loads((out / "rtl_dependencies.json").read_text(encoding="utf-8"))
        entries = [item for item in graph["expressions"]["items"]
                   if item["target"] == "secure_csr.write_accepted_o"]
        assert len(entries) == 1, graph["expressions"]["counts"]
        assert entries[0]["coverage"] == "syntax_supported", entries[0]
        trees.append(entries[0]["expression"])
        edges.append({(edge["source"], edge["target"], edge["kind"])
                      for edge in graph["edges"]})
    assert edges[0] == edges[1]
    assert trees[0] != trees[1]
    # Only the buggy CSR has a LogicalOr operator; both use LogicalAnd.
    def operators(tree):
        if not isinstance(tree, dict):
            return set()
        result = {tree["operator"]} if "operator" in tree else set()
        for key in ("left", "right", "operand"):
            result.update(operators(tree.get(key)))
        return result
    assert "LogicalOr" not in operators(trees[0]), trees[0]
    assert "LogicalOr" in operators(trees[1]), trees[1]
    assert "LogicalAnd" in operators(trees[0]) & operators(trees[1])


def test_real_slang_counter_if_else_and_event_provenance(tmp_path):
    """Vrai AST slang : reset et incrément non bloquants sous gardes distinctes."""
    import json
    from rtlprep.runner import dependency_design

    design = load_design(ROOT / "examples/counter/design.json")
    result = dependency_design(design, tmp_path / "counter", timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    data = graph["expressions"]
    rows = [item for item in data["items"] if item["target"] == "counter.count"]
    assert len(rows) == 2, data["counts"]
    assert all(row["assignment_kind"] == "procedural" for row in rows)
    assert all(row["procedure_kind"] == "AlwaysFF" for row in rows)
    assert all(row["nonblocking"] is True for row in rows)
    assert all(row["coverage"] == "syntax_supported" for row in rows), rows
    assert all(row["source"] and row["source"]["file"].endswith("counter.sv")
               and row["source"]["line"] >= 8 for row in rows), rows
    for row in rows:
        assert {(event["edge"], event["expression"].get("path"))
                for event in row["events"]} == {
                    ("PosEdge", "counter.clk"),
                    ("NegEdge", "counter.rst_n"),
                }, row
    reset, increment = sorted(rows, key=lambda row: len(row["guards"]))
    assert [g["branch"] for g in reset["guards"]] == ["then"]
    assert reset["guards"][0]["expression"]["operator"] == "LogicalNot"
    assert reset["guards"][0]["expression"]["operand"]["path"] == "counter.rst_n"
    assert [g["branch"] for g in increment["guards"]] == ["else", "then"]
    assert increment["guards"][1]["expression"]["path"] == "counter.enable"
    assert increment["expression"]["operator"] == "Add"


def test_real_slang_csr_write_guard_in_always_ff(tmp_path):
    """La condition write_accepted_o apparaît dans le chemin de mise à jour."""
    import json
    from rtlprep.runner import dependency_design

    design = load_design(ROOT / "examples/security_csr/design.json")
    result = dependency_design(design, tmp_path / "csr", timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    rows = [item for item in graph["expressions"]["items"]
            if item["target"] == "secure_csr.value_o"]
    assert len(rows) == 2, rows
    updates = [row for row in rows if len(row["guards"]) == 2]
    assert len(updates) == 1, rows
    update = updates[0]
    assert [g["branch"] for g in update["guards"]] == ["else", "then"]
    assert update["guards"][1]["expression"]["path"] == (
        "secure_csr.write_accepted_o"
    )
    assert update["nonblocking"] is True
    assert update["expression"]["path"] == "secure_csr.wdata_i"
    assert update["coverage"] == "syntax_supported", update


def test_real_slang_advanced_case_selection_context(tmp_path):
    """Normal case : garder sélecteur et étiquettes, sans synthétiser un prédicat."""
    import json
    from rtlprep.runner import dependency_design

    design = load_design(ROOT / "examples/advanced/design.json")
    result = dependency_design(design, tmp_path / "advanced", timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    rows = [item for item in graph["expressions"]["items"]
            if item["target"] == "advanced_logic.result"
            and item.get("assignment_kind") == "procedural"]
    assert len(rows) >= 2, graph["expressions"]["counts"]
    assert all(any(guard["kind"] == "case" for guard in item["guards"])
               for item in rows), rows
    assert all(any(guard["selector"].get("path") == "advanced_logic.sel"
                   for guard in item["guards"] if guard["kind"] == "case")
               for item in rows), rows


def test_real_slang_register_flow_counter_candidates_and_guard_order(tmp_path):
    """Trois chemins AST : reset, incrément et absence syntaxique d'écriture."""
    import json
    from rtlprep.runner import dependency_design

    design = load_design(ROOT / "examples/counter/design.json")
    result = dependency_design(design, tmp_path / "register-paths", timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    records = graph["register_flow"]["items"]
    matched = [r for r in records if r["target"] == "counter.count"]
    assert len(matched) == 1, graph["register_flow"]["counts"]
    row = matched[0]
    assert row["coverage"] == "syntactic_paths_supported", row
    assert row["path_count"] == 3, row
    assert row["hold_candidate"] == "syntactic_unwritten_path", row
    assert row["same_path_multiple_nba"] is False
    assert {(e["edge"], e["signal"]) for e in row["events"]} == {
        ("PosEdge", "counter.clk"), ("NegEdge", "counter.rst_n")
    }
    assert sorted(p["write_count"] for p in row["paths"]) == [0, 1, 1]
    assert any([g["branch"] for g in p["guards"]] == ["else", "else"]
               and p["last_nonblocking_write"] is None
               for p in row["paths"])
    assert {p["last_nonblocking_write"]["source"]["line"] for p in row["paths"]
            if p["last_nonblocking_write"]} == {9, 11}


def test_real_slang_register_flow_csr_hold_candidate(tmp_path):
    """Le contrôle write_accepted_o laisse un chemin sans écriture dans FF."""
    import json
    from rtlprep.runner import dependency_design

    design = load_design(ROOT / "examples/security_csr/design.json")
    result = dependency_design(design, tmp_path / "csr-register-paths", timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    rows = [r for r in graph["register_flow"]["items"]
            if r["target"] == "secure_csr.value_o"]
    assert len(rows) == 1, rows
    row = rows[0]
    assert row["coverage"] == "syntactic_paths_supported", row
    assert row["hold_candidate"] == "syntactic_unwritten_path"
    assert row["path_count"] == 3
    assert any(p["guards"][-1]["condition"].get("path") ==
               "secure_csr.write_accepted_o" for p in row["paths"]
               if p["guards"][-1]["branch"] == "then"), row


def test_real_slang_static_bit_accesses_in_advanced_example(tmp_path):
    """Vrai slang : concaténation de deux tranches et index dynamique."""
    import json
    from rtlprep.runner import dependency_design

    design = load_design(ROOT / "examples/advanced/design.json")
    result = dependency_design(design, tmp_path / "bit-lanes", timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    data = graph["bit_accesses"]
    merged = [x for x in data["items"] if x["target"] == "advanced_logic.merged"]
    picked = [x for x in data["items"] if x["target"] == "advanced_logic.picked"]
    assert len(merged) == 1, data["counts"]
    assert merged[0]["coverage"] == "rhs_lanes_only", merged[0]
    assert merged[0]["rhs_width"] == 8, merged[0]
    assert [(x["source"], x["rhs_lsb"], x["rhs_msb"]) for x in merged[0]["source_segments"]] == [
        ("advanced_logic.data_a", 4, 7),
        ("advanced_logic.data_b", 0, 3),
    ]
    assert len(picked) == 1, data["counts"]
    assert picked[0]["coverage"] == "partial", picked[0]
    assert picked[0]["reason"] == "dynamic_or_unknown_index", picked[0]


def test_real_slang_coverage_counter_and_advanced(tmp_path):
    """Une synthèse des éléments observés, pas un taux de RTL couvert."""
    import json
    from rtlprep.runner import dependency_design

    for example in ("counter", "advanced"):
        design = load_design(ROOT / "examples" / example / "design.json")
        result = dependency_design(design, tmp_path / example, timeout=90)
        assert result["status"] == "passed", result
        graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
        coverage = graph["coverage"]
        assert coverage["scope"] == "observed_analyzer_records_only", coverage
        assert coverage["design_coverage"] == "not_measured", coverage
        assert coverage["analyzers"]["dependencies"]["edges"] == len(graph["edges"])
        assert coverage["analyzers"]["expressions"]["captured"] == len(
            graph["expressions"]["items"]
        )
        assert coverage["analyzers"]["register_flow"]["captured"] == len(
            graph["register_flow"]["items"]
        )
        assert coverage["analyzers"]["bit_accesses"]["captured"] == len(
            graph["bit_accesses"]["items"]
        )
        assert coverage["findings_total"] >= len(coverage["findings"])
        if example == "counter":
            assert coverage["analyzers"]["register_flow"]["observed_status_counts"][
                "syntactic_paths_supported"
            ] >= 1
        else:
            assert coverage["analyzers"]["bit_accesses"]["observed_status_counts"][
                "partial"
            ] >= 1
            assert any("dynamic_or_unknown_index" == f["reason"] for f in coverage["findings"])


def test_real_slang_sequential_reset_like_and_transitions(tmp_path):
    """AST réel : reconnaître le motif reset du compteur, jamais une preuve."""
    import json
    from rtlprep.runner import dependency_design

    design = load_design(ROOT / "examples/counter/design.json")
    result = dependency_design(design, tmp_path / "sequential-candidates", timeout=90)
    assert result["status"] == "passed", result
    graph = json.loads(Path(result["dependencies"]).read_text(encoding="utf-8"))
    data = graph["sequential_candidates"]
    rows = [r for r in data["items"] if r["target"] == "counter.count"]
    assert len(rows) == 1, data["counts"]
    row = rows[0]
    assert row["coverage"] == "syntactic_candidates_supported", row
    assert len(row["paths"]) == 3, row
    assert row["reset_like_detection"] == "candidate_found", row
    assert any(p["transition_candidate"]["kind"] == "unwritten_in_this_process"
               for p in row["paths"]), row
    assert any(p["reset_like_guard_candidate"] is not None
               and p["reset_like_guard_candidate"]["signal"] == "counter.rst_n"
               and p["reset_like_guard_candidate"]["edge"] == "NegEdge"
               for p in row["paths"]), row
    assert any(p["transition_candidate"]["kind"] == "last_nba_rhs_syntax"
               and p["transition_candidate"]["rhs"]["kind"] == "binary"
               for p in row["paths"]), row


def test_real_slang_evidence_anchors_are_only_ast_provenance(tmp_path):
    """Le vrai AST ancre le signal ; sans rapports, aucune preuve n'est inventée."""
    import json
    from rtlprep.mcp_data import ReadOnlyRtl
    from rtlprep.runner import dependency_design

    design = load_design(ROOT / "examples/counter/design.json")
    out = tmp_path / "evidence-counter"
    result = dependency_design(design, out, timeout=90)
    assert result["status"] == "passed", result
    api = ReadOnlyRtl(graph_file=Path(result["dependencies"]),
                      manifest_file=ROOT / "examples/counter/design.json",
                      reports_dir=out)
    response = api.evidence("counter.count")
    assert response["source_snapshot_status"] == "matching", response
    assert response["signal"] == "counter.count"
    assert response["rtl_anchors"], response
    assert all(x["source_file"] == "counter.sv" for x in response["rtl_anchors"])
    assert all(x["association"] != "signal_proof" for x in response["items"])
    assert all(not x["usable_for_current_snapshot"] for x in response["items"])
    assert not response["hypotheses_available"], response
    assert response["total"] == 3


def test_real_port_bindings(tmp_path):
    import json
    from rtlprep.completeness import run
    from scripts.check_structural_details import load, port_map

    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"top": "port_bounds", "sources": [str(ROOT / "tests/fixtures/port_bounds.sv")]}))
    out = tmp_path / "ports"
    assert run(load_design(manifest), ROOT, out, 60, structural_details=True)[0] == "passed"
    report, facts = load(out / "completeness.json"), load(out / "rtl_structure.json")
    assert port_map(report, facts) == {
        ("port_bounds.a", "data"): ("In", [1, 2, 3], [("port_bounds.bus", (), i) for i in (2, 3, 4)]),
        ("port_bounds.a", "flag"): ("In", [0], [1]),
        ("port_bounds.a", "valid"): ("Out", [0], []),
        ("port_bounds.b", "data"): ("In", [1, 2, 3], [1, 0, 1]),
        ("port_bounds.b", "flag"): ("In", [0], []),
        ("port_bounds.b", "valid"): ("Out", [0], [("port_bounds.out", (), 2)]),
        ("port_bounds.c", "data"): ("In", [1, 2, 3], [("port_bounds.bus", (), i) for i in (1, 2, 3)]),
        ("port_bounds.c", "valid"): ("Out", [0], [("port_bounds.out", (), 0)]),
    }
    assert [r["structure_refusal"] for r in report["items"] if "structure_refusal" in r] == ["nonliteral_selection"]
    assert sum(f["binding"] == "no_serialized_expression" for f in facts.values()) == 2


@pytest.mark.skipif(shutil.which("verilator") is None, reason="Verilator non installé")
def test_real_leaf_scopes(tmp_path):
    import json
    from rtlprep.completeness import measure, run
    from rtlprep.runner import run_command
    from scripts.check_structural_details import load, scope_paths

    top = "active_scopes"
    source = ROOT / "tests/fixtures/active_scopes.sv"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"top": top, "sources": [str(source)]}))
    out = tmp_path / "scopes"
    assert run(load_design(manifest), ROOT, out, 60, structural_details=True)[0] == "passed"
    xml = out / "check.xml"
    assert run_command(["verilator", "-Wno-DEPRECATED", "--xml-only", "--xml-output", str(xml), "--top", top, str(source)],
                       "xml", out, 60)["status"] == "passed"
    facts = load(out / "rtl_structure.json")
    scope_paths(xml, top, facts, {"odd", "odd[1]", "odd[3]", "odd[1].live", "odd[3].live",
                                 "even", "even.lane", "even.lane[0]", "even.lane[2]"})
    assert len(facts) == 9
    ast = load(out / "elaborated_ast.json")
    parent, = [node for node in ast["design"]["members"] if node.get("name") == top]
    loop, = [node for node in parent["body"]["members"] if node.get("name") == "odd"]
    params = [p for block in loop["members"] for p in block.get("members", []) if p["kind"] == "Parameter"]
    params[0]["value"] = params[1]["value"]
    rows, views = measure(ast, top, "fixture", str, structural_details=True)
    assert len(views["structure"]) == 4
    assert sum(r.get("structure_refusal") == "unresolved_generate_identity" for r in rows["items"]) == 5


@pytest.mark.skipif(shutil.which("verilator") is None, reason="Verilator non installé")
def test_real_array_split_paths(tmp_path):
    import json
    from copy import deepcopy
    from rtlprep.completeness import measure
    from scripts.check_array_paths import check, TOP

    out = tmp_path / "arrays"
    check(out)
    ast = json.loads((out / "slang/elaborated_ast.json").read_bytes())

    def paths(tree):
        report, views = measure(tree, TOP, "fixture", str, structural_details=True)
        assert report["families"]["instance"]["observed"] == 7
        return sorted(f["path"] for f in views["structure"].values())

    def arrays(tree):
        parent, = [node for node in tree["design"]["members"] if node.get("name") == TOP]
        return [m for m in parent["body"]["members"] if m["kind"] == "InstanceArray"]

    expected = paths(ast)
    for node in arrays(ast):
        node["members"].reverse()
    assert paths(ast) == expected
    for mutation in ("duplicate", "absent", "homonym", "broadcast"):
        tree = deepcopy(ast)
        down, up = arrays(tree)
        first, second, _ = [child["connections"][0]["expr"] for child in down["members"]]
        if mutation == "duplicate":
            first["selector"] = second["selector"].copy()
        elif mutation == "absent":
            del first["selector"]
        elif mutation == "broadcast":
            down["members"][0]["connections"][0]["expr"] = first["value"]
        else:
            up["name"] = down["name"]
        assert paths(tree) == ([] if mutation == "homonym" else [p for p in expected if ".up" in p])


def test_local_array_index_isolates_failed_siblings(tmp_path):
    import json
    from rtlprep.completeness import measure, run
    from rtlprep.index import get_signal_info
    from scripts.check_array_paths import TOP

    manifest = tmp_path / "design.json"
    manifest.write_text(json.dumps({"top": TOP, "sources": [str(ROOT / "tests/fixtures/array_bounds.sv")]}))
    out = tmp_path / "static"
    assert run(load_design(manifest), ROOT, out, 60, structural_details=True)[0] == "partial"
    ast = json.loads((out / "elaborated_ast.json").read_bytes())
    original = json.dumps(ast)
    before, _ = measure(ast, TOP, "fixture", str)
    full, views = measure(ast, TOP, "fixture", str, structural_details=True)
    assert before["reference_population_sha256"] == full["reference_population_sha256"]
    assert json.dumps(ast) == original
    index = views["local_index"]
    assert len(index["occurrence_pointers"]) == len(set(index["occurrence_pointers"].values())) == 37
    assert get_signal_info(index, TOP + ".up[2]", "q")["name"] == "q"
    down, = [m for m in ast["design"]["members"] if m.get("name") == TOP]
    array, = [m for m in down["body"]["members"] if m.get("name") == "down"]
    array["range"] = "[6:3]"
    for opaque in (False, True):
        if opaque:
            del array["members"][0]["body"]
        report, views = measure(ast, TOP, "fixture", str, structural_details=True)
        index = views["local_index"]
        assert {i["path"] for i in index["instances"]} == {TOP, *(TOP + f".up[{i}]" for i in (2, 3, 4))}
        assert len(index["excluded"]) == 1
        assert bool(report["opaque_scopes"]) == opaque
        assert report["view_errors"]["graph"] == "index_unavailable"
        assert len(index["occurrence_pointers"]) == 22


@pytest.mark.skipif(shutil.which("verilator") is None, reason="Verilator non installé")
@pytest.mark.parametrize("width", (2, 3))
def test_array_word_aliases(tmp_path, width):
    from scripts.check_word_arrays import check
    check(tmp_path / "words", width)


def test_scalar_chain_rejects_concurrent_process(tmp_path):
    import json
    from copy import deepcopy
    from rtlprep.scalar_cones import extract
    from scripts.check_guard_chain import check, TOP
    out = tmp_path / "chain"
    check(out)
    ast = json.loads((out / "slang/elaborated_ast.json").read_bytes())
    top, = [m for m in ast["design"]["members"] if m.get("name") == TOP]
    stage, = [m for m in top["body"]["members"] if m.get("name") == "post"]
    members = stage["body"]["members"]
    block, = [m for m in members if m["kind"] == "ProceduralBlock"]
    members.append(deepcopy(block))
    with pytest.raises(ValueError, match="concurrent_processes"):
        extract(ast, TOP, "negative", str)


def test_guarded_priority_and_missing_premises(tmp_path):
    from copy import deepcopy
    from rtlprep.guarded_transfers import compile_transfer, step
    from scripts.check_guard_table import controls, verify

    transfer = verify(tmp_path / "table")
    with pytest.raises(ValueError, match="mismatched_register_flow"):
        compile_transfer(transfer["model"], {})
    with pytest.raises(ValueError, match="missing_or_extra"):
        step(transfer, {}, 0)
    with pytest.raises(ValueError, match="unavailable_binary"):
        step(transfer, controls(0), 2)
    mutant = deepcopy(transfer)
    for path in mutant["paths"]:
        path["writes"].reverse()
    assert sum(step(mutant, controls(n), n >> 5)["post"] != step(transfer, controls(n), n >> 5)["post"]
               for n in range(64)) == 4
    transfer["paths"] *= 2
    with pytest.raises(ValueError, match="partition_not_unique"):
        step(transfer, controls(0), 0)


def test_guard_chain_two_edge_controls(tmp_path):
    from rtlprep.guarded_transfers import unroll
    from scripts.check_chain_trace import OUTPUT, compare
    from scripts.check_guard_table import controls, verify

    transfer = verify(tmp_path / "chain")
    with pytest.raises(ValueError, match="edge_budget"):
        unroll(transfer, [], 0, OUTPUT)
    with pytest.raises(ValueError, match="state_projection"):
        unroll(transfer, [controls(0)], 0, "guard_chain.source")
    trace = []
    for n in range(64):
        q = n >> 5
        for phase in range(5):
            word = (n & 31) ^ (31 if phase >= 3 else 0)
            if phase in (1, 4):
                if word >> 3 == 3:
                    q = 1 - (word >> 1 & 1)
                if word & 4:
                    q = word & 1
            trace.append(f"EDGE {n} {phase} {int(phase in (1, 4))} {word:05b} {q}\n")
    raw = "".join(trace).encode()
    assert compare(transfer, raw)["first_edge_pairs"]["changed_pairs"] == 4
    with pytest.raises(ValueError, match="counterexample"):
        compare(transfer, raw.replace(b"0 4 1 11111 1", b"0 4 1 11111 0", 1))


def test_local_writer_rejects_untrusted_paths(tmp_path):
    from scripts.check_guard_chain import check
    from scripts.check_local_writers import inputs
    from rtlprep.local_writers import isolate

    out = tmp_path / "chain"
    check(out)
    ast, report, index, flow = inputs(out / "slang")
    item, = isolate(ast, report, index, flow)["items"]
    assert item["status"] == "isolated_assignment_population"
    flow["items"][0]["source"]["line"] += 1
    assert isolate(ast, report, index, flow)["items"][0]["reason"] == "process_source_mismatch"
    flow["items"] *= 2
    assert isolate(ast, report, index, flow)["items"][0]["reason"] == "unavailable_flow"


def test_partial_writer_coordinates(tmp_path):
    from scripts.check_slice_writers import check
    check(tmp_path / "slice")


def test_unknown_slice_symbol_retains_occurrence(tmp_path):
    from rtlprep.capture_omissions import at
    from scripts.check_slice_writers import FIX, inventory, measure
    ast, report, index, result = measure(FIX / "slice_writers.sv", tmp_path / "slice")
    row, = [r for r in report["items"] if r["family"] == "assignment" and r["source"]["line"] == 4]
    at(ast, row["ast_path"])["left"]["value"]["symbol"] = "0 missing"
    actual = inventory(ast, report, index)
    assert len(actual["items"]) == len(result["items"]) == 5
    bad, = [r for r in actual["items"] if r["id"] == row["id"]]
    assert bad["target"] is None and bad["status"] == "unknown"


def test_order_requires_direct_unguarded_sequence(tmp_path):
    from rtlprep.capture_omissions import at
    from rtlprep.slice_conflicts import ordered
    from scripts.check_slice_writers import FIX, measure
    ast, report, index, result = measure(FIX / "slice_order.sv", tmp_path / "order")
    pid = result["items"][0]["process"]
    assert [s["guard"] for s in ordered(ast, report, index, pid)] == ["slice_order.a", "slice_order.b"]
    proc, = [r for r in report["items"] if r["id"] == pid]
    at(ast, proc["ast_path"])["body"]["stmt"]["blockKind"] = "JoinAll"
    with pytest.raises(ValueError, match="direct_sequence"):
        ordered(ast, report, index, pid)


def test_concat_site_preserves_collision_as_refusal(tmp_path):
    from copy import deepcopy
    from rtlprep.capture_omissions import at
    from rtlprep.concat_coordinates import analyze
    from scripts.check_slice_writers import FIX, measure
    a, r, i, _ = measure(FIX / "concat_coordinates.sv", tmp_path / "copy")
    site, = analyze(a, r, i)["items"]
    assert [b["bit"] for b in site["copy_lsb_first"]] == [8, 9, 1, 2, 6, 7]
    row, = [x for x in r["items"] if x["id"] == site["id"]]
    operands = at(a, row["ast_path"])["left"]["operands"]
    operands[-1] = deepcopy(operands[0])
    refused, = analyze(a, r, i)["items"]
    assert refused["id"] == site["id"] and refused["copy_refusal"] == "overlapping_target_coordinates"
    assert "copy_lsb_first" not in refused


def test_guard_exclusivity_requires_exact_signal(tmp_path):
    from rtlprep.capture_omissions import at
    from scripts.check_guard_pairs import FIX, analyze, measure, verify
    a, r, i, _ = measure(FIX / "guard_pairs.sv", tmp_path / "guards")
    verify(analyze(a, r, i))
    proc, = [x for x in r["items"] if x["family"] == "process"]
    guard = at(a, proc["ast_path"])["body"]["stmt"]["body"]["list"][0]["conditions"][0]["expr"]
    guard["symbol"] = "0 missing"
    assert not any(p["conjunction"] == "exclusive" for p in analyze(a, r, i)["pairs"])
