"""Fresh fixture and pinned corpus; independent local coordinate and truth oracle."""
import argparse
import json
from pathlib import Path
import tempfile
from rtlprep.analysis_budgets import read_ast
from rtlprep.census_query import INPUTS,file_sha
from rtlprep.csr_local_candidates import audit_csr_local
from scripts.run_analysis_budgets_pr62 import extract
from scripts.run_cv32e40p_diagnostics_pr67 import execute as diagnostics
from scripts.run_priority_pr47 import simulate
from scripts.rtl_fixtures import load_lock

ROOT=Path(__file__).resolve().parents[1]
TOP="csr_local_pr142"
FIXTURE=ROOT/"tests/fixtures/csr_local_pr142.sv"
EXPECTED={"status_concat":(3,467,"cv32e40p_cs_registers.sv"),
          "counter_high_word":(8,571,"cv32e40p_cs_registers.sv"),
          "privilege_zero_mux":(16,597,"cv32e40p_cs_registers.sv"),
          "csr_enum_cast_mux":(321,1057,"cv32e40p_core.sv")}
COUNTS={"status_concat":(7,25,0,0),"counter_high_word":(1024,0,32,5),
        "privilege_zero_mux":(0,32,0,0),"csr_enum_cast_mux":(12,12,2,1)}

def ptr(ast,path):
    x=ast
    for part in path.split("/")[1:]:
        x=x[int(part)] if isinstance(x,list) else x[part.replace("~1","/").replace("~0","~")]
    return x

def code(raw):
    width,rest=raw.split("'",1)
    return int(rest[1:],{"b":2,"d":10,"h":16,"o":8}[rest[0].lower()])

def package_declarations(ast):
    pkgs=[]
    for n in ast["design"]["members"]:
        if n.get("kind")=="Package":pkgs.append(n)
        if n.get("kind")=="CompilationUnit":pkgs.extend(p for p in n.get("members",[]) if p.get("kind")=="Package")
    return pkgs

def enum_codes(ast,typ):
    addr,qname=typ.split(" ",1);pkg,name=qname.split("::")
    members=[p["members"] for p in package_declarations(ast) if p["name"]==pkg]
    assert len(members)==1;members=members[0]
    aliases=[m for m in members if m.get("kind")=="TypeAlias" and str(m.get("addr"))==addr and m.get("name")==name]
    assert len(aliases)==1
    eaddr,eqname=aliases[0]["target"].split(" ",1)
    assert eqname==qname
    enums=[m for m in members if m.get("kind")=="EnumType" and str(m.get("addr"))==eaddr and m.get("name")==name]
    assert len(enums)==1
    enum=enums[0];width=int(enum["baseType"].split("[")[1].split(":")[0])+1
    values=[]
    for entry in enum["members"]:
        init=entry["initializer"];leaf=init["operand"];v=code(leaf["value"])
        assert leaf["kind"]=="IntegerLiteral" and leaf["type"]==f"bit[{width-1}:0]"
        assert init["kind"]=="Conversion" and init["type"]==enum["baseType"]
        assert code(entry["value"])==v and 0<=v<2**width
        for e in (leaf,init):
            if "constant" in e:assert code(e["constant"])==v
        values.append(v)
    assert len(values)==len(set(values))
    return sorted(values)

