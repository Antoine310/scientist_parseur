"""Independent SMT-LIB declaration-bound high composition binary local models; no original-RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,a,b,result="unsat"):
        rows.append((name,f"(distinct {a} {b})",result))
    z="(_ bv0 32)"
    pm="(and load (not (and op0 (xor sa sb))))"
    pm_spec="(and load (or (not op0) (= sa sb)))"
    ri="(ite load (and (or (not zero) op1) op0 (xor sa sb)) prev)"
    ri_spec="(or (and (not load) prev) (and load (or op1 (not zero)) op0 (distinct sa sb)))"
    bm="(ite load b (concat inv ((_ extract 31 1) br)))"
    bm_spec="(ite load b (bvor (bvshl ((_ zero_extend 31) inv) (_ bv31 32)) (bvlshr br (_ bv1 32))))"
    rr=f"(ite load {z} (ite en (concat cmp ((_ extract 31 1) rp)) rp))"
    rr_spec=f"(bvor (ite (and (not load) en) (bvor (bvshl ((_ zero_extend 31) cmp) (_ bv31 32)) (bvlshr rp (_ bv1 32))) {z}) (ite (and (not load) (not en)) rp {z}))"
    for name,a,b_ in (("pm",pm,pm_spec),("ri",ri,ri_spec),("bm",bm,bm_spec),("rr",rr,rr_spec)):
        add(name+"_equivalence",a,b_)
    add("pm_mutant_xor_to_and",pm,"(and load (not (and op0 (and sa sb))))","sat")
    add("ri_mutant_drop_zero_guard",ri,"(ite load (and op0 (xor sa sb)) prev)","sat")
    add("bm_mutant_wrong_slice",bm,"(ite load b (concat inv ((_ extract 30 0) br)))","sat")
    add("rr_mutant_wrong_priority",rr,f"(ite en (concat cmp ((_ extract 31 1) rp)) (ite load {z} rp))","sat")
    rows.extend([
        ("pm_load_disabled",f"(and (not load) {pm})","unsat"),
        ("ri_previous_when_not_loading",f"(and (not load) (distinct {ri} prev))","unsat"),
        ("bm_load_masks_shift",f"(and load (distinct {bm} b))","unsat"),
        ("rr_load_masks_enable",f"(and load (distinct {rr} {z}))","unsat")])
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
        variables={**{n:"Bool" for n in ("load","op0","op1","zero","sa","sb","prev","en")},
                   "inv":"(_ BitVec 1)","cmp":"(_ BitVec 1)",
                   **{n:"(_ BitVec 32)" for n in ("b","br","rp")}}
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
        print("PR134 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
