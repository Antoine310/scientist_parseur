"""Binary local two-word model and signed/unsigned depth=2 receipt."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,f,expected="unsat"):rows.append((name,f,expected))
    # The parent is signed, positive two; same 32 bits after unsigned conversion.
    cfg="(= depth #x00000002)"
    read="(ite (= sel #b0) ((_ extract 31 0) bank) ((_ extract 63 32) bank))"
    rtl=f"(ite (= depth #x00000000) bypass {read})"
    shift="(bvshl ((_ zero_extend 63) sel) (_ bv5 64))"
    oracle=f"((_ extract 31 0) (bvlshr bank {shift}))"
    def guarded(formula):return f"(and {cfg} {formula})"
    add("depth_representation",guarded("(or (bvslt depth #x00000000) (= depth #x00000000))"))
    add("local_model_equivalence",guarded(f"(distinct {rtl} {oracle})"))
    add("lane_zero",guarded(f"(and (= sel #b0) (distinct {rtl} ((_ extract 31 0) bank)))"))
    add("lane_one",guarded(f"(and (= sel #b1) (distinct {rtl} ((_ extract 63 32) bank)))"))
    add("inactive_bypass",guarded(f"(distinct {rtl} (ite (= depth #x00000000) bypass_alt {read}))"))
    add("reversed_selector",guarded(f"(distinct {rtl} (ite (= sel #b1) ((_ extract 31 0) bank) ((_ extract 63 32) bank)))"),"sat")
    add("forced_lane_zero",guarded(f"(distinct {rtl} ((_ extract 31 0) bank))"),"sat")
    add("forced_bypass",guarded(f"(distinct {rtl} bypass)"),"sat")
    add("shifted_lane_zero",guarded(f"(and (= sel #b0) (distinct {rtl} ((_ extract 32 1) bank)))"),"sat")
    assert (len(rows),sum(r[2]=="unsat" for r in rows),sum(r[2]=="sat" for r in rows))==(9,5,4)
    return rows

def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "guard_feasibility":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"depth":"(_ BitVec 32)","sel":"(_ BitVec 1)","bank":"(_ BitVec 64)","bypass":"(_ BitVec 32)","bypass_alt":"(_ BitVec 32)"}
        lines=["(set-logic QF_BV)","(set-option :timeout 10000)","(set-option :produce-models true)"]
        lines.extend(f"(declare-fun {n} () {t})" for n,t in variables.items())
        for name,formula,expected in planned:
            lines.extend([f'(echo "QUERY:{name}")',"(push 1)",f"(assert {formula})","(check-sat)"])
            if expected=="sat": lines.append("(get-value ("+" ".join(variables)+"))")
            lines.append("(pop 1)")
        smt=run/"models.smt2";smt.write_text("\n".join(lines+["(exit)"])+"\n",encoding="utf-8")
        p=subprocess.run(["z3","-smt2",str(smt)],capture_output=True,text=True,timeout=120)
        (run/"stdout.log").write_text(p.stdout,encoding="utf-8");(run/"stderr.log").write_text(p.stderr,encoding="utf-8")
        blocks=[]
        for line in p.stdout.splitlines():
            if line.startswith("QUERY:"): blocks.append([line[6:]])
            elif line.strip() and blocks: blocks[-1].append(line.strip())
            elif line.strip(): raise AssertionError(("unexpected_solver_output",line))
        assert len(blocks)==len(planned),(len(blocks),len(planned))
        for block,(name,formula,expected) in zip(blocks,planned):
            got=block[1] if len(block)>1 else None
            row={"name":name,"expected":expected,"result":got};rows.append(row)
            assert block[0]==name and got==expected,row
            if expected=="sat":
                witness=" ".join(block[2:]);row["witness"]=witness
                assert witness.startswith("((") and witness.endswith("))") and all("("+v+" " in witness for v in variables),row
            else: assert len(block)==2,block
        assert p.returncode==0 and not p.stderr.strip(),(p.returncode,p.stderr)
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),sum(r["result"]=="sat" for r in rows))==(9,5,4)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000];raise
    finally:
        summary.update(query_count=len(rows),sat=sum(r["result"]=="sat" for r in rows),unsat=sum(r["result"]=="unsat" for r in rows))
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR144 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
