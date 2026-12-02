"""Verify binary cast coordinate models and detect extension/lane mutants."""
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
    selected = "((_ extract 33 17) bank)"
    field = "((_ extract 4 0) word)"
    signed_model = f"((_ sign_extend 15) {selected})"
    unsigned_model = f"((_ zero_extend 27) {field})"
    sign_mask = "(ite (= ((_ extract 33 33) bank) #b1) #xfffe0000 #x00000000)"
    signed_oracle = f"(bvor {sign_mask} ((_ zero_extend 15) {selected}))"
    plan = [
        ("unsigned_mask", unsigned_model, "(bvand word #x0000001f)", "unsat"),
        ("signed_mask", signed_model, signed_oracle, "unsat"),
        ("wrong_unsigned_fill", unsigned_model, f"((_ sign_extend 27) {field})", "sat"),
        ("wrong_signed_lane", signed_model, "((_ sign_extend 15) ((_ extract 16 0) bank))", "sat"),
        ("wrong_signed_fill", signed_model, f"((_ zero_extend 15) {selected})", "sat"),
    ]
    try:
        summary["z3_version"] = subprocess.check_output(["z3", "--version"], text=True, timeout=10).strip()
        lines = ["(set-logic QF_BV)", "(set-option :timeout 10000)", "(set-option :produce-models true)",
                 "(declare-fun bank () (_ BitVec 34))", "(declare-fun word () (_ BitVec 32))"]
        for name, actual, oracle, expected in plan:
            lines.extend([f'(echo "QUERY:{name}")', "(push 1)", f"(assert (distinct {actual} {oracle}))", "(check-sat)"])
            if expected == "sat":
                lines.append("(get-value (bank word))")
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
                assert witness.startswith("((") and "(bank " in witness and "(word " in witness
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
        print("PR148 Z3", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    execute(p.parse_args().out)