def verify(row,name,ast,graph):
    c=row["candidate"];f=row["family"];owner=row["instance"];n=ptr(ast,row["ast_path"]);rhs=n["right"]
    expected_owner=TOP if name=="fixture" else "cv32e40p_core" if f=="csr_enum_cast_mux" else "cv32e40p_core.cs_registers_i"
    assert owner==expected_owner and row["context"]==("continuous" if f=="csr_enum_cast_mux" else "AlwaysComb")
    assert (c["potential_pairs"],c["local_value_records"],c["truth_rows"],len(c["control_coordinates"]))==COUNTS[f]
    assert c["family"]==f and c["model_domain"]=="defined_binary_inputs_only" and c["permanent_constant"]=="not_inferred"
    assert all(c[k]=="not_proven" for k in ("functional_influence","guard_feasibility","priority","timing","writer_completeness","csr_access_legality"))
    paths=row["ast_path"].split("/")
    instances=[ptr(ast,"/".join(paths[:i+1])) for i in range(1,len(paths)) if isinstance(ptr(ast,"/".join(paths[:i+1])),dict)
               and ptr(ast,"/".join(paths[:i+1])).get("kind")=="Instance"]
    direct=instances[-1]["body"]["members"]
    def declaration(expr):
        addr,nm=expr["symbol"].split(" ",1)
        matches=[m for m in direct if m.get("kind") in ("Variable","Net") and str(m.get("addr"))==addr
                 and m.get("name")==nm and m.get("type")==expr["type"]]
        assert len(matches)==1
        return owner+"."+nm
    def parameter(ref,expected):
        cur=ref;scope=len(instances)-1;seen=set()
        while True:
            addr,nm=cur["symbol"].split(" ",1)
            assert addr not in seen;seen.add(addr)
            members=instances[scope]["body"]["members"]
            found=[p for p in members if p.get("kind")=="Parameter" and str(p.get("addr"))==addr and p.get("name")==nm]
            assert len(found)==1
            p=found[0];assert p["isPort"] is True and p["isLocal"] is False and p["isBody"] is False
            assert p["type"]==cur["type"]=="logic signed[31:0]" and int(p["value"])==expected
            if "constant" in cur:assert int(cur["constant"])==expected
            init=p["initializer"]
            if init["kind"]=="NamedValue":
                cur=init;scope-=1;assert scope>=0
            else:
                assert init["kind"]=="Conversion" and init["operand"]["kind"]=="IntegerLiteral"
                assert int(init["operand"]["value"])==expected
                break
    dst=declaration(n["left"])
    assert c["target"]["signal"]==dst
    expected_target={"status_concat":"status_o","counter_high_word":"counter_o","privilege_zero_mux":"privilege_o","csr_enum_cast_mux":"csr_addr_int"}
    assert dst==owner+"."+(expected_target[f] if name=="fixture" else "csr_addr_int" if f=="csr_enum_cast_mux" else "csr_rdata_int")
    i=row["flat_assignment_id"];h=graph["bit_dependency_graph"]["items"][i];access=graph["bit_accesses"]["items"][i]
    assert h["coverage"]=="partial" and h["edge_count"]==0 and h["constant_target_bits"]==[]
    assert access["target_selection"]=={"kind":"whole"} and c["historical_guards"]==access.get("guards",[])
    if f!="csr_enum_cast_mux":
        proc=ptr(ast,c["control_path"]["process_ast_path"]);assert proc["procedureKind"]=="AlwaysComb"
        if name=="core":
            assert len(c["historical_guards"])==1 and c["historical_guards"][0]["label_count"]==(62 if f=="counter_high_word" else 1)
        for ctrl in c["control_path"]["controls"]:
            assert ptr(ast,ctrl["ast_path"])["kind"]==ctrl["kind"]
    def pair(src,sbit,dbit,indices=None):
        return {"source":src,"source_bit":sbit,"target":dst,"target_bit":dbit,"source_packed_indices":indices or [],"role":"positional"}
    def zeros(bits):return [{"target":dst,"target_bit":j,"value":0} for j in bits]
    def reconstruct(pairs,values,words):
        result=0
        for p in pairs:
            v=words[p["source"]];bit=p["source_bit"]
            if p["source_packed_indices"]:bit+=64*p["source_packed_indices"][0]
            result|=((v>>bit)&1)<<p["target_bit"]
        for z in values:result|=z["value"]<<z["target_bit"]
        return result
    checks=0
    if f=="status_concat":
        parts=rhs["operands"]
        for j in (0,4):
            cond=parts[j]["conditions"][0]["expr"]
            parameter(cond["left"]["left"],0);parameter(cond["right"]["left"],0)
        sig=declaration(parts[2]["value"]);fs=declaration(parts[4]["left"])
        assert c["inactive_fs"]["endpoint"]["signal"]==fs and enum_codes(ast,parts[4]["left"]["type"])==[0,1,2,3]
        assert c["inactive_fs"]["dirty_guard"]["matched_encodings"]==[3] and c["inactive_fs"]["off_constant"]["value"]==0
        mapping=[(0,17),(1,11),(2,12),(3,7),(4,4),(5,3),(6,0)]
        assert c["pairs"]==[pair(sig,s,d) for s,d in mapping]
        assert c["local_values"]==zeros(sorted(set(range(32))-{d for _,d in mapping}))
        for v in range(128):
            for fsval in range(4):
                want=((v&1)<<17)|(((v>>1)&3)<<11)|(((v>>3)&1)<<7)|(((v>>4)&1)<<4)|(((v>>5)&1)<<3)|((v>>6)&1)
                assert reconstruct(c["pairs"],c["local_values"],{sig:v,fs:fsval})==want;checks+=1
    elif f=="counter_high_word":
        r=rhs["left"];read=r["value"];bs=declaration(read["value"]);addr=declaration(read["selector"]["value"])
        addr_codes=enum_codes(ast,read["selector"]["value"]["type"])
        assert c["address"]["signal"]==addr and c["address"]["declared_encodings"]==addr_codes
        assert len(addr_codes)==(4 if name=="fixture" else 215)
        ref=rhs["conditions"][0]["expr"]["left"];a,p=ref["symbol"].split(" ",1)
        decl=[m for pkg in package_declarations(ast) for m in pkg["members"] if m.get("kind")=="Parameter" and str(m.get("addr"))==a and m.get("name")==p]
        assert len(decl)==1 and decl[0]["isLocal"] is True and decl[0]["isPort"] is False and decl[0]["isBody"] is True
        assert int(decl[0]["initializer"]["operand"]["value"])==int(decl[0]["value"])==64
        assert c["configuration"]["value"]==64 and c["bank"]["signal"]==bs
        assert c["control_coordinates"]==[{"signal":addr,"bit":j} for j in range(5)]
        assert len(c["choices"])==32 and c["inactive_zero_width"]==32
        mask=0xffffffff;words=[0,mask,*[1<<j for j in range(32)],*[mask^(1<<j) for j in range(32)]]
        for j,choice in enumerate(c["choices"]):
            assert choice=={"selector_value":j,"source_packed_indices":[j],"pairs":[pair(bs,32+k,k,[j]) for k in range(32)]}
            for w in words:
                bank=sum((((w if k==j else w^mask)<<32)|(0x10203040^k))<<(64*k) for k in range(32))
                assert reconstruct(choice["pairs"],[],{bs:bank})==((bank>>(64*j+32))&mask);checks+=1
    elif f=="privilege_zero_mux":
        parameter(rhs["conditions"][0]["expr"]["operand"],0)
        ep=rhs["right"]["operands"][1];sig=declaration(ep)
        assert c["inactive_enum_endpoint"]["signal"]==sig and enum_codes(ast,ep["type"])==[0,1,2,3]
        assert c["pairs"]==[] and c["local_values"]==zeros(range(32))
        for v in range(4):
            assert reconstruct(c["pairs"],c["local_values"],{sig:v})==0;checks+=1
    else:
        mux=rhs["operand"];sig=declaration(mux["left"]["value"]);guard=declaration(mux["conditions"][0]["expr"])
        codes=enum_codes(ast,n["left"]["type"])
        assert c["target"]["declared_encodings"]==codes and c["declared_member_count"]==len(codes)==(4 if name=="fixture" else 215)
        assert c["binary_domain_size"]==4096 and c["enum_encoding_membership"]=="not_required_for_static_cast"
        assert c["control_coordinates"]==[{"signal":guard,"bit":0}]
        assert c["branches"]==[{"guard_level":0,"pairs":[],"local_values":zeros(range(12))},
                               {"guard_level":1,"pairs":[pair(sig,j,j) for j in range(12)],"local_values":[]}]
        for s in range(2):
            b=c["branches"][s]
            for v in range(4096):
                for high in (0,0xabcde000):
                    word=high|v
                    assert reconstruct(b["pairs"],b["local_values"],{sig:word})==s*(word%4096);checks+=1
    return checks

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
        report=audit_csr_local(ast,idx,graph)
        assert before=={k:file_sha(folder/k) for k in INPUTS}
        counts=report["counts"]
        assert report["historical_replay_exact"] and not report["historical_graph_promoted"] and not counts["truncated"] and report["new_historical_edges"]==0
        n=0 if name=="alu" else 1
        assert tuple(counts[k] for k in ("roots","supported","partial","potential_pairs","local_value_records","truth_rows","control_coordinates"))==(4*n,4*n,0,1043*n,69*n,34*n,6*n),report["partial_reasons"]
        ids=[];checks={}
        if name!="fixture":
            expected=(479,254,225,477) if name=="alu" else (1199,531,668,2842)
            assert tuple(graph["bit_dependency_graph"]["counts"][k] for k in ("assignments","supported","partial","edges"))==expected
            ids=sorted(r["flat_assignment_id"] for r in report["items"])
            assert ids==([3,8,16,321] if name=="core" else []) and all(r["historical_residual"] for r in report["items"])
        assert len({r["family"] for r in report["items"]})==4*n
        for row in report["items"]:
            f=row["family"]
            if name=="core":
                i,line,file=EXPECTED[f]
                assert row["flat_assignment_id"]==i and row["source"]["line"]==line and row["source"]["file"].endswith(file)
            checks[f]=verify(row,name,ast,graph)
        assert sum(checks.values())==19012*n
        detail=run/(name+".csr-local.json");detail.write_text(json.dumps(report,indent=2),encoding="utf-8")
        summary["cases"].append({"name":name,"new_historical_residual_ids":ids,"counts":counts,"independent_family_checks":checks,
            "historical_unchanged":True,"input_sha256":before,"detail_file":detail.name,"detail_sha256":file_sha(detail)})
        save()
    try:
        extract(run/"fixture",TOP,[FIXTURE]);case("fixture",run/"fixture")
        counts,_=simulate([FIXTURE],TOP,"rtlprep.sim_tests.csr_local_pr142",run/"simulation")
        assert (counts["tests"],counts["passed"],counts["failed"],counts["skipped"])==(4,4,0,0)
        summary["simulation"]={"status":"passed","vectors":19012,"checks":19012,"family_checks":{"status_concat":512,"counter_high_word":2112,"privilege_zero_mux":4,"csr_enum_cast_mux":16384}}
        ref=Path(reference) if reference else Path(diagnostics(run/"reference"))
        d=json.loads(ref.read_text());assert d["status"]=="passed"
        case("alu",ref.parent/"alu");case("core",Path(d["core_reference_report"]).parent/"static")
        summary["status"]="passed"
    except Exception as exc:
        summary["error"]=f"{type(exc).__name__}: {exc}"[:3000];raise
    finally:
        save();print("PR142",summary["status"],"summary:",path)
    return path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--reference",type=Path)
    a=p.parse_args();execute(a.out,a.reference)
