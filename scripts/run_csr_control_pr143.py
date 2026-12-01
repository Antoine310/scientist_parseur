"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.csr_control_candidates import audit_csr_control
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="csr_control_pr143"
FIXTURE=ROOT/"tests/fixtures/csr_control_pr143.sv"
from itertools import product
from scripts.run_csr_local_pr142 import ptr,code,enum_codes,package_declarations

EXPECTED={"generated_event_reduce":(184,1434),"enum_write_decode":(313,1352),"trigger_word_concat":(319,1282)}
COUNTS={"generated_event_reduce":(0,0,16,35),"enum_write_decode":(0,0,8192,13),"trigger_word_concat":(1,31,2,0)}

def val(text):
    return code(text) if "'" in str(text) else int(text)

def verify(row,name,ast,graph):
    c=row["candidate"];f=row["family"];owner=row["instance"];n=ptr(ast,row["ast_path"]);r=n["right"]
    assert owner==(TOP+".dut_i" if name=="fixture" else "cv32e40p_core.cs_registers_i") and row["context"]=="continuous"
    assert (c["potential_pairs"],c["local_value_records"],c["truth_rows"],len(c["logic_coordinates"]))==COUNTS[f]
    assert c["family"]==f and c["model_domain"]=="defined_binary_inputs_only" and c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("functional_influence","guard_feasibility","priority","timing","writer_completeness","csr_access_legality"))
    paths=row["ast_path"].split("/")
    prefixes=[("/".join(paths[:i+1]),ptr(ast,"/".join(paths[:i+1]))) for i in range(1,len(paths))]
    instances=[v for _,v in prefixes if isinstance(v,dict) and v.get("kind")=="Instance"]
    direct=instances[-1]["body"]["members"]
    def declaration(expr,members=direct,scope=owner):
        addr,nm=expr["symbol"].split(" ",1)
        matches=[m for m in members if m.get("kind") in ("Variable","Net") and str(m.get("addr"))==addr
                 and m.get("name")==nm and m.get("type")==expr["type"]]
        assert len(matches)==1,(expr,scope)
        return scope+"."+nm
    def parameter(ref,expected,local=False):
        cur=ref;scope=len(instances)-1;seen=set()
        while True:
            addr,nm=cur["symbol"].split(" ",1)
            assert addr not in seen;seen.add(addr)
            members=instances[scope]["body"]["members"]
            found=[p for p in members if p.get("kind")=="Parameter" and str(p.get("addr"))==addr and p.get("name")==nm]
            assert len(found)==1
            p=found[0];assert (p["isPort"],p["isLocal"],p["isBody"])== (not local,local,local)
            assert p["type"]==cur["type"]=="logic signed[31:0]" and val(p["value"])==expected
            if "constant" in cur:assert val(cur["constant"])==expected
            init=p["initializer"]
            if init["kind"]=="NamedValue":
                assert not local;cur=init;scope-=1;assert scope>=0
            else:
                assert init["kind"]=="Conversion" and init["operand"]["kind"]=="IntegerLiteral"
                assert val(init["operand"]["value"])==expected
                break
    def trigger_parameter(ref,expected,receipt):
        # Independent direct declaration checks, exactly two adjacent instances.
        assert len(instances)>=2
        addr,nm=ref["symbol"].split(" ",1)
        child=[p for p in direct if p.get("kind")=="Parameter" and str(p.get("addr"))==addr and p.get("name")==nm]
        assert len(child)==1
        child=child[0]
        assert (child["isPort"],child["isLocal"],child["isBody"])==(True,False,False)
        assert ref["type"]==child["type"]=="logic signed[31:0]" and val(child["value"])==expected
        if "constant" in ref:assert val(ref["constant"])==expected
        init=child["initializer"];assert init["kind"]=="NamedValue" and init["type"]==child["type"]
        pa,pn=init["symbol"].split(" ",1);assert pa!=addr and pn==nm
        terminal=[p for p in instances[-2]["body"]["members"]
                  if p.get("kind")=="Parameter" and str(p.get("addr"))==pa and p.get("name")==pn]
        assert len(terminal)==1
        terminal=terminal[0]
        assert (terminal["isPort"],terminal["isLocal"],terminal["isBody"])==(False,True,True)
        assert terminal["type"]==init["type"] and val(terminal["value"])==expected
        if "constant" in init:assert val(init["constant"])==expected
        lit=terminal["initializer"];leaf=lit["operand"]
        assert lit["kind"]=="Conversion" and lit["type"]==terminal["type"]
        assert leaf["kind"]=="IntegerLiteral" and leaf["type"]=="int" and val(leaf["value"])==expected
        for e in (lit,leaf):
            if "constant" in e:assert val(e["constant"])==expected
        assert receipt=={"value":expected,"chain":[
            {"instance":owner,"parameter":nm,"method":"immediate_parent_reference"},
            {"instance":owner.rsplit(".",1)[0],"parameter":pn,"method":"direct_typed_literal_localparam"}]}
    i=row["flat_assignment_id"];h=graph["bit_dependency_graph"]["items"][i];access=graph["bit_accesses"]["items"][i]
    assert h["coverage"]=="partial" and h["edge_count"]==0 and h["constant_target_bits"]==[]
    assert not any(e["assignment_id"]==i for e in graph["bit_dependency_graph"]["edges"])
    assert h["target"]==access["target"]==c["target"]["signal"] and not access.get("events") and not access.get("guards")
    expected_reason="source_width_unknown" if f=="trigger_word_concat" else "unsupported_rhs_BinaryOp"
    assert access["reason"]==expected_reason
    if f=="generated_event_reduce":
        assert access["target_selection"]=={"kind":"bit","index":3}
        s=c["scope"];array=ptr(ast,s["array_ast_path"]);it=ptr(ast,s["iteration_ast_path"]);p=ptr(ast,s["parameter_ast_path"])
        branches=[ptr(ast,path) for path in s["branch_ast_paths"]]
        assert all(row["ast_path"].startswith(path+"/") for path in [s["array_ast_path"],s["iteration_ast_path"],*s["branch_ast_paths"]])
        assert array["kind"]=="GenerateBlockArray" and it["branchKind"]=="LoopIteration" and not it["isUninstantiated"]
        assert len(branches)==2 and all(b["branchKind"]=="IfTrue" and not b["isUninstantiated"] for b in branches)
        assert p["kind"]=="Parameter" and p["type"]=="integer" and p["isLocal"] and not p["isPort"] and p["isBody"] and val(p["value"])==3
        assert sum(m.get("kind")=="Parameter" for m in it["members"])==1
        assert array["loopVariable"].split(" ",1)[1]==p["name"] and array["loopVariable"].split(" ",1)[0]!=str(p["addr"])
        def index(e):
            assert e["kind"]=="ElementSelect" and e["selector"]["type"]=="integer"
            assert e["selector"]["symbol"]==str(p["addr"])+" "+p["name"]
            assert val(e["selector"]["constant"])==3
            return declaration(e["value"])
        parameter(branches[0]["conditionExpression"]["operand"],0,True)
        guard=branches[1]["conditionExpression"];assert guard["op"]=="LogicalAnd"
        for x,op in ((guard["left"],"GreaterThan"),(guard["right"],"LessThan")):
            assert x["op"]==op and x["left"]["symbol"]==str(p["addr"])+" "+p["name"]
        assert val(guard["left"]["right"]["operand"]["value"])==2
        add=guard["right"]["right"];parameter(add["left"],1);assert val(add["right"]["operand"]["value"])==3
        dst=index(n["left"]);assert dst==owner+".mhpmcounter_write_increment" and c["target"]=={"signal":dst,"bit":3}
        assert r["op"]==r["left"]["op"]==r["left"]["left"]["op"]=="LogicalAnd"
        leaves=[r["left"]["left"]["left"],r["left"]["left"]["right"],r["left"]["right"]]
        assert all(x["op"]=="LogicalNot" for x in leaves)
        sigs=[index(x["operand"]) for x in leaves]
        assert sigs==[owner+"."+v for v in ("mhpmcounter_write_lower","mhpmcounter_write_upper","mcountinhibit_q")]
        red=r["right"];m=red["operand"];sl=m["right"]
        assert red["op"]=="BitwiseOr" and m["op"]=="BinaryAnd" and sl["selectionKind"]=="Simple"
        assert val(sl["right"]["value"])==0 and sl["left"]["op"]=="Subtract"
        parameter(sl["left"]["left"],16,True);assert val(sl["left"]["right"]["operand"]["value"])==1
        events=declaration(m["left"]);bank=index(sl["value"])
        assert events==owner+".hpm_events" and bank==owner+".mhpmevent_q"
        inhib=[{"signal":sig,"bit":3,"role":"inhibit"} for sig in sigs]
        terms=[{"event":{"signal":events,"bit":j},"mask":{"signal":bank,"bit":j,"packed_indices":[3]}} for j in range(16)]
        assert c["logic"]=={"inhibits":inhib,"terms":terms,"term_operator":"BinaryAnd","reduction":"BitwiseOr",
                             "inhibit_operator":"LogicalNot","combine":"LogicalAnd"}
        assert c["logic_coordinates"]==inhib+[{"signal":events,"bit":j,"role":"event"} for j in range(16)]+[
            {"signal":bank,"bit":j,"packed_indices":[3],"role":"mask"} for j in range(16)]
        tables={k:{tuple(t["levels"]):t["value"] for t in v} for k,v in c["tables"].items()}
        assert tables["inhibit"]=={x:int(x==(0,0,0)) for x in product((0,1),repeat=3)}
        assert tables["term"]==tables["combine"]=={(0,0):0,(0,1):0,(1,0):0,(1,1):1}
        words=[0,0xffff,*[1<<j for j in range(16)],*[0xffff^(1<<j) for j in range(16)]]
        checks=0
        for a,b,d,event,mask in product((0,1),(0,1),(0,1),words,words):
            term=any(tables["term"][((event>>t["event"]["bit"])&1,(mask>>t["mask"]["bit"])&1)] for t in terms)
            got=tables["combine"][(tables["inhibit"][(a,b,d)],int(term))]
            assert got==int(a+b+d==0 and event&mask!=0);checks+=1
        return checks
    assert access["target_selection"]=={"kind":"whole"}
    dst=declaration(n["left"])
    if f=="enum_write_decode":
        assert dst==owner+".mhpmevent_we" and r["op"]=="BinaryAnd"
        enable=declaration(r["left"]);assert enable==owner+".csr_we_int"
        # Independent in-order traversal and exact enum declaration lookup.
        def leaves(x,depth=0):
            assert depth<=29
            if x["op"]=="LogicalOr":return leaves(x["left"],depth+1)+leaves(x["right"],depth+1)
            assert x["op"]=="Equality";return [x]
        es=leaves(r["right"]);assert len(es)==29
        a=es[0]["left"];addr=declaration(a);assert addr==owner+".csr_addr_i"
        codes=enum_codes(ast,a["type"]);assert len(codes)==(30 if name=="fixture" else 215)
        et=es[0]["right"]["type"];ea,qname=et.split(" ",1);pkg,nm=qname.split("::")
        decls=[m for p in package_declarations(ast) if p["name"]==pkg for m in p["members"]
               if m.get("kind")=="EnumType" and str(m.get("addr"))==ea and m.get("name")==nm]
        assert len(decls)==1
        mapping={str(x["addr"])+" "+x["name"]:(x["name"],val(x["value"])) for x in decls[0]["members"]}
        records=[]
        for j,e in enumerate(es):
            assert e["left"]["symbol"]==a["symbol"] and declaration(e["left"])==addr and e["right"]["type"]==et
            k,v=mapping[e["right"]["symbol"]];assert k=="CSR_MHPMEVENT"+str(j+3) and v==0x323+j
            records.append({"name":k,"value":v})
        assert c["comparisons"]==records and c["address"]["declared_encodings"]==codes
        assert c["logic_coordinates"]==[{"signal":addr,"bit":j,"role":"address"} for j in range(12)]+[
            {"signal":enable,"bit":0,"role":"enable"}]
        assert len(c["truth_table"])==8192
        for j,t in enumerate(c["truth_table"]):
            address,e=divmod(j,2)
            assert t=={"address":address,"enable":e,"value":int(e==1 and 0x323<=address<=0x33f)}
        return 8192
    assert dst==owner+".tmatch_control_rdata"
    branch=ptr(ast,c["scope"]["branch_ast_path"]);assert branch["branchKind"]=="IfTrue" and not branch["isUninstantiated"]
    trigger_parameter(branch["conditionExpression"],1,c["scope"]["configuration"]);parts=r["operands"];assert len(parts)==17
    trigger_parameter(parts[13]["left"],0,c["parameter"]);assert parts[13]["op"]=="Equality" and val(parts[13]["right"]["operand"]["value"])==1
    sig=declaration(parts[14],branch["members"],owner+"."+branch["name"])
    assert sig==owner+".gen_trigger_regs.tmatch_control_exec_q"
    et=parts[0]["type"];ea,qname=et.split(" ",1);pkg,nm=qname.split("::")
    es=[m for p in package_declarations(ast) if p["name"]==pkg for m in p["members"]
        if m.get("kind")=="EnumType" and str(m.get("addr"))==ea and m.get("name")==nm]
    assert len(es)==1 and es[0]["baseType"]=="logic[3:0]"
    entry=[m for m in es[0]["members"] if str(m["addr"])+" "+m["name"]==parts[0]["symbol"]]
    assert len(entry)==1 and entry[0]["name"]=="TTYPE_MCONTROL" and val(entry[0]["value"])==val(entry[0]["initializer"]["operand"]["value"])==2
    offset=0;constant=0
    for j in reversed(range(17)):
        part=parts[j]
        if j==0:w,v=4,2
        elif j in (13,14):w,v=1,0
        else:w=int(part["type"].split("[")[1].split(":")[0])+1;v=val(part["value"])
        if j==14:assert offset==2
        constant|=v<<offset;offset+=w
    assert offset==32 and constant==0x28001040
    assert c["pairs"]==[{"source":sig,"source_bit":0,"target":dst,"target_bit":2,"source_packed_indices":[],"role":"positional"}]
    assert c["local_values"]==[{"target":dst,"target_bit":j,"value":(constant>>j)&1} for j in range(32) if j!=2]
    for v in (0,1):
        got=sum(x["value"]<<x["target_bit"] for x in c["local_values"])|(v<<c["pairs"][0]["target_bit"])
        assert got==constant+4*v and c["truth_table"][v]=={"source_value":v,"assigned_value":got}
    return 2

