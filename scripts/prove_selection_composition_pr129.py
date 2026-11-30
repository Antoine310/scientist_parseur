"""Independent SMT-LIB binary local models; no original-RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def extract(word, hi, lo):
    return f"((_ extract {hi} {lo}) {word})"


def flip(word, bit, width):
    return f"(bvxor {word} (_ bv{1<<bit} {width}))"


def queries():
    rows=[]
    def add(name,formula,expected): rows.append((name,formula,expected))
    def gated(data="data",sel="sel",gate="gate"):
        return f"(and {gate} (= {extract(f'(bvlshr {data} ((_ zero_extend 27) {sel}))',0,0)} #b1))"
    def diff(a,b): return f"(distinct {a} {b})"
    original=gated()
    choices=" ".join(f"(and (= sel (_ bv{i} 5)) (= {extract('data',i,i)} #b1))" for i in range(32))
    add("dynamic_mux_equivalence",diff(original,f"(and gate (or {choices}))"),"unsat")
    add("dynamic_gate_off",f"(and (not gate) {original})","unsat")
    for i in range(32):
        changed=gated(data=flip("data",i,32))
        add(f"dynamic_selected_{i}",f"(and (= sel (_ bv{i} 5)) {diff(original,changed)})","sat")
        add(f"dynamic_unselected_{i}",f"(and (distinct sel (_ bv{i} 5)) {diff(original,changed)})","unsat")
    for i in range(5):
        add(f"dynamic_selector_{i}",diff(original,gated(sel=flip("sel",i,5))),"sat")
    add("dynamic_gate_sensitivity",diff(original,gated(gate="(not gate)")),"sat")
    for lane in (0,31):
        lo=5*lane;hi=lo+4
        expr=extract("words",hi,lo)
        spec=extract(f"(bvlshr words (_ bv{lo} 160))",4,0)
        add(f"packed_{lane}_equivalence",diff(expr,spec),"unsat")
        for i in range(160):
            add(f"packed_{lane}_bit_{i}",diff(expr,extract(flip("words",i,160),hi,lo)),
                "sat" if lo<=i<=hi else "unsat")
    for name,width in (("opcode",7),("priv",2)):
        expr=extract(name,0,0)
        add(f"{name}_mask_equivalence",diff(expr,extract(f"(bvand {name} (_ bv1 {width}))",0,0)),"unsat")
        for i in range(width):
            add(f"{name}_bit_{i}",diff(expr,extract(flip(name,i,width),0,0)),"sat" if i==0 else "unsat")
        add(f"{name}_wrong_bit_mutant",diff(expr,extract(name,1,1)),"sat")
    assert (len(rows),sum(r[2]=="unsat" for r in rows),sum(r[2]=="sat" for r in rows))==(407,355,52)
    return rows


def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "enum_reachability":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"gate":"Bool","data":"(_ BitVec 32)","sel":"(_ BitVec 5)",
                   "words":"(_ BitVec 160)","opcode":"(_ BitVec 7)","priv":"(_ BitVec 2)"}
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
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),sum(r["result"]=="sat" for r in rows))==(407,355,52)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000];raise
    finally:
        summary.update(query_count=len(rows),sat=sum(r["result"]=="sat" for r in rows),unsat=sum(r["result"]=="unsat" for r in rows))
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR129 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
