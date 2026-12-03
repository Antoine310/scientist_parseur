"""Verify binary packed result and retain field-mapping mutation witnesses."""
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

    def concat(indices):
        return "(concat " + " ".join(f"((_ extract {i} {i}) input)" for i in indices) + ")"

    positions = [0, 3, 4, 7, 12, 11, 17]
    packed = concat(positions)
    weights = [f"(ite (= ((_ extract {src} {src}) input) #b1) (_ bv{1 << dst} 7) (_ bv0 7))"
               for dst, src in enumerate(reversed(positions))]
    oracle = "(bvor " + " ".join(weights) + ")"
    plan = [
        ("packed_order", packed, oracle, "unsat"),
        ("wrong_privilege_order", packed, concat([0, 3, 4, 7, 11, 12, 17]), "sat"),
        ("wrong_write_bit", packed, concat([0, 3, 4, 7, 12, 11, 16]), "sat"),
        ("wrong_interrupt_order", packed, concat([0, 4, 3, 7, 12, 11, 17]), "sat"),
    ]
    try:
        summary["z3_version"] = subprocess.check_output(["z3", "--version"], text=True, timeout=10).strip()
        lines = ["(set-logic QF_BV)", "(set-option :timeout 10000)", "(set-option :produce-models true)",
                 "(declare-fun input () (_ BitVec 32))"]
        for name, actual, oracle, expected in plan:
            lines.extend([f'(echo "QUERY:{name}")', "(push 1)", f"(assert (distinct {actual} {oracle}))", "(check-sat)"])
            if expected == "sat":
                lines.append("(get-value (input))")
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
                assert witness.startswith("((input ") and witness.endswith("))")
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
        print("PR152 Z3", summary["status"], "summary:", path)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    execute(p.parse_args().out)