def execute(out,reference=None):
    out=out.resolve()
    for entry in load_lock():
        root=(ROOT/entry["destination"]).resolve()
        if out==root or out.is_relative_to(root):raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix="run-",dir=out));path=run/"summary.json"
    summary={"status":"failed","cases":[],"historical_graph_promoted":False,"rtl_equivalence":"not_performed"}
    def save():path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    def case(name,folder):
        before={k:file_sha(folder/k) for k in INPUTS}
        ast=read_ast(folder/INPUTS[0]);idx=json.loads((folder/INPUTS[1]).read_text());graph=json.loads((folder/INPUTS[2]).read_text())
        report=audit_csr_control(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        # Keep the raw detail and the case receipt even on a failed assertion.
        detail=run/(name+".csr-control.json")
        detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        receipt={"name":name,"counts":counts,"input_sha256":before,
                 "detail_file":detail.name,"detail_sha256":file_sha(detail),"status":"failed",
                 "partial_reasons":report["partial_reasons"]}
        summary["cases"].append(receipt);save()
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        n=0 if name=="alu" else 1
        assert tuple(counts[k] for k in ("roots","supported","partial","potential_pairs","local_value_records","truth_rows","logic_coordinates"))==(3*n,3*n,0,n,31*n,8210*n,48*n),report["partial_reasons"]
        ids=[];checks={}
        if name!="fixture":
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=sorted(r["flat_assignment_id"] for r in report["items"])
            assert ids==([184,313,319] if name=="core" else []) and all(r["historical_residual"] for r in report["items"])
        assert len({r["family"] for r in report["items"]})==3*n
        for row in report["items"]:
            f=row["family"]
            if name=="core":
                i,line=EXPECTED[f]
                assert row["flat_assignment_id"]==i and row["source"]["line"]==line and row["source"]["file"].endswith("cv32e40p_cs_registers.sv")
            checks[f]=verify(row,name,ast,graph)
        assert sum(checks.values())==17442*n
        receipt.update(status="passed",new_historical_residual_ids=ids,independent_family_checks=checks,historical_unchanged=True)
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.csr_control_pr143",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(3,3,0,0)
        summary["simulation"]={"status":"passed","vectors":17442,"checks":17442,"family_checks":{"generated_event_reduce":9248,"enum_write_decode":8192,"trigger_word_concat":2}}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR143",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
