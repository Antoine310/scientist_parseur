"""Verify binary signed mux/shift models with complementary constructions."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def execute(out):
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out.resolve()))
    summary = {"status": "failed", "scope": "defined_binary_local_models",
               "rtl_equivalence": "not_performed", "queries": []}
    mux = "(ite choose (concat carry word) ((_ sign_extend 1) word))"
    mux_oracle = "(concat (ite choose carry ((_ extract 31 31) word)) word)"
    field = "(concat (bvand enable hi) (concat (bvand enable lo) word))"
    k = "((_ zero_extend 29) amount)"
    shift = f"(bvashr {field} {k})"
    complement = f"(bvnot (bvlshr (bvnot {field}) {k}))"
    shift_oracle = f"(ite (= (bvand enable hi) #b1) {complement} (bvlshr {field} {k}))"
    plan = [
        ("mux_prefix", mux, mux_oracle, "unsat"),
        ("shift_complement", shift, shift_oracle, "unsat"),
        ("wrong_mux_sign", mux, "(ite choose (concat carry word) ((_ zero_extend 1) word))", "sat"),
        ("wrong_sign_enable", shift, f"(bvashr (concat hi (concat (bvand enable lo) word)) {k})", "sat"),
        ("wrong_logical_shift", shift, f"(bvlshr {field} {k})", "sat"),
    ]
    variables = {"word": "(_ BitVec 32)", "amount": "(_ BitVec 5)", "choose": "Bool",
                 **{x: "(_ BitVec 1)" for x in ("carry", "enable", "hi", "lo")}}
    try:
        summary["z3_version"] = subprocess.check_output(["z3", "--version"], text=True, timeout=10).strip()
        lines = ["(set-logic QF_BV)", "(set-option :timeout 10000)", "(set-option :produce-models true)",
                 *(f"(declare-fun {x} () {sort})" for x, sort in variables.items())]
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
        print("PR151 Z3", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    execute(p.parse_args().out)
