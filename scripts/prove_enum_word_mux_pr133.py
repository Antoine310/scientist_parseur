"""Independent SMT-LIB enum word mux binary local models; no original-RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,a,b,result="unsat"):
        rows.append((name,f"(distinct {a} {b})",result))
    zero="(_ bv0 32)"
    abs_test="(= opcode (_ bv20 7))"
    round_test="(or (= opcode (_ bv28 7)) (= opcode (_ bv29 7)) (= opcode (_ bv30 7)) (= opcode (_ bv31 7)))"
    bins_test="(= opcode (_ bv42 7))"
    mul_test="(= mulop (_ bv3 3))"
    mix="(concat ((_ extract 15 0) b) ((_ extract 31 16) a))"
    mix_spec="(bvor (bvshl b (_ bv16 32)) (bvlshr a (_ bv16 32)))"
    nested=f"(ite {abs_test} neg (ite sub {mix} a))"
    nested_spec=f"(bvor (ite {abs_test} neg {zero}) (ite (and (not {abs_test}) sub) {mix_spec} {zero}) (ite (and (not {abs_test}) (not sub)) a {zero}))"
    rnd=f"(ite {round_test} (concat #b0 ((_ extract 31 1) m)) {zero})"
    rnd_spec=f"(ite (= ((_ extract 6 2) opcode) (_ bv7 5)) (bvlshr m (_ bv1 32)) {zero})"
    rep="((_ repeat 32) sign)"
    bins=f"(ite {bins_test} c {rep})"
    bins_spec=f"(ite {bins_test} c (bvneg ((_ zero_extend 31) sign)))"
    short=f"(ite {mul_test} (concat #b0 ((_ extract 31 1) sh)) {zero})"
    short_spec=f"(ite {mul_test} (bvlshr sh (_ bv1 32)) {zero})"
    for name,a_,b_ in (("nested",nested,nested_spec),("round",rnd,rnd_spec),("bins",bins,bins_spec),("short",short,short_spec)):
        add(name+"_equivalence",a_,b_)
    add("nested_mutant_half_swap",nested,f"(ite {abs_test} neg (ite sub (concat ((_ extract 31 16) a) ((_ extract 15 0) b)) a))","sat")
    add("round_mutant_missing_opcode",rnd,f"(ite (or (= opcode (_ bv28 7)) (= opcode (_ bv29 7)) (= opcode (_ bv30 7))) (bvlshr m (_ bv1 32)) {zero})","sat")
    add("bins_mutant_zero_extend",bins,f"(ite {bins_test} c ((_ zero_extend 31) sign))","sat")
    add("short_mutant_keep_lsb",short,f"(ite {mul_test} sh {zero})","sat")
    rows.extend([
        ("nested_abs_masks_sub",f"(and {abs_test} (distinct {nested} neg))","unsat"),
        ("round_inactive_zero",f"(and (not {round_test}) (distinct {rnd} {zero}))","unsat"),
        ("bins_selected_masks_sign",f"(and {bins_test} (distinct {bins} c))","unsat"),
        ("short_inactive_zero",f"(and (not {mul_test}) (distinct {short} {zero}))","unsat")])
    assert (len(rows),sum(r[2]=="unsat" for r in rows),sum(r[2]=="sat" for r in rows))==(12,8,4)
    return rows


def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "enum_reachability":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"opcode":"(_ BitVec 7)","mulop":"(_ BitVec 3)","sub":"Bool",
                   "sign":"(_ BitVec 1)",**{n:"(_ BitVec 32)" for n in ("a","b","neg","c","m","sh")}}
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
        print("PR133 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
