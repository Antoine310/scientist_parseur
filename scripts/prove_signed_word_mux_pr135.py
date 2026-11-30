"""Independent SMT-LIB signed word mux binary local models; no original-RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,formula,expected="unsat"): rows.append((name,formula,expected))
    sel="(= op (_ bv38 7))"
    sign="(bvand en ((_ extract 31 31) word))"
    upper=f"((_ repeat 32) {sign})"
    expr=f"(ite {sel} (concat word word) (concat {upper} word))"
    mask="(_ bv4294967295 64)"
    ext="((_ zero_extend 32) word)"
    spec=f"(bvor {ext} (bvshl (ite {sel} {ext} (ite (and (= en #b1) (bvslt word (_ bv0 32))) {mask} (_ bv0 64))) (_ bv32 64)))"
    add("model_equivalence",f"(distinct {expr} {spec})")
    add("lower_copy",f"(distinct ((_ extract 31 0) {expr}) word)")
    add("rotate_upper_copy",f"(and {sel} (distinct ((_ extract 63 32) {expr}) word))")
    add("nonrotate_gate_off",f"(and (not {sel}) (= en #b0) (distinct ((_ extract 63 32) {expr}) (_ bv0 32)))")
    add("nonrotate_positive",f"(and (not {sel}) (= ((_ extract 31 31) word) #b0) (distinct ((_ extract 63 32) {expr}) (_ bv0 32)))")
    add("nonrotate_negative",f"(and (not {sel}) (= en #b1) (= ((_ extract 31 31) word) #b1) (distinct ((_ extract 63 32) {expr}) (_ bv4294967295 32)))")
    add("rotate_gate_irrelevant",f"(and {sel} (distinct {expr} (ite {sel} (concat word word) (concat ((_ repeat 32) (bvand (bvnot en) ((_ extract 31 31) word))) word))))")
    add("nonrotate_upper_uniform",f"(and (not {sel}) (distinct ((_ extract 63 63) {expr}) ((_ extract 32 32) {expr})))")
    for name,mutant in [
        ("wrong_opcode",f"(ite (= op (_ bv39 7)) (concat word word) (concat {upper} word))"),
        ("wrong_sign_bit",f"(ite {sel} (concat word word) (concat ((_ repeat 32) (bvand en ((_ extract 30 30) word))) word))"),
        ("gate_ignored",f"(ite {sel} (concat word word) (concat ((_ repeat 32) ((_ extract 31 31) word)) word))"),
        ("rotate_upper_zero",f"(ite {sel} (concat (_ bv0 32) word) (concat {upper} word))")]:
        add(name,f"(distinct {expr} {mutant})","sat")
    assert (len(rows),sum(r[2]=="unsat" for r in rows),sum(r[2]=="sat" for r in rows))==(12,8,4)
    return rows


def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "guard_feasibility":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"op":"(_ BitVec 7)","en":"(_ BitVec 1)","word":"(_ BitVec 32)"}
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
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),sum(r["result"]=="sat" for r in rows))==(12,8,4)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000];raise
    finally:
        summary.update(query_count=len(rows),sat=sum(r["result"]=="sat" for r in rows),unsat=sum(r["result"]=="unsat" for r in rows))
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR135 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
