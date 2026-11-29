from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from .analysis import summarize_ast
from .index import build_index
from .dependencies import build_dependency_graph
from .manifest import Design
from .analysis_budgets import read_ast, AnalysisBudgetError

# The historical hash deliberately does not claim transitive include coverage.
SOURCE_FINGERPRINT_SCOPE = "declared_source_bytes_top_include_paths_defines_only"

TOOL_NAMES = ("slang", "verilator", "yosys", "sby", "eqy", "openroad")


def doctor() -> dict:
    import importlib.util
    return {
        "tools": {name: shutil.which(name) for name in TOOL_NAMES},
        "python_modules": {
            name: importlib.util.find_spec(name) is not None
            for name in ("pyslang", "cocotb", "pytest")
        },
    }


def fingerprint(design: Design) -> str:
    h = hashlib.sha256()
    h.update(design.top.encode())
    for source in design.sources:
        h.update(str(source).encode())
        h.update(source.read_bytes())
    for path in design.includes:
        h.update(str(path).encode())
    for define in design.defines:
        h.update(define.encode())
    return h.hexdigest()


def run_command(cmd: list[str], label: str, out_dir: Path, timeout: int = 120) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    executable = shutil.which(cmd[0])
    result = {
        "task": label, "argv": cmd, "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "missing_tool" if executable is None else "not_run",
        "returncode": None, "elapsed_seconds": 0.0,
    }
    if executable is None:
        result["error"] = f"Outil absent du PATH: {cmd[0]}"
    else:
        start = time.monotonic()
        try:
            proc = subprocess.run(
                cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=timeout, check=False,
            )
            result["elapsed_seconds"] = round(time.monotonic() - start, 3)
            result["returncode"] = proc.returncode
            result["status"] = "passed" if proc.returncode == 0 else "failed"
            (out_dir / f"{label}.stdout.log").write_text(proc.stdout, encoding="utf-8")
            (out_dir / f"{label}.stderr.log").write_text(proc.stderr, encoding="utf-8")
        except subprocess.TimeoutExpired as exc:
            result["elapsed_seconds"] = round(time.monotonic() - start, 3)
            result["status"] = "timeout"
            result["error"] = f"Timeout de {timeout} s"
            if exc.stdout:
                data = exc.stdout if isinstance(exc.stdout, bytes) else exc.stdout.encode()
                (out_dir / f"{label}.stdout.log").write_bytes(data)
            if exc.stderr:
                data = exc.stderr if isinstance(exc.stderr, bytes) else exc.stderr.encode()
                (out_dir / f"{label}.stderr.log").write_bytes(data)
        except OSError as exc:
            result["status"] = "error"
            result["error"] = str(exc)
    (out_dir / f"{label}.result.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8",
    )
    return result


def common_verilator_args(d: Design) -> list[str]:
    args = ["--top-module", d.top]
    for inc in d.includes:
        args.append("+incdir+" + str(inc))
    for define in d.defines:
        args.append("+define+" + define)
    args.extend(str(f) for f in d.sources)
    return args


def common_slang_args(d: Design) -> list[str]:
    args = ["--top", d.top]
    for inc in d.includes:
        args.append("-I" + str(inc))
    for define in d.defines:
        args.append("-D" + define)
    args.extend(str(f) for f in d.sources)
    return args


