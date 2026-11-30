"""Independent SMT-LIB packed two-bank read binary local models; no original-RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    rows=[]
    def add(name,formula,expected="unsat"):rows.append((name,formula,expected))
    guard="(= ((_ extract 5 5) addr) #b1)"
    def read(bank,lane):
        shift=f"(bvshl ((_ zero_extend 1019) {lane}) (_ bv5 1024))"
        return f"((_ extract 31 0) (bvlshr {bank} {shift}))"
    lane="((_ extract 4 0) addr)"
    expr=f"(ite {guard} {read('fp',lane)} {read('mem',lane)})"
    for a in range(64):
        bank="fp" if a>=32 else "mem"
        start=32*(a%32)
        spec=f"((_ extract {start+31} {start}) {bank})"
        add(f"address_{a:02d}",f"(and (= addr (_ bv{a} 6)) (distinct {expr} {spec}))")
    # Concrete address constraints make all four counterexamples easy to
    # reproduce from the archived symbolic bank words.
    for name,address,mutant in [
        ("swap_banks",32,f"(ite {guard} {read('mem',lane)} {read('fp',lane)})"),
        ("wrong_lane_bit",1,f"(ite {guard} {read('fp',f'(bvxor {lane} (_ bv1 5))')} {read('mem',f'(bvxor {lane} (_ bv1 5))')})"),
        ("ignore_bank_guard",63,read("mem",lane)),
        ("wrong_inner_bit",31,f"((_ rotate_right 1) {expr})")]:
        add(name,f"(and (= addr (_ bv{address} 6)) (distinct {expr} {mutant}))","sat")
    assert len(rows)==68 and sum(r[2]=="sat" for r in rows)==4
    return rows


def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "guard_feasibility":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"addr":"(_ BitVec 6)","mem":"(_ BitVec 1024)","fp":"(_ BitVec 1024)"}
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
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),sum(r["result"]=="sat" for r in rows))==(68,64,4)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000];raise
    finally:
        summary.update(query_count=len(rows),sat=sum(r["result"]=="sat" for r in rows),unsat=sum(r["result"]=="unsat" for r in rows))
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR137 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
