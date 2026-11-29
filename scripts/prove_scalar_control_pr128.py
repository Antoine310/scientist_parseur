"""Z3 binary *local model* queries; not a proof of the original RTL."""
import argparse
import json
from pathlib import Path
import tempfile
from z3 import And, Or, Not, If, Bool, BitVec, BitVecVal, BoolVal, Solver, Xor, sat, unsat, substitute


def execute(out):
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out))
    rows=[]
    summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows}
    def check(name,expr,expected):
        s=Solver()
        s.set(timeout=10000)
        s.add(expr)
        got=s.check()
        row={"name":name,"expected":str(expected),"result":str(got)}
        if got==sat: row["witness"]=str(s.model())
        rows.append(row)
        assert got==expected,row
    def sensitivity(name,formula,var,expected):
        check(name,Xor(formula,substitute(formula,(var,Not(var)))),expected)
    a,b,c,d,x,y=[Bool(n) for n in ("a","b","c","d","x","y")]
    en=Bool("enabled")
    alternatives=[(a,[a]),(And(a,Not(b)),[a,b]),(c,[c]),
                  (And(b,Not(c)),[b,c]),(d,[d]),(Or(And(a,x),And(b,y)),[a,x,b,y])]
    try:
        for j,(alt,variables) in enumerate(alternatives):
            model=If(en,alt,BoolVal(False))
            check(f"mux{j}_inactive_zero",And(Not(en),model),unsat)
            check(f"mux{j}_active_equivalence",And(en,Xor(model,alt)),unsat)
            check(f"mux{j}_select_mutant",Xor(model,If(en,BoolVal(False),alt)),sat)
            for k,v in enumerate(variables):
                changed=substitute(model,(v,Not(v)))
                check(f"mux{j}_inactive_sensitivity_{k}",And(Not(en),Xor(model,changed)),unsat)
                check(f"mux{j}_active_sensitivity_{k}",And(en,Xor(model,changed)),sat)
        pc,val=BitVec("pc",32),BitVec("val",32)
        trigger=And(a,pc==val)
        check("trigger_equivalence",Xor(trigger,And(a,(pc^val)==0)),unsat)
        sensitivity("trigger_enable",trigger,a,sat)
        for name,var in (("pc",pc),("val",val)):
            for i in range(32):
                flipped=substitute(trigger,(var,var^BitVecVal(1<<i,32)))
                check(f"trigger_{name}_{i}",Xor(trigger,flipped),sat)
        check("trigger_mutant",Xor(trigger,And(a,pc!=val)),sat)
        stall=And(b,Or(And(c,y),d))
        check("stall_distributive_equivalence",Xor(stall,Or(And(b,c,y),And(b,d))),unsat)
        for name,var in (("access",b),("enable",c),("latency",y),("busy",d)):
            sensitivity("stall_"+name,stall,var,sat)
        check("stall_mutant",Xor(stall,And(b,Or(And(c,Not(y)),d))),sat)
        summary["status"]="passed"
    finally:
        summary["query_count"]=len(rows)
        summary["sat"]=sum(r["result"]=="sat" for r in rows)
        summary["unsat"]=sum(r["result"]=="unsat" for r in rows)
        path=run/"summary.json"
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR128 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
