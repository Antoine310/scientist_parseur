"""Verify exact signed concatenation coordinates and numeric reconstructions."""
import argparse
from itertools import product
import json
from pathlib import Path
import tempfile

from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS, file_sha
from rtlprep.omitted_signed_concat_candidates import audit_omitted_signed_concats
from scripts.rtl_fixtures import load_lock
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate

ROOT = Path(__file__).resolve().parents[1]
TOP = "omitted_signed_concat_pr151"
FIXTURE = ROOT / "tests" / "fixtures" / f"{TOP}.sv"
MULT = "cv32e40p_core.ex_stage_i.mult_i"
WORDS = (0, 0x7fffffff, 0x80000000, 0xffffffff)


def atom(bit):
    if bit["operator"] == "bit":
        return "bit", bit["signal"], bit["bit"]
    assert bit["operator"] == "and" and bit["bits"] == [0, 0]
    return "and", *bit["signals"]


def evaluate(coords, values):
    result = 0
    for i, (op, a, b) in enumerate(coords):
        value = (values[a] >> b) & 1 if op == "bit" else values[a] & values[b]
        result |= value << i
    return result


def verify(report, owner, mux_site, shift_site, refused, names):
    sites = {r["source"]["line"]: r for r in report["items"]}
    assert set(sites) == {mux_site, shift_site} | refused
    assert report["counts"] == {"sites": 2 + len(refused), "candidates": 2, "refused": len(refused),
                                "mapped_positions": 1154}
    assert all(r["historical_flat_assignment_id"] is None for r in sites.values())
    assert all(sites[i]["reason"] == "unsupported_concat_bit_operator" for i in refused)
    assert not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    mux_target, guard, carry, word, shift_target, amt, enable, hi, lo, mac = [
        f"{owner}.{name}" for name in names]
    mux, shift = (sites[i]["candidate"] for i in (mux_site, shift_site))
    assert (mux["operation"], shift["operation"]) == ("signed_mux", "arithmetic_shift_right")
    assert (mux["target"]["signal"], mux["control"]["signal"]) == (mux_target, guard)
    assert (shift["target"]["signal"], shift["control"]["signal"]) == (shift_target, amt)
    assert mux["target"]["bits_lsb_first"] == list(range(33)) and mux["control"]["bits_lsb_first"] == [0]
    assert shift["target"]["bits_lsb_first"] == list(range(34)) and shift["control"]["bits_lsb_first"] == list(range(5))
    false, true = [[atom(x) for x in mux[k]] for k in ("false_bits", "true_bits")]
    lower = [("bit", word, i) for i in range(32)]
    assert false == lower + [("bit", word, 31)] and true == lower + [("bit", carry, 0)]
    for guard_value, h, word_value in product(range(2), range(2), WORDS):
        observed = evaluate(true if guard_value else false, {carry: h, word: word_value})
        assert observed == word_value + (h if guard_value else word_value // 2**31) * 2**32
    bits = [atom(x) for x in shift["source_bits"]]
    assert bits == [("bit", mac, i) for i in range(32)] + [("and", enable, lo), ("and", enable, hi)]
    assert [choice["amount"] for choice in shift["choices"]] == list(range(32))
    for choice in shift["choices"]:
        amount = choice["amount"]
        ordinals = choice["ordinals"]
        retained = list(range(amount, 34))
        assert ordinals == retained + [33] * amount
        route = [bits[i] for i in ordinals]
        for enabled, top, second, base in product(range(2), range(2), range(2), WORDS):
            reported = evaluate(route, {enable: enabled, hi: top, lo: second, mac: base})
            signed = base + enabled * second * 2**32 - enabled * top * 2**33
            assert reported == (signed // 2**amount) % 2**34


def execute(out, reference=None, reports_root=None):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    if reports_root is not None and reference is None:
        raise ValueError("sibling comparison requires the common reference")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "cases": {}, "sibling_comparison": "not_requested"}

    def case(name, folder, *oracle):
        hashes = {k: file_sha(folder / k) for k in INPUTS}
        ast = read_ast(folder / INPUTS[0])
        index, graph = (json.loads((folder / k).read_text(encoding="utf-8")) for k in INPUTS[1:])
        report, omissions = audit_omitted_signed_concats(ast, index, graph)
        path = run / f"{name}.omitted-signed-concats.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        summary["cases"][name] = {"input_sha256": hashes, "detail_file": path.name,
                                  "detail_sha256": file_sha(path), "counts": report["counts"]}
        verify(report, *oracle)
        if name == "core" and reports_root is not None:
            summaries = list((reports_root / "pr146").glob("run-*/summary.json"))
            assert len(summaries) == 1
            sibling = json.loads(summaries[0].read_text(encoding="utf-8"))
            detail = summaries[0].parent / sibling["detail_file"]
            assert sibling["status"] == "passed" and sibling["input_sha256"] == hashes
            assert file_sha(detail) == sibling["detail_sha256"]
            assert json.loads(detail.read_text(encoding="utf-8")) == omissions
            summary["sibling_comparison"] = "pr146_exact"
        assert hashes == {k: file_sha(folder / k) for k in INPUTS}

    try:
        extract(run / "fixture", TOP, [FIXTURE])
        case("fixture", run / "fixture", TOP, 8, 9, {10},
             ("mux_o", "choose_i", "carry_i", "word_i",
              "shift_o", "amount_i", "sign_enable_i", "msb1_i", "msb0_i", "mac_i"))
        ref = Path(reference) if reference else Path(diagnostics(run / "reference"))
        diag = json.loads(ref.read_text(encoding="utf-8"))
        assert diag["status"] == "passed"
        case("core", Path(diag["core_reference_report"]).parent / "static", MULT, 108, 114, set(),
             ("short_op_c", "mulh_active_o", "mulh_carry_q", "op_c_i",
              "short_result", "short_imm", "short_shift_arith", "short_mac_msb1", "short_mac_msb0", "short_mac"))
        counts, xml = simulate([FIXTURE], TOP, f"rtlprep.sim_tests.{TOP}", run / "simulation")
        summary["simulation"] = counts
        summary["simulation_xml"] = str(xml.relative_to(run))
        assert tuple(counts[k] for k in ("tests", "passed", "failed", "skipped")) == (1, 1, 0, 0)
        summary.update(status="passed", vectors=4096, output_checks=8192, numeric_checks_per_case=1040)
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR151", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    p.add_argument("--reports-root", type=Path)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
