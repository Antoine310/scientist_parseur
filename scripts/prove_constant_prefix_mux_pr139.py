"""Independent binary local cause-mux models; not RTL equivalence."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def queries():
    scalar="(concat #b0 (ite wr #b00111 #b00101))"
    enum="(concat #b0 (ite (= priv #b00) #b01000 #b01011))"
    fixture=f"(ite override #b111111 (ite (= mode #b11) {enum} {scalar}))"
    return [
        ("scalar_local",f"(distinct {scalar} (bvadd #b000101 (ite wr #b000010 #b000000)))","unsat"),
        ("enum_local",f"(distinct {enum} (bvadd #b001000 (ite (= priv #b00) #b000000 #b000011)))","unsat"),
        ("prefix_zero",f"(or (= ((_ extract 5 5) {scalar}) #b1) (= ((_ extract 5 5) {enum}) #b1))","unsat"),
        ("override",f"(and override (distinct {fixture} #b111111))","unsat"),
        ("swapped_scalar",f"(distinct {scalar} (ite wr #b000101 #b000111))","sat"),
        ("wrong_privilege",f"(distinct {enum} (ite (= priv #b11) #b001000 #b001011))","sat"),
        ("wrong_prefix",f"(distinct {scalar} (bvor {scalar} #b100000))","sat"),
        ("dropped_override",f"(distinct {fixture} (ite (= mode #b11) {enum} {scalar}))","sat"),
    ]

def execute(out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    rows=[]; summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows,
                      "guard_feasibility":"not_proven","rtl_equivalence":"not_performed"}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables={"mode":"(_ BitVec 2)","wr":"Bool","priv":"(_ BitVec 2)","override":"Bool"}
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
        print("PR139 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
