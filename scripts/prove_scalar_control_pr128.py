"""Z3 CLI, binary local model queries; not a proof of the original RTL.

Retain SMT-LIB input, solver output, stderr, verdicts and SAT witnesses.
No Python z3 package is required, consistent with PR96--125.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def expr(op, *args):
    return "(" + " ".join((op, *args)) + ")"


def neg(x):
    return expr("not", x)


def different(a, b):
    return expr("xor", a, b)


def conj(*a):
    return expr("and", *a)


def disj(*a):
    return expr("or", *a)


def mux(en, a, b="false"):
    return expr("ite", en, a, b)


def queries():
    rows = []
    def add(name, formula, expected):
        rows.append((name, formula, expected))
    def sensitivity(name, model, args, k, expected="sat"):
        changed = list(args)
        changed[k] = neg(changed[k])
        add(name, different(model(*args), model(*changed)), expected)

    en = "enabled"
    alternatives = [
        (lambda a: a, ["a"]),
        (lambda a,b: conj(a,neg(b)), ["a","b"]),
        (lambda c: c, ["c"]),
        (lambda b,c: conj(b,neg(c)), ["b","c"]),
        (lambda d: d, ["d"]),
        (lambda a,x,b,y: disj(conj(a,x),conj(b,y)), ["a","x","b","y"]),
    ]
    for j,(alt,variables) in enumerate(alternatives):
        value = alt(*variables)
        model = mux(en,value)
        add(f"mux{j}_inactive_zero",conj(neg(en),model),"unsat")
        add(f"mux{j}_active_equivalence",conj(en,different(model,value)),"unsat")
        add(f"mux{j}_select_mutant",different(model,mux(en,"false",value)),"sat")
        for k,v in enumerate(variables):
            changed = list(variables)
            changed[k] = neg(v)
            delta = different(model,mux(en,alt(*changed)))
            add(f"mux{j}_inactive_sensitivity_{k}",conj(neg(en),delta),"unsat")
            add(f"mux{j}_active_sensitivity_{k}",conj(en,delta),"sat")
    def trigger(a,p,v):
        return conj(a,expr("=",p,v))
    t = trigger("a","pc","val")
    add("trigger_equivalence",different(t,conj("a",expr("=",expr("bvxor","pc","val"),"(_ bv0 32)"))),"unsat")
    add("trigger_enable",different(t,trigger(neg("a"),"pc","val")),"sat")
    for name,k in (("pc",0),("val",1)):
        for i in range(32):
            changed=["pc","val"]
            changed[k]=expr("bvxor",name,f"(_ bv{1<<i} 32)")
            add(f"trigger_{name}_{i}",different(t,trigger("a",*changed)),"sat")
    add("trigger_mutant",different(t,conj("a",expr("distinct","pc","val"))),"sat")
    def stall(b,c,y,d):
        return conj(b,disj(conj(c,y),d))
    s=stall("b","c","y","d")
    add("stall_distributive_equivalence",different(s,disj(conj("b","c","y"),conj("b","d"))),"unsat")
    for k,name in enumerate(("access","enable","latency","busy")):
        sensitivity("stall_"+name,stall,["b","c","y","d"],k)
    add("stall_mutant",different(s,stall("b","c",neg("y"),"d")),"sat")
    assert (len(rows),sum(r[2]=="unsat" for r in rows),sum(r[2]=="sat" for r in rows))==(113,25,88)
    return rows


def execute(out):
    out=out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out))
    path=run/"summary.json"
    rows=[]
    summary={"status":"failed","scope":"defined_binary_local_models_not_RTL","queries":rows}
    try:
        summary["z3_version"]=subprocess.check_output(["z3","--version"],text=True,timeout=10).strip()
        planned=queries()
        variables=("a","b","c","d","x","y","enabled","pc","val")
        lines=["(set-logic QF_BV)","(set-option :timeout 10000)","(set-option :produce-models true)"]
        lines.extend(f"(declare-fun {v} () Bool)" for v in variables[:-2])
        lines.extend(f"(declare-fun {v} () (_ BitVec 32))" for v in variables[-2:])
        for name,formula,expected in planned:
            lines.extend([f'(echo "QUERY:{name}")',"(push 1)",f"(assert {formula})","(check-sat)"])
            if expected=="sat":
                lines.append("(get-value ("+" ".join(variables)+"))")
            lines.append("(pop 1)")
        smt=run/"models.smt2"
        smt.write_text("\n".join(lines+["(exit)"])+"\n",encoding="utf-8")
        p=subprocess.run(["z3","-smt2",str(smt)],capture_output=True,text=True,timeout=120)
        (run/"stdout.log").write_text(p.stdout,encoding="utf-8")
        (run/"stderr.log").write_text(p.stderr,encoding="utf-8")
        blocks=[]
        for line in p.stdout.splitlines():
            if line.startswith("QUERY:"):
                blocks.append([line[6:]])
            elif blocks:
                if line.strip():
                    blocks[-1].append(line.strip())
            elif line.strip():
                raise AssertionError(("unexpected_solver_output",line))
        assert len(blocks)==len(planned),(len(blocks),len(planned))
        for block,(name,formula,expected) in zip(blocks,planned):
            got=block[1] if len(block)>1 else None
            row={"name":name,"expected":expected,"result":got}
            rows.append(row)
            assert block[0]==name and got==expected,row
            if expected=="sat":
                witness=" ".join(block[2:])
                row["witness"]=witness
                assert witness.startswith("((") and witness.endswith("))") and all(
                    "("+v+" " in witness for v in variables),row
            else:
                assert len(block)==2,block
        assert p.returncode==0 and not p.stderr.strip(),(p.returncode,p.stderr)
        assert (len(rows),sum(r["result"]=="unsat" for r in rows),
                sum(r["result"]=="sat" for r in rows))==(113,25,88)
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:2000]
        raise
    finally:
        summary["query_count"]=len(rows)
        summary["sat"]=sum(r["result"]=="sat" for r in rows)
        summary["unsat"]=sum(r["result"]=="unsat" for r in rows)
        path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print("PR128 Z3",summary["status"],"queries",len(rows),"summary:",path)
    return path


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    execute(p.parse_args().out)
