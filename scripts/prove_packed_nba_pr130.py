"""Independent SMT-LIB binary local models; no original-RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,formula,expected): rows.append((name,formula,expected))
    def diff(a,b): return f"(distinct {a} {b})"
    def transition(old="old",a="a",b="b",rst="rst",ea="ea",eb="eb"):
        return f"(ite {rst} (ite {eb} {b} (ite {ea} {a} {old})) #x00000000)"
    q=transition()
    # Independent disjoint masks rather than nested selection.
    spec="(bvor (ite (and rst eb) b #x00000000) (ite (and rst (not eb) ea) a #x00000000) (ite (and rst (not ea) (not eb)) old #x00000000))"
    add("priority_equivalence",diff(q,spec),"unsat")
    add("reset",f"(and (not rst) {diff(q,'#x00000000')})","unsat")
    add("hold",f"(and rst (not ea) (not eb) {diff(q,'old')})","unsat")
    add("b_wins",f"(and rst eb {diff(q,'b')})","unsat")
    add("a_wins",f"(and rst ea (not eb) {diff(q,'a')})","unsat")
    add("b_sampled",f"(and rst eb {diff(q,transition(b='(bvxor b #x00000001)'))})","sat")
    add("a_sampled",f"(and rst ea (not eb) {diff(q,transition(a='(bvxor a #x00000001)'))})","sat")
    add("hold_sampled",f"(and rst (not ea) (not eb) {diff(q,transition(old='(bvxor old #x00000001)'))})","sat")
    add("reverse_priority_mutant",f"(and rst ea eb {diff(q,'(ite rst (ite ea a (ite eb b old)) #x00000000)')})","sat")
    add("missing_hold_mutant",f"(and rst (not ea) (not eb) {diff(q,'#x00000000')})","sat")
    two=transition(old=q,rst="true",ea="false",eb="false")
    add("write_then_hold",diff(two,q),"unsat")
    add("overwritten_a_irrelevant",f"(and rst ea eb {diff(q,transition(a='(bvxor a #xffffffff)'))})","unsat")
    assert (len(rows),sum(r[2]=="unsat" for r in rows),sum(r[2]=="sat" for r in rows))==(12,7,5)
    return rows


def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "global_writer_completeness":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"rst":"Bool","ea":"Bool","eb":"Bool","old":"(_ BitVec 32)","a":"(_ BitVec 32)","b":"(_ BitVec 32)"}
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
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),sum(r["result"]=="sat" for r in rows))==(12,7,5)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000];raise
    finally:
        summary.update(query_count=len(rows),sat=sum(r["result"]=="sat" for r in rows),unsat=sum(r["result"]=="unsat" for r in rows))
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR130 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
