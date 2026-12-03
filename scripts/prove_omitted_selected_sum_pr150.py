"""Verify binary modular sum models and retain counterexamples."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def add(terms):
    a, *rest = terms
    for b in rest:
        a = f"(bvadd {a} {b})"
    return a


def mask_extend(expr, src, dst):
    mask = ((1 << (dst - src)) - 1) << src
    sign = f"(= ((_ extract {src - 1} {src - 1}) {expr}) #b1)"
    return f"(bvor ((_ zero_extend {dst - src}) {expr}) (ite {sign} (_ bv{mask} {dst}) (_ bv0 {dst})))"


def execute(out):
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out.resolve()))
    summary = {"status": "failed", "scope": "defined_binary_local_models",
               "rtl_equivalence": "not_performed", "queries": []}
    chars = ["a0", "a1", "a2", "a3"]
    shorts = ["((_ extract 31 0) b0)", "((_ extract 31 0) b1)", "c"]
    char_terms = [f"((_ sign_extend 14) {x})" for x in chars]
    short_terms = [f"((_ sign_extend 1) {x})" for x in shorts]
    char_model, short_model = add([*char_terms, "c"]), add(short_terms)
    plan = [
        ("char_sum", char_model, add(["c", *(mask_extend(x, 18, 32) for x in chars)]), "unsat"),
        ("short_sum", short_model, add([mask_extend(x, 32, 33) for x in reversed(shorts)]), "unsat"),
        ("missing_char_lane", char_model, add([*char_terms[:3], "c"]), "sat"),
        ("unsigned_accumulator", short_model, add([*short_terms[:2], "((_ zero_extend 1) c)"]), "sat"),
        ("wrong_short_slice", short_model, add(["((_ sign_extend 1) ((_ extract 33 2) b0))",
                                                 *short_terms[1:]]), "sat"),
    ]
    variables = {**{x: 18 for x in chars}, "b0": 34, "b1": 34, "c": 32}
    try:
        summary["z3_version"] = subprocess.check_output(["z3", "--version"], text=True, timeout=10).strip()
        lines = ["(set-logic QF_BV)", "(set-option :timeout 10000)", "(set-option :produce-models true)",
                 *(f"(declare-fun {x} () (_ BitVec {n}))" for x, n in variables.items())]
        for name, actual, oracle, expected in plan:
            lines.extend([f'(echo "QUERY:{name}")', "(push 1)", f"(assert (distinct {actual} {oracle}))", "(check-sat)"])
            if expected == "sat":
                lines.append("(get-value (" + " ".join(variables) + "))")
            lines.append("(pop 1)")
        model = run / "models.smt2"
        model.write_text("\n".join([*lines, "(exit)"]) + "\n", encoding="utf-8")
        proof = subprocess.run(["z3", "-smt2", str(model)], capture_output=True, text=True, timeout=120)
        (run / "stdout.log").write_text(proof.stdout, encoding="utf-8")
        (run / "stderr.log").write_text(proof.stderr, encoding="utf-8")
        assert proof.returncode == 0 and not proof.stderr.strip(), (proof.returncode, proof.stderr)
        blocks = proof.stdout.strip().split("QUERY:")
        assert not blocks[0].strip() and len(blocks) == len(plan) + 1
        for block, (name, _, _, expected) in zip(blocks[1:], plan):
            marker, result, *rest = block.strip().splitlines()
            row = {"name": name, "expected": expected, "result": result}
            summary["queries"].append(row)
            assert marker == name and result == expected, row
            if expected == "sat":
                witness = " ".join(rest)
                assert witness.startswith("((") and all(f"({v} " in witness for v in variables)
                row["witness"] = witness
            else:
                assert not rest, rest
        summary["status"] = "passed"
    except Exception as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("PR150 Z3", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    execute(p.parse_args().out)
