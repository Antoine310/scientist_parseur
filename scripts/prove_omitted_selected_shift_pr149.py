"""Verify binary shift/truncation models and retain mutation witnesses."""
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
    field = "((_ extract 31 15) word)"
    sign = "(= ((_ extract 31 31) word) #b1)"
    plan = []
    for k in range(4):
        amt = f"(_ bv{k} 17)"
        model = f"((_ extract 15 0) (bvashr {field} {amt}))"
        fill = ((1 << k) - 1) << (17 - k)
        logical = f"(bvlshr {field} {amt})"
        oracle = f"((_ extract 15 0) (bvor {logical} (ite {sign} (_ bv{fill} 17) (_ bv0 17))))"
        plan.append((f"amount_{k}", model, oracle, "unsat"))
    plan.extend([
        ("wrong_unsigned_shift", plan[2][1], f"((_ extract 15 0) (bvlshr {field} (_ bv2 17)))", "sat"),
        ("wrong_amount", plan[1][1], plan[2][1], "sat"),
        ("wrong_slice", plan[1][1], "((_ extract 15 0) (bvashr ((_ extract 30 14) word) (_ bv1 17)))", "sat"),
    ])
    try:
        summary["z3_version"] = subprocess.check_output(["z3", "--version"], text=True, timeout=10).strip()
        lines = ["(set-logic QF_BV)", "(set-option :timeout 10000)", "(set-option :produce-models true)",
                 "(declare-fun word () (_ BitVec 33))"]
        for name, actual, oracle, expected in plan:
            lines.extend([f'(echo "QUERY:{name}")', "(push 1)", f"(assert (distinct {actual} {oracle}))", "(check-sat)"])
            if expected == "sat":
                lines.append("(get-value (word))")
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
                assert witness.startswith("((word ") and witness.endswith("))")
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
        print("PR149 Z3", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    execute(p.parse_args().out)
