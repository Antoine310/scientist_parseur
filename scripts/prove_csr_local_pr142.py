"""Four independent local SMT-LIB models, binary only; not RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,f,expected="unsat"):rows.append((name,f,expected))
    def ex(hi,lo,x):return f"((_ extract {hi} {lo}) {x})"
    def bv(n,width):return f"(_ bv{n} {width})"
    def cat(parts):
        out=parts[0]
        for p in parts[1:]:out=f"(concat {out} {p})"
        return out
    # ID3: selected configuration FPU=0, ZFINX=0. Seven field bits.
    st=cat([bv(0,14),ex(0,0,"st"),bv(0,4),ex(2,1,"st"),bv(0,3),
            ex(3,3,"st"),bv(0,2),ex(4,4,"st"),ex(5,5,"st"),bv(0,2),ex(6,6,"st")])
    terms=[f"(bvshl ((_ zero_extend 31) {ex(s,s,'st')}) {bv(d,32)})"
           for s,d in ((0,17),(1,11),(2,12),(3,7),(4,4),(5,3),(6,0))]
    spec=terms[0]
    for term in terms[1:]:spec=f"(bvor {spec} {term})"
    add("status_layout",f"(distinct {st} {spec})")
    add("status_zero_fields",f"(distinct (bvand {st} #xfffde766) #x00000000)")
    add("status_wrong_mpp",f"(distinct {st} (bvxor {st} #x00000800))","sat")
    add("status_leaked_fs",f"(distinct {st} (bvor {st} (bvshl ((_ zero_extend 30) fs) {bv(13,32)})))","sat")
    # ID8: 32 lanes; symbolic 12-bit address, only low five bits select.
    idx=ex(4,0,"addr")
    shift=f"(bvadd (bvshl ((_ zero_extend 2043) {idx}) {bv(6,2048)}) {bv(32,2048)})"
    high=ex(31,0,f"(bvlshr bank {shift})")
    for j in range(32):
        add(f"counter_lane_{j:02d}",f"(and (= {idx} {bv(j,5)}) (distinct {high} {ex(64*j+63,64*j+32,'bank')}))")
    low=ex(31,0,f"(bvlshr bank (bvshl ((_ zero_extend 2043) {idx}) {bv(6,2048)}))")
    add("counter_wrong_half",f"(and (= {idx} #b00000) (distinct {high} {low}))","sat")
    add("counter_wrong_lane",f"(and (= {idx} #b00000) (distinct {high} {ex(127,96,'bank')}))","sat")
    # ID16: fixed COREV_PULP=0; inactive enum not a data pair.
    pr="(ite (= pulp #b0) #x00000000 ((_ zero_extend 30) priv))"
    add("privilege_zero",f"(and (= pulp #b0) (distinct {pr} #x00000000))")
    add("privilege_leaked_enum",f"(and (= pulp #b0) (distinct {pr} ((_ zero_extend 30) priv)))","sat")
    # ID321: all 4096 encodings, irrespective of enum membership.
    cast="(ite access ((_ extract 11 0) word) #x000)"
    spec_cast="(bvand ((_ extract 11 0) word) (ite access #xfff #x000))"
    add("cast_equivalence",f"(distinct {cast} {spec_cast})")
    add("cast_zero",f"(and (not access) (distinct {cast} #x000))")
    add("cast_copy",f"(and access (distinct {cast} ((_ extract 11 0) word)))")
    add("cast_wrong_range",f"(distinct {cast} (ite access ((_ extract 12 1) word) #x000))","sat")
    add("cast_ignored_guard",f"(distinct {cast} ((_ extract 11 0) word))","sat")
    assert (len(rows),sum(r[2]=="unsat" for r in rows),sum(r[2]=="sat" for r in rows))==(45,38,7)
    return rows

def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "guard_feasibility":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"st":"(_ BitVec 7)","fs":"(_ BitVec 2)","addr":"(_ BitVec 12)","bank":"(_ BitVec 2048)","pulp":"(_ BitVec 1)","priv":"(_ BitVec 2)","access":"Bool","word":"(_ BitVec 32)"}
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
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),sum(r["result"]=="sat" for r in rows))==(45,38,7)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000];raise
    finally:
        summary.update(query_count=len(rows),sat=sum(r["result"]=="sat" for r in rows),unsat=sum(r["result"]=="unsat" for r in rows))
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR142 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
