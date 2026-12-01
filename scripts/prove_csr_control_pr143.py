"""Three separate local binary models; no RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,f,expected="unsat"):rows.append((name,f,expected))
    def ex(hi,lo,x):return f"((_ extract {hi} {lo}) {x})"
    def bit(i,x):return f"(= {ex(i,i,x)} #b1)"
    def gates(names):
        return "(and "+" ".join(f"(not {bit(3,n)})" for n in names)+")"
    gate=gates(("lo","hi","inh"))
    mask=ex(111,96,"bank")
    terms=[f"(and {bit(j,'event')} {bit(96+j,'bank')})" for j in range(16)]
    reduced="(or "+" ".join(terms)+")"
    ref=f"(and {gate} {reduced})"
    oracle=f"(and {gate} (distinct (bvand event {mask}) #x0000))"
    add("event_model",f"(distinct {ref} {oracle})")
    for n in ("lo","hi","inh"):add("event_blocked_"+n,f"(and {bit(3,n)} {ref})")
    add("event_disjoint",f"(and (= (bvand event {mask}) #x0000) {ref})")
    for i in range(16):
        one=f"(_ bv{1<<i} 16)"
        add(f"event_lane_{i:02d}",f"(and {gate} (= event {one}) (= {mask} {one}) (not {ref}))")
    for n in ("lo","hi","inh"):
        mutant=f"(and {gates(tuple(x for x in ('lo','hi','inh') if x!=n))} {reduced})"
        add("event_omit_"+n,f"(distinct {ref} {mutant})","sat")
    for name,other in (("event_wrong_lane",ex(79,64,"bank")),("event_wrong_half",ex(127,112,"bank"))):
        add(name,f"(distinct {ref} (and {gate} (distinct (bvand event {other}) #x0000)))","sat")
    add("event_drop_last",f"(distinct {ref} (and {gate} (or {' '.join(terms[:-1])})))","sat")
    comparisons=[f"(= addr (_ bv{a} 12))" for a in range(0x323,0x340)]
    match="(or "+" ".join(comparisons)+")"
    dec=f"(and enable {match})"
    spec="(and enable (bvuge addr #x323) (bvule addr #x33f))"
    add("decode_range",f"(distinct {dec} {spec})")
    add("decode_disabled",f"(and (not enable) {dec})")
    add("decode_outside",f"(and (or (bvult addr #x323) (bvugt addr #x33f)) {dec})")
    add("decode_drop_last",f"(distinct {dec} (and enable (or {' '.join(comparisons[:-1])})))","sat")
    add("decode_wrong_low",f"(distinct {dec} (and enable (bvuge addr #x324) (bvule addr #x33f)))","sat")
    add("decode_ignore_enable",f"(distinct {dec} {match})","sat")
    trig="(concat (concat #b00101000000000000001000001000 exec) #b00)"
    trig_spec="(bvadd #x28001040 (bvshl ((_ zero_extend 31) exec) #x00000002))"
    add("trigger_layout",f"(distinct {trig} {trig_spec})")
    add("trigger_constant_fields",f"(distinct (bvand {trig} #xfffffffb) #x28001040)")
    add("trigger_wrong_bit",f"(distinct {trig} (bvadd #x28001040 (bvshl ((_ zero_extend 31) exec) #x00000001)))","sat")
    add("trigger_secure_leak",f"(distinct {trig} (bvor {trig} #x00000008))","sat")
    assert (len(rows),sum(r[2]=="unsat" for r in rows),sum(r[2]=="sat" for r in rows))==(37,26,11)
    return rows

def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "guard_feasibility":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"lo":"(_ BitVec 32)","hi":"(_ BitVec 32)","inh":"(_ BitVec 32)","event":"(_ BitVec 16)","bank":"(_ BitVec 1024)","addr":"(_ BitVec 12)","enable":"Bool","exec":"(_ BitVec 1)"}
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
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),sum(r["result"]=="sat" for r in rows))==(37,26,11)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000];raise
    finally:
        summary.update(query_count=len(rows),sat=sum(r["result"]=="sat" for r in rows),unsat=sum(r["result"]=="unsat" for r in rows))
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR143 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
