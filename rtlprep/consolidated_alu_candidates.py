"""PR136: reconcile candidate evidence on one ALU elaboration.

No conversion of unlike relation types to a common edge graph. A refusal is
not a contradiction. Multiple occurrences writing a coordinate are not
proof of simultaneously active writers.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
import re

from .capture_audit import audit_capture
from .residual_audit import audit_residuals

MAX_REPORTS=32
MAX_ROWS=20000
MAX_BYTES=16*1024*1024


def require(ok,reason):
    if not ok: raise ValueError(reason)


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=True,allow_nan=False,
                                     sort_keys=True,separators=(",",":")).encode()).hexdigest()


def target_coordinates(typ,selection):
    """Independent narrow declaration/selection check for the observed ALU."""
    require(isinstance(typ,str) and re.fullmatch(r"logic(?:\[[0-9]{1,3}:0\]){0,2}",typ),
            "unsupported_target_declaration")
    dims=[int(n) for n in re.findall(r"\[([0-9]+):0\]",typ)]
    require(all(n<64 for n in dims),"target_dimension_budget")
    require(isinstance(selection,dict),"missing_target_selection")
    kind=selection.get("kind")
    if kind=="whole":
        require(len(dims)<=1 and set(selection)=={"kind"},"unsupported_whole_selection")
        return [],list(range((dims[0] if dims else 0)+1))
    if kind=="bit":
        i=selection.get("index")
        require(bool(dims) and type(i) is int and 0<=i<=dims[0]
                and set(selection)=={"kind","index"},"invalid_bit_selection")
        return ([i],list(range(dims[1]+1))) if len(dims)==2 else ([],[i])
    if kind=="range":
        hi,lo=selection.get("msb"),selection.get("lsb")
        require(len(dims)==1 and type(hi) is int and type(lo) is int
                and 0<=lo<=hi<=dims[0] and set(selection)=={"kind","msb","lsb"},
                "invalid_range_selection")
        return [],list(range(lo,hi+1))
    raise ValueError("unsupported_target_selection")


def candidate_target(producer,candidate,h,typ,outer,bits):
    t=candidate.get("target")
    if producer=="pr121":
        require(isinstance(t,str) and t==h["target"] and len(outer)==1
                and type(candidate.get("outer_index")) is int
                and candidate["outer_index"]==outer[0] and bits==[0,1],
                "packed_candidate_target_disagreement")
        coords=[]
        for row in candidate.get("pairs",[])+candidate.get("local_values",[]):
            require(row.get("target")==t and row.get("target_packed_indices")==outer
                    and type(row.get("target_bit")) is int,"packed_candidate_coordinate_disagreement")
            coords.append(row["target_bit"])
        require(sorted(coords)==bits,"packed_candidate_partition_disagreement")
    else:
        require(isinstance(t,dict) and t.get("signal")==h["target"]
                and t.get("declared_type")==typ and t.get("expression_type")==h["lhs_type"]
                and t.get("outer_packed_indices")==outer and t.get("bits_lsb_first")==bits
                and all(type(b) is int for b in t["bits_lsb_first"]+t["outer_packed_indices"]),
                "candidate_target_disagreement")


def reconcile(residual,census,index,graph,reports):
    require(isinstance(reports,dict) and 0<len(reports)<=MAX_REPORTS,"report_budget")
    require(residual.get("exact_replay") is True and census.get("historical_replay_exact") is True
            and census.get("complete_within_scope") is True,"historical_replay_required")
    require(index.get("top")==graph.get("top")=="cv32e40p_alu"
            and index.get("source_fingerprint")==graph.get("source_fingerprint"),
            "reference_identity_disagreement")
    ids=residual["residual_ids"]
    require(isinstance(ids,list) and all(type(i) is int and i>=0 for i in ids)
            and ids==sorted(set(ids)) and len(ids)<=MAX_ROWS,"invalid_residual_ids")
    hrows=residual["rows"]
    historical={r["assignment_id"]:r for r in hrows}
    require(len(historical)==len(hrows)==len(ids) and set(historical)==set(ids),
            "residual_row_partition")
    flat=graph["bit_dependency_graph"]["items"];access=graph["bit_accesses"]["items"]
    require(len(flat)==len(access) and all(i<len(flat) for i in ids),"flat_identity_disagreement")
    sites=census["items"]
    require(len(sites)<=MAX_ROWS and len({r["ast_path"] for r in sites})==len(sites),
            "occurrence_budget_or_duplicate")
    by_id={r["flat_assignment_id"]:r for r in sites if r["flat_assignment_id"] is not None}
    require(len(by_id)==sum(r["flat_assignment_id"] is not None for r in sites)
            and set(by_id)==set(range(len(flat))),"capture_partition_disagreement")
    declarations={}
    for s in index["signals"]:
        path=s["instance_path"]+"."+s["name"]
        if path in declarations:
            require(declarations[path]==s["type"],"ambiguous_declaration")
        declarations[path]=s["type"]
    matrices={i:{} for i in ids};producer_info={};total_rows=0
    for name,report in reports.items():
        require(isinstance(name,str) and re.fullmatch(r"pr[0-9]{2,3}",name),"invalid_producer")
        require(report.get("schema_version")==1 and report.get("counts",{}).get("truncated") is False
                and report.get("design_coverage")=="not_measured"
                and report.get("functional_influence")=="not_proven"
                and report.get("historical_graph_promoted",False) is False
                and report.get("new_historical_edges",0)==0,"producer_scope_disagreement")
        items=report["items"];total_rows+=len(items)
        require(total_rows<=MAX_ROWS,"producer_row_budget")
        require(len(json.dumps(report,ensure_ascii=True,allow_nan=False).encode())<=MAX_BYTES,
                "producer_byte_budget")
        counts=report["counts"]
        require(counts["roots"]==len(items) and counts["supported"]==sum("candidate" in r for r in items)
                and counts["partial"]==sum("candidate" not in r for r in items),"producer_count_disagreement")
        selected={}
        for pos,row in enumerate(items):
            i=row["flat_assignment_id"]
            require(i is None or (type(i) is int and 0<=i<len(flat)),"invalid_producer_assignment_id")
            if i not in historical:continue
            require(i not in selected,"duplicate_producer_residual")
            selected[i]=(pos,row)
        producer_info[name]={"scope":report["scope"],"report_sha256":digest(report),
            "rows_total":len(items),"rows_outside_residual_inventory":len(items)-len(selected)}
        for i in ids:
            if i not in selected:
                matrices[i][name]={"status":"not_observed_in_producer"}
                continue
            pos,row=selected[i];h=historical[i];site=by_id[i]
            require(row["instance"]==h["instance"]==site["instance"]
                    and row.get("source",row.get("source_location"))==h["source_location"],
                    "producer_occurrence_disagreement")
            if "ast_path" in row:
                require(row["ast_path"]==site["ast_path"] and row["context"]==site["context"]
                        and row["historical_status"]=="captured" and row["historical_residual"] is True,
                        "producer_capture_disagreement")
            else:
                require(row["target"]==h["target"] and row["assignment_kind"]==h["assignment_kind"]
                        and row.get("procedure_kind")==h["procedure_kind"],"legacy_occurrence_disagreement")
            receipt={"row_index":pos,"row_sha256":digest(row)}
            if "candidate" in row:
                require("reason" not in row and row["coverage"]!="partial","ambiguous_candidate_state")
                receipt.update(status="candidate",candidate_sha256=digest(row["candidate"]))
            else:
                require(row["coverage"]=="partial" and isinstance(row.get("reason"),str)
                        and bool(row["reason"]),"unclassified_producer_row")
                receipt.update(status="refused",reason=row["reason"])
            matrices[i][name]=receipt
    entries=[];writers=defaultdict(list);states=Counter()
    for i in ids:
        h=historical[i];site=by_id[i];f=flat[i];a=access[i]
        require(f["assignment_id"]==i and f["coverage"]=="partial" and f["edge_count"]==0
                and f["constant_target_bits"]==[] and f["target"]==a["target"]==h["target"]
                and site["historical_status"]=="captured"
                and site["instance"]==h["instance"],"historical_residual_disagreement")
        require(site["context"]==(h["procedure_kind"] or h["assignment_kind"]),
                "historical_context_disagreement")
        typ=declarations.get(h["target"])
        outer,bits=target_coordinates(typ,a["target_selection"])
        cells=matrices[i];good=[name for name,receipt in cells.items() if receipt["status"]=="candidate"]
        for name in good:
            c=reports[name]["items"][cells[name]["row_index"]]["candidate"]
            candidate_target(name,c,h,typ,outer,bits)
        # Multiple successful producers on one ID require an explicit semantic
        # comparison contract; equality of target coordinates is insufficient.
        state="single_candidate" if len(good)==1 else "unresolved_multiple_candidates" if good else "uncharacterized"
        states[state]+=1
        for bit in bits:writers[h["target"],tuple(outer),bit].append(i)
        entries.append({"assignment_id":i,"ast_path":site["ast_path"],"instance":h["instance"],
                        "context":site["context"],"historical":deepcopy(h),
                        "target":{"signal":h["target"],"declared_type":typ,
                                  "outer_packed_indices":outer,"bits_lsb_first":bits},
                        "producer_states":cells,"candidate_producers":good,"status":state})
    overlaps=[{"signal":s,"outer_packed_indices":list(o),"bit":b,"assignment_ids":v,
               "status":"multiple_residual_occurrences_not_writer_conflict"}
              for (s,o,b),v in sorted(writers.items()) if len(v)>1]
    cell_counts=Counter(c["status"] for m in matrices.values() for c in m.values())
    return {"schema_version":1,"scope":"historical_pr95_alu_candidate_consolidation",
            "top":index["top"],"source_fingerprint":index["source_fingerprint"],
            "producer_reports":producer_info,"counts":{"residual_ids":len(ids),
                "producer_count":len(reports),"matrix_cells":sum(cell_counts.values()),
                "cell_states":dict(cell_counts),"residual_states":dict(states),
                "destination_positions_with_occurrence_multiplicity":sum(len(v) for v in writers.values()),
                "distinct_destination_coordinates":len(writers),"overlapping_destination_coordinates":len(overlaps)},
            "rows":entries,"destination_overlaps":overlaps,
            "capture_counts":deepcopy(census["counts"]),
            "scope_exclusions":{"outside_pr95_inventory":"not_audited_for_semantic_completeness",
                "multiple_producer_semantic_comparison":"not_performed",
                "writer_completeness":"not_proven","guard_feasibility":"not_proven",
                "timing":"not_proven","functional_influence":"not_proven",
                "design_coverage":"not_measured","rtl_equivalence":"not_performed"},
            "historical_graph_promoted":False,"new_historical_edges":0}


def audit_consolidated(ast,index,graph,producers):
    """All producers receive the same objects, checked for persistent mutation."""
    before=digest([ast,index,graph])
    residual=audit_residuals(ast,index,graph)
    census=audit_capture(ast,index,graph)
    reports={}
    require(digest([ast,index,graph])==before,"reference_mutated")
    for name,fn in producers.items():
        reports[name]=json.loads(json.dumps(fn(ast,index,graph),allow_nan=False))
        require(digest([ast,index,graph])==before,"reference_mutated_by_"+name)
    return reconcile(residual,census,index,graph,reports),residual,census,reports