def analyze(d: Design, out: Path, timeout: int) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    ast_path = out / "elaborated_ast.json"
    summary_path = out / "design_summary.json"
    # Ne jamais réutiliser par erreur les artefacts d'une précédente exécution.
    ast_path.unlink(missing_ok=True)
    summary_path.unlink(missing_ok=True)
    # Le JSON des instances répétées peut utiliser des références de cache au lieu
    # de réémettre le corps. Notre extracteur v0.2 exige encore un corps complet.
    # Désactiver le cache pour garantir une hiérarchie lisible en attendant
    # un indexeur compatible avec les références / le backend pyslang.
    cmd = [
        "slang", "--disable-instance-caching",
        "--ast-json", str(ast_path), "--ast-json-source-info",
        *common_slang_args(d),
    ]
    result = run_command(cmd, "analyze", out, timeout)
    if result["status"] == "passed":
        try:
            raw = read_ast(ast_path)
            summary = summarize_ast(raw, expected_top=d.top)
            summary["top"] = d.top
            summary["source_fingerprint"] = fingerprint(d)
            summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
            result["summary"] = str(summary_path)
        except AnalysisBudgetError as exc:
            result.update(status="failed", error=str(exc), analysis_budget_exceeded=exc.details)
        except (ValueError, OSError, TypeError) as exc:
            result["status"] = "failed"
            result["error"] = f"AST JSON inexploitable : {exc}"
        # run_command écrit un premier rapport ; le mettre à jour après post-traitement.
        (out / "analyze.result.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return result


def lint(d: Design, out: Path, timeout: int) -> dict:
    cmd = ["verilator", "--lint-only", "-Wall", "-Wno-fatal", *common_verilator_args(d)]
    return run_command(cmd, "lint", out, timeout)


def _quote_yosys(text: str) -> str:
    if any(ch in text for ch in '\n\r";'):
        raise ValueError("Chemin ou option incompatible avec Yosys")
    return f'"{text}"'


def synth(d: Design, out: Path, timeout: int) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    options = [
        "-sv",
        *["-I" + _quote_yosys(str(inc)) for inc in d.includes],
        *["-D" + define for define in d.defines],
    ]
    commands = [
        "read_verilog " + " ".join(options + [_quote_yosys(str(src)) for src in d.sources]),
        f"hierarchy -check -top {d.top}",
        "proc",
        "opt",
        f"synth -top {d.top}",
        "write_json " + _quote_yosys(str(out / "netlist.json")),
    ]
    script_path = out / "synthesis.ys"
    script_path.write_text("\n".join(commands) + "\n", encoding="utf-8")
    result = run_command(["yosys", "-s", str(script_path)], "synth", out, timeout)
    if result["status"] == "passed":
        try:
            raw = json.loads((out / "netlist.json").read_text(encoding="utf-8"))
            selected = raw.get("modules", {}).get(d.top, {})
            if not selected:
                raise ValueError("top absent de netlist.json")
            cells = selected.get("cells", {})
            by_type: dict[str, int] = {}
            for cell in cells.values():
                typ = cell.get("type", "unknown")
                by_type[typ] = by_type.get(typ, 0) + 1
            result["cell_count"] = len(cells)
            result["cells_by_type"] = dict(sorted(by_type.items()))
            (out / "synth_stats.json").write_text(
                json.dumps({"top": d.top, "cell_count": len(cells), "cells_by_type": by_type}, indent=2),
                encoding="utf-8",
            )
        except (OSError, ValueError, TypeError) as exc:
            result["status"] = "failed"
            result["error"] = f"Impossible de lire la netlist: {exc}"
        (out / "synth.result.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8",
        )
    return result


def index_design(d: Design, out: Path, timeout: int) -> dict:
    """Produire un index local uniquement après une analyse slang réussie."""
    index_path = out / "rtl_index.json"
    index_path.unlink(missing_ok=True)
    result = analyze(d, out, timeout)
    if result["status"] == "passed":
        try:
            ast = read_ast(out / "elaborated_ast.json")
            index = build_index(ast, expected_top=d.top)
            index["source_fingerprint"] = fingerprint(d)
            index["source_fingerprint_scope"] = SOURCE_FINGERPRINT_SCOPE
            index["transitive_includes_verified"] = False
            index["manifest"] = str(d.manifest)
            index["sources"] = [str(x) for x in d.sources]
            index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
            result["index"] = str(index_path)
        except AnalysisBudgetError as exc:
            result.update(status="failed", error=str(exc), analysis_budget_exceeded=exc.details)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            result["status"] = "failed"
            result["error"] = f"Index AST impossible : {exc}"
    (out / "index.result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result


def dependency_design(d: Design, out: Path, timeout: int, *,
                      enable_member_positions: bool = False,
                      enable_member_combinational: bool = False,
                      enable_member_sequential: bool = False) -> dict:
    """Générer index + graphe, uniquement si slang a correctement élaboré le RTL."""
    graph_path = out / "rtl_dependencies.json"
    graph_path.unlink(missing_ok=True)
    result = index_design(d, out, timeout)
    if result["status"] == "passed":
        try:
            ast = read_ast(out / "elaborated_ast.json")
            idx = json.loads((out / "rtl_index.json").read_text(encoding="utf-8"))
            options = {
                "enable_member_positions": enable_member_positions,
                "enable_member_combinational": enable_member_combinational,
                "enable_member_sequential": enable_member_sequential,
            }
            graph = build_dependency_graph(ast, expected_top=d.top, index=idx, **options)
            if any(options.values()):
                from .member_query import member_summary
                result["member_evidence"] = member_summary(graph)
            graph["source_fingerprint"] = fingerprint(d)
            graph["source_fingerprint_scope"] = SOURCE_FINGERPRINT_SCOPE
            graph["transitive_includes_verified"] = False
            graph_path.write_text(json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")
            result["dependencies"] = str(graph_path)
            result["edges"] = graph["counts"]["edges"]
            result["graph_warnings"] = graph["counts"]["warnings"]
            limits = graph["analysis_limits"]
            result["analysis_limits"] = {k: limits[k] for k in (
                "assessment", "truncated_analyzers", "limited_analyzers",
                "coverage_findings_truncated", "design_coverage")}
        except AnalysisBudgetError as exc:
            result.update(status="failed", error=str(exc), analysis_budget_exceeded=exc.details)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            result["status"] = "failed"
            result["error"] = f"Graphe RTL impossible : {exc}"
    (out / "deps.result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result
