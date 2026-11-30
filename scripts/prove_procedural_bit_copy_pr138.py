"""Independent SMT-LIB procedural fixed bit copy and fixture-only binary models; no original-RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,formula,expected="unsat"):rows.append((name,formula,expected))
    bit="(= ((_ extract 14 14) word) #b1)"
    oracle="(= (bvand (bvlshr word (_ bv14 32)) (_ bv1 32)) (_ bv1 32))"
    sc=f"(and en (or (= mode #b000) (= mode #b001)) {bit})"
    fp=f"(or override (and en (or (= mode #b010) (= mode #b011)) {bit}))"
    # Local projection and fixture-only behavior, not decoder equivalence.
    add("local_projection",f"(distinct {bit} {oracle})")
    add("other_bits_irrelevant",f"(and (= (bvand word (_ bv16384 32)) (bvand other (_ bv16384 32))) (distinct {bit} (= ((_ extract 14 14) other) #b1)))")
    add("fixture_override",f"(and override (not {fp}))")
    add("fixture_disabled_scalar",f"(and (not en) {sc})")
    for name,x,y in [
        ("wrong_bit",bit,"(= ((_ extract 13 13) word) #b1)"),
        ("fixture_drop_enable",sc,f"(and (or (= mode #b000) (= mode #b001)) {bit})"),
        ("fixture_wrong_mode",sc,f"(and en (or (= mode #b000) (= mode #b010)) {bit})"),
        ("fixture_wrong_priority",fp,f"(ite (and en (or (= mode #b010) (= mode #b011))) {bit} override)")]:
        add(name,f"(distinct {x} {y})","sat")
    assert len(rows)==8 and sum(r[2]=="sat" for r in rows)==4
    return rows


def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "guard_feasibility":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"mode":"(_ BitVec 3)","en":"Bool","override":"Bool","word":"(_ BitVec 32)","other":"(_ BitVec 32)"}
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
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),sum(r["result"]=="sat" for r in rows))==(8,4,4)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000];raise
    finally:
        summary.update(query_count=len(rows),sat=sum(r["result"]=="sat" for r in rows),unsat=sum(r["result"]=="unsat" for r in rows))
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR138 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
