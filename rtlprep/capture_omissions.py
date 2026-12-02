"""PR146: bounded syntax receipts for omissions, not new flat assignments."""
from collections import Counter
from copy import deepcopy
from .capture_audit import audit_capture
from .consolidated_alu_candidates import digest

INTEREST = {"selection_gate_missed_syntax", "unsupported_target"}
META = {"type", "definition", "internalSymbol", "symbol", "addr", "subroutine"}
SELECT = {"ElementSelect", "RangeSelect", "Concatenation"}
MAX_SITES = 20000
MAX_VISITS = 100000
MAX_DEPTH = 128

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def at(root, path):
    require(isinstance(path, str) and path.startswith("/"), "invalid_pointer")
    node = root
    for part in path[1:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            require(key.isdigit() and str(int(key)) == key and int(key) < len(node), "invalid_pointer")
            node = node[int(key)]
        else:
            require(isinstance(node, dict) and key in node, "invalid_pointer")
            node = node[key]
    return node

def esc(key):
    return str(key).replace("~", "~0").replace("/", "~1")

def syntax(node, budget):
    """Independent iterative operand scan with field-aware ancestry receipts."""
    result = []
    stack = [(node.get(side), "/" + side, (), 0) for side in ("left", "right")]
    while stack:
        obj, path, ancestors, depth = stack.pop()
        budget[0] += 1
        require(budget[0] <= MAX_VISITS and depth <= MAX_DEPTH, "omission_scan_budget")
        if not isinstance(obj, (dict, list)):
            continue
        if isinstance(obj, dict):
            kind = obj.get("kind")
            if kind in SELECT:
                call = any(k == "Call" and field == "arguments" for k, field in ancestors)
                cond = any(k == "ConditionalOp" and field == "conditions" for k, field in ancestors)
                pattern = any(k == "StructuredAssignmentPattern" and field == "memberSetters" for k, field in ancestors)
                roles = [role for enabled, role in ((call,"call_argument"),(cond,"conditional_condition"),
                         (pattern,"structured_member_setter")) if enabled]
                result.append({"path":path,"kind":kind,"inside_call_arguments":call,
                               "roles":roles or ["other_operand"],"ancestors":[list(a) for a in ancestors]})
            for key, child in obj.items():
                if key not in META and isinstance(child, (dict,list)):
                    stack.append((child,path+"/"+esc(key),ancestors+((kind,key),),depth+1))
        else:
            for i, child in enumerate(obj):
                if isinstance(child,(dict,list)):
                    stack.append((child,path+"/"+str(i),ancestors,depth+1))
    return sorted(result,key=lambda r:r["path"])

def reconcile(ast, census):
    require(census.get("historical_replay_exact") is True and census.get("complete_within_scope") is True,
            "capture_reference_required")
    items = census["items"]
    require(len(items)<=MAX_SITES and len({r["ast_path"] for r in items})==len(items),"occurrence_budget_or_duplicate")
    require(dict(Counter(r["classification"] for r in items))==census["counts"]["classification"],
            "capture_partition_disagreement")
    receipts=[]; budget=[0]
    for row in items:
        cls=row["classification"]
        if cls not in INTEREST:
            continue
        require(row["flat_assignment_id"] is None,"historical_identity_disagreement")
        require(row["historical_status"]==("unsupported_target" if cls=="unsupported_target" else "selection_gate_negative"),
                "historical_status_disagreement")
        node=at(ast,row["ast_path"])
        require(isinstance(node,dict) and node.get("kind")=="Assignment","assignment_identity_disagreement")
        lhs,rhs=node.get("left"),node.get("right")
        require(isinstance(lhs,dict) and isinstance(rhs,dict) and lhs.get("kind")==row["lhs_kind"]
                and rhs.get("kind")==row["rhs_kind"],"operand_identity_disagreement")
        require({"file":node.get("source_file_start") or node.get("source_file"),
                 "line":node.get("source_line_start") or node.get("source_line")}==row["source"],"source_disagreement")
        sels=syntax(node,budget)
        projection=[{k:s[k] for k in ("path","kind","inside_call_arguments")} for s in sels]
        require(projection==sorted(row["selections"],key=lambda s:s["path"]) and bool(sels),"selection_disagreement")
        require(any(s["inside_call_arguments"] for s in sels)==row["call_argument_selection"],"call_disagreement")
        for selection in sels:
            require(at(node,selection["path"]).get("kind")==selection["kind"],"selection_pointer_disagreement")
        roles={role for s in sels for role in s["roles"]}
        if cls=="unsupported_target":
            family={"MemberAccess":"member_target","NamedValue":"named_target"}.get(lhs["kind"],"other_target")
            status="target_still_refused"
        else:
            family=next(iter(roles)) if len(roles)==1 else "mixed_operand_roles"
            status="syntax_witness_only"
        receipts.append({"ast_path":row["ast_path"],"instance":row["instance"],"context":row["context"],
                         "source":deepcopy(row["source"]),"classification":cls,"family":family,"status":status,
                         "historical_flat_assignment_id":None,"lhs_kind":lhs["kind"],"rhs_kind":rhs["kind"],
                         "lhs_type":lhs.get("type"),"rhs_type":rhs.get("type"),
                         "target_ast_sha256":digest(lhs),"selection_receipts":sels,
                         "census_row_sha256":digest(row),"assignment_ast_sha256":digest(node)})
    return {"schema_version":1,"scope":"pr102_active_occurrence_omission_syntax_receipts",
            "counts":{"sites":len(receipts),"families":dict(Counter(r["family"] for r in receipts)),
                      "statuses":dict(Counter(r["status"] for r in receipts)),
                      "selection_receipts":sum(len(r["selection_receipts"]) for r in receipts)},
            "items":receipts,"historical_graph_promoted":False,"new_historical_edges":0,
            "target_resolution":"not_performed","functional_influence":"not_proven","design_coverage":"not_measured"}

def audit_omissions(ast,index,graph):
    before=digest([ast,index,graph])
    census=audit_capture(ast,index,graph)
    report=reconcile(ast,census)
    require(digest([ast,index,graph])==before,"reference_mutated")
    return report,census
