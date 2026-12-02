"""PR145: consolidate the frozen PR95 core inventory, not the whole design.

Keep each producer's native relation and provenance. Destination coordinates
are occurrence coordinates, not graph edges or evidence of concurrent writers.
Only the observed PR115/118 local zero-vector co-admission has a comparison
contract. All other co-admissions remain unresolved.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import re
from .capture_audit import audit_capture
from .residual_audit import audit_residuals
from .consolidated_alu_candidates import (digest, require,
    target_coordinates as logic_coordinates, candidate_target as alu_target)
from .typed_layout import Types
from .enum_conversion_candidates import enum_definition
from .dynamic_conversion_candidates import at_pointer

MAX_REPORTS=40
MAX_ROWS=20000
MAX_BYTES=16*1024*1024
MAX_DESTINATIONS=32768
TOP="cv32e40p_core"
ENUM_TYPES={"cv32e40p_pkg::FS_t":"logic[1:0]",
            "cv32e40p_pkg::csr_num_e":"logic[11:0]"}


def canonical_type(typ,types):
    if isinstance(typ,str) and re.fullmatch(r"logic(?:\[[0-9]{1,3}:0\]){0,2}",typ):
        return typ
    require(isinstance(typ,str) and " " in typ,"unsupported_core_target_type")
    name=typ.split(" ",1)[1]
    require(name in ENUM_TYPES,"unsupported_core_enum_target")
    definition=enum_definition(typ,types)
    require(definition is not None and definition[1].get("kind")=="EnumType"
            and definition[0].split(" ",1)[1]==name
            and definition[1].get("baseType")==types.resolve(typ)==ENUM_TYPES[name],
            "unproven_exact_core_enum_target")
    return ENUM_TYPES[name]


def target_coordinates(typ,selection,types):
    canonical=canonical_type(typ,types)
    if typ!=canonical:require(selection=={"kind":"whole"},"unsupported_enum_selection")
    if isinstance(selection,dict) and selection.get("kind")=="nested":
        ss=selection.get("selectors")
        require(set(selection)=={"kind","selectors"} and canonical=="logic[31:0][31:0]"
                and isinstance(ss,list) and len(ss)==2 and all(isinstance(x,dict) for x in ss)
                and ss[0].get("kind")=="bit"
                and ss[1].get("kind")=="range","unsupported_core_nested_selection")
        outer,_=logic_coordinates(canonical,ss[0])
        inner,bits=logic_coordinates("logic[31:0]",ss[1])
        require(len(outer)==1 and not inner,"nested_coordinate_disagreement")
        return outer,bits,canonical
    outer,bits=logic_coordinates(canonical,selection)
    return outer,bits,canonical


def exact_ints(values,wanted):
    return isinstance(values,list) and all(type(v) is int for v in values) and values==wanted


def position_records(records,target,outer,bits,*,partition=False):
    require(isinstance(records,list) and bool(records),"missing_native_target_positions")
    actual=[]
    for r in records:
        require(isinstance(r,dict) and r.get("target")==target
                and exact_ints(r.get("target_packed_indices",[]),outer)
                and type(r.get("target_bit")) is int and r["target_bit"] in bits,
                "native_target_coordinate_disagreement")
        actual.append(r["target_bit"])
    if partition:require(sorted(actual)==bits,"native_target_partition_disagreement")
    else:require(set(actual)==set(bits),"native_target_coordinate_incomplete")


def candidate_target(producer,row,h,typ,outer,bits,canonical):
    c=row["candidate"];t=c.get("target");target=h["target"]
    # Expression-relative evidence never becomes a producer-declared target.
    # Its occurrence has already been joined exactly through the capture audit.
    if producer=="pr118":
        require(t is None and c.get("coordinate_space")=="expression_relative"
                and c.get("family")=="literal_expression" and c.get("source_domain")=="bit"
                and c.get("result_domain")=="logic" and c.get("state_map")=={"0":"0","1":"1"}
                and type(c.get("width")) is int and c["width"]==len(bits)
                and row.get("result_type")==c.get("result_type")==h["rhs_type"]==h["lhs_type"]
                and row.get("source_type")==c.get("source_type")
                and c.get("potential_pairs")==0 and c.get("permanent_constant")=="not_inferred",
                "expression_relative_target_disagreement")
        for key in ("source_values_lsb_first","result_values_lsb_first"):
            v=c.get(key)
            require(isinstance(v,list) and len(v)==len(bits) and all(x in ("0","1") for x in v),
                    "expression_relative_binary_vector_disagreement")
        return "expression_relative_occurrence_only"
    if producer=="pr117" or (producer=="pr142" and typ!=canonical):
        require(isinstance(t,dict) and t.get("signal")==target and t.get("type")==typ.split(" ",1)[1]
                and exact_ints(t.get("bits_lsb_first"),bits) and not outer and h["lhs_type"]==typ,
                "enum_target_disagreement")
        if producer=="pr142":require(t.get("canonical_type")==canonical,"enum_canonical_type_disagreement")
        return "exact_enum_layout"
    if producer in ("pr119","pr120","pr140"):
        b=c.get("bit" if producer=="pr140" else "target_bit")
        require(t==target and isinstance(t,str) and not outer and type(b) is int and bits==[b],
                "selected_scalar_target_disagreement")
        position_records(c.get("pairs"),target,outer,bits)
        return "selected_scalar_native_positions"
    if producer in ("pr122","pr123","pr124","pr125"):
        require(t==target and isinstance(t,str) and not outer and h["lhs_type"]==typ,
                "native_whole_target_disagreement")
        position_records(c.get("pairs",[])+c.get("local_values",[]),target,outer,bits,partition=True)
        return "whole_native_positions"
    if producer=="pr143" and c.get("family")=="generated_event_reduce":
        require(isinstance(t,dict) and set(t)=={"signal","bit"} and t["signal"]==target
                and not outer and type(t["bit"]) is int and bits==[t["bit"]],
                "generated_event_target_disagreement")
        return "selected_scalar_logic_target"
    alu_target(producer,c,h,typ,outer,bits)
    return "packed_lane_native_positions" if producer=="pr121" else "exact_endpoint"


def compare_local_vectors(a,b,h,outer,bits):
    """Only PR115 literal_zero vs PR118 literal_expression in the observed lane."""
    require(a.get("family")=="literal_zero" and a.get("relation")=="statement_local_constant_conversion_candidate"
            and a.get("permanent_constant")==b.get("permanent_constant")=="not_inferred"
            and a.get("potential_pairs")==b.get("potential_pairs")==0
            and a.get("value")==0 and type(a.get("value")) is int
            and a.get("leaf_width")==32 and h.get("lhs_type")==h.get("rhs_type")=="logic[31:0]"
            and a.get("target",{}).get("declared_type")=="logic[31:0][31:0]"
            and len(outer)==1 and bits==list(range(32))
            and b.get("source_type")=="bit[31:0]" and b.get("result_type")=="logic[31:0]"
            and b.get("family")=="literal_expression" and b.get("width")==32
            and b.get("coordinate_space")=="expression_relative"
            and b.get("state_map")=={"0":"0","1":"1"}
            and b.get("source_values_lsb_first")==["0"]*32,
            "unsupported_local_vector_comparison")
    av=a.get("values_lsb_first");bv=b.get("result_values_lsb_first")
    require(exact_ints(av,[0]*32) and bv==["0"]*32,"local_vector_disagreement")
    return {"scope":"same_occurrence_binary_local_literal_vector",
            "producers":["pr115","pr118"],"coordinate_mapping":"expression_lsb_first_to_selected_target_lane",
            "positions_compared":32,"values_lsb_first":list(av),
            "semantic_equivalence":"not_proven","permanent_constant":"not_inferred"}


def reconcile(ast,residual,census,index,graph,reports):
    require(isinstance(reports,dict) and 0<len(reports)<=MAX_REPORTS,"report_budget")
    require(residual.get("exact_replay") is True and census.get("historical_replay_exact") is True
            and census.get("complete_within_scope") is True,"historical_replay_required")
    require(index.get("top")==graph.get("top")==TOP
            and index.get("source_fingerprint")==graph.get("source_fingerprint"),"reference_identity_disagreement")
    ids=residual["residual_ids"];recovered=residual["recovered_ids"]
    require(isinstance(ids,list) and isinstance(recovered,list)
            and all(type(i) is int and i>=0 for i in ids+recovered)
            and ids==sorted(set(ids)) and len(recovered)==len(set(recovered))
            and len(ids)+len(recovered)<=MAX_ROWS and not set(ids)&set(recovered),"invalid_residual_partition")
    historical={r["assignment_id"]:r for r in residual["rows"]}
    require(len(historical)==len(residual["rows"])==len(ids) and set(historical)==set(ids),"residual_row_partition")
    flat=graph["bit_dependency_graph"]["items"];access=graph["bit_accesses"]["items"]
    require(len(flat)==len(access)<=MAX_ROWS and all(i<len(flat) for i in ids+recovered),"flat_identity_disagreement")
    supported={i for i,r in enumerate(flat) if r.get("coverage")=="assignment_local_position_candidates"}
    require(not supported&set(ids+recovered) and supported|set(ids+recovered)==set(range(len(flat)))
            and all(r.get("coverage") in ("assignment_local_position_candidates","partial") for r in flat),
            "historical_inventory_partition")
    edge_ids=set()
    for e in graph["bit_dependency_graph"]["edges"]:
        i=e.get("assignment_id")
        require(type(i) is int and 0<=i<len(flat),"invalid_historical_edge_identity")
        edge_ids.add(i)
    require(not edge_ids&set(ids),"historical_residual_has_edges")
    sites=census["items"]
    require(len(sites)<=MAX_ROWS and len({r["ast_path"] for r in sites})==len(sites),"occurrence_budget_or_duplicate")
    require(all(r["flat_assignment_id"] is None or type(r["flat_assignment_id"]) is int for r in sites),
            "invalid_capture_identity")
    by_path={r["ast_path"]:r for r in sites}
    by_id={r["flat_assignment_id"]:r for r in sites if r["flat_assignment_id"] is not None}
    require(len(by_id)==sum(r["flat_assignment_id"] is not None for r in sites)
            and set(by_id)==set(range(len(flat))),"capture_partition_disagreement")
    classifications=Counter(r["classification"] for r in sites)
    require(dict(classifications)==census["counts"]["classification"] and classifications["captured"]==len(flat)
            and census["counts"]["ast_occurrences"]==len(sites),"capture_classification_disagreement")
    require(all((r["flat_assignment_id"] is not None)==(r["classification"]=="captured")
                for r in sites),"capture_classification_identity_disagreement")
    types=Types(ast);require(not types.truncated,"core_type_inventory_budget")
    declarations={}
    for s in index["signals"]:
        path=s.get("path") or s["instance_path"]+"."+s["name"]
        if path in declarations:require(declarations[path]==s["type"],"ambiguous_declaration")
        declarations[path]=s["type"]
    matrices={i:{} for i in ids};producer_info={};total_rows=0
    for name,report in reports.items():
        require(isinstance(name,str) and re.fullmatch(r"pr[0-9]{2,3}",name),"invalid_producer")
        require(report.get("schema_version")==1 and report.get("counts",{}).get("truncated") is False
                and report.get("design_coverage")=="not_measured" and report.get("functional_influence")=="not_proven"
                and report.get("historical_graph_promoted",False) is False
                and report.get("new_historical_edges",0)==0,"producer_scope_disagreement")
        items=report["items"];total_rows+=len(items)
        require(total_rows<=MAX_ROWS,"producer_row_budget")
        require(len(json.dumps(report,ensure_ascii=True,allow_nan=False).encode())<=MAX_BYTES,"producer_byte_budget")
        counts=report["counts"]
        require(counts["roots"]==len(items) and counts["supported"]==sum("candidate" in r for r in items)
                and counts["partial"]==sum("candidate" not in r for r in items),"producer_count_disagreement")
        selected={};seen=set();outside=Counter()
        for pos,row in enumerate(items):
            i=row["flat_assignment_id"]
            require(i is None or (type(i) is int and 0<=i<len(flat)),"invalid_producer_assignment_id")
            site=by_path.get(row.get("ast_path")) if "ast_path" in row else by_id.get(i)
            require(site is not None and site["flat_assignment_id"]==i and site["ast_path"] not in seen,
                    "missing_or_duplicate_producer_occurrence")
            seen.add(site["ast_path"])
            require(row["instance"]==site["instance"] and row.get("source",row.get("source_location"))==site["source"],
                    "producer_occurrence_disagreement")
            if "ast_path" in row:
                require(row["context"]==site["context"] and row["historical_status"]==site["historical_status"]
                        and row["historical_residual"] is (i in historical),"producer_capture_disagreement")
            else:
                require(i in historical,"legacy_row_outside_residual_scope")
                h=historical[i]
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
            if i not in historical:
                cls=site["classification"] if i is None else ("historically_flat_supported" if i in supported else "historically_recovered")
                outside[(cls,receipt["status"])]+=1
                continue
            h=historical[i]
            require(i not in selected and site["historical_status"]=="captured"
                    and h["instance"]==site["instance"] and h["source_location"]==site["source"],
                    "residual_producer_occurrence_disagreement")
            selected[i]=receipt
        producer_info[name]={"scope":report["scope"],"report_sha256":digest(report),
            "rows_total":len(items),"rows_outside_residual_inventory":len(items)-len(selected),
            "outside_partition":[{"classification":k,"status":s,"count":v} for (k,s),v in sorted(outside.items())]}
        for i in ids:matrices[i][name]=selected.get(i,{"status":"not_observed_in_producer"})
    entries=[];writers=defaultdict(list);states=Counter();destination_cost=0
    comparison_positions=0
    for i in ids:
        h=historical[i];site=by_id[i];f=flat[i];a=access[i]
        require(f["assignment_id"]==i and f["coverage"]=="partial" and f["edge_count"]==0
                and f["constant_target_bits"]==[] and f["target"]==a["target"]==h["target"]
                and site["historical_status"]=="captured" and site["instance"]==h["instance"]
                and site["source"]==h["source_location"],"historical_residual_disagreement")
        require(site["context"]==(h["procedure_kind"] or h["assignment_kind"]),"historical_context_disagreement")
        node=at_pointer(ast,site["ast_path"])
        require(node.get("kind")=="Assignment" and node.get("left",{}).get("type")==h["lhs_type"]
                and node.get("right",{}).get("type")==h["rhs_type"],"historical_ast_type_disagreement")
        typ=declarations.get(h["target"]);outer,bits,canonical=target_coordinates(typ,a["target_selection"],types)
        cells=matrices[i];good=[name for name,receipt in cells.items() if receipt["status"]=="candidate"]
        bindings={}
        for name in good:
            row=reports[name]["items"][cells[name]["row_index"]]
            try:
                bindings[name]=candidate_target(name,row,h,typ,outer,bits,canonical)
            except ValueError as exc:
                raise ValueError(f"{name} residual {i}: {exc}") from exc
        comparison=None
        if set(good)=={"pr115","pr118"}:
            ca,cb=(reports[n]["items"][cells[n]["row_index"]]["candidate"] for n in ("pr115","pr118"))
            try:
                comparison=compare_local_vectors(ca,cb,h,outer,bits)
            except ValueError as exc:
                raise ValueError(f"PR115/118 residual {i}: {exc}") from exc
            state="multiple_candidates_local_value_agreement";comparison_positions+=comparison["positions_compared"]
        else:state="single_candidate" if len(good)==1 else "unresolved_multiple_candidates" if good else "uncharacterized"
        states[state]+=1
        destination_cost+=len(bits)
        require(destination_cost<=MAX_DESTINATIONS,"destination_coordinate_budget")
        for bit in bits:writers[h["target"],tuple(outer),bit].append(i)
        entries.append({"assignment_id":i,"ast_path":site["ast_path"],"instance":h["instance"],"context":site["context"],
                        "historical":deepcopy(h),"target":{"signal":h["target"],"declared_type":typ,
                        "canonical_type":canonical,"outer_packed_indices":outer,"bits_lsb_first":bits},
                        "producer_states":cells,"candidate_producers":good,"target_bindings":bindings,
                        "comparison":comparison,"status":state})
    overlaps=[{"signal":s,"outer_packed_indices":list(o),"bit":b,"assignment_ids":v,
               "status":"multiple_residual_occurrences_not_writer_conflict"}
              for (s,o,b),v in sorted(writers.items()) if len(v)>1]
    cell_counts=Counter(c["status"] for m in matrices.values() for c in m.values())
    omitted=[{"ast_path":s["ast_path"],"instance":s["instance"],"source":deepcopy(s["source"]),
              "context":s["context"],"classification":s["classification"],
              "call_argument_selection":s["call_argument_selection"]} for s in sites if s["flat_assignment_id"] is None]
    return {"schema_version":1,"scope":"historical_pr95_core_candidate_consolidation","top":TOP,
            "source_fingerprint":index["source_fingerprint"],"producer_reports":producer_info,
            "counts":{"residual_ids":len(ids),"producer_count":len(reports),"matrix_cells":sum(cell_counts.values()),
                "cell_states":dict(cell_counts),"residual_states":dict(states),
                "producer_rows_total":total_rows,"producer_rows_outside_inventory":sum(x["rows_outside_residual_inventory"] for x in producer_info.values()),
                "local_vector_positions_compared":comparison_positions,
                "destination_positions_with_occurrence_multiplicity":destination_cost,
                "distinct_destination_coordinates":len(writers),"overlapping_destination_coordinates":len(overlaps)},
            "rows":entries,"destination_overlaps":overlaps,"capture_counts":deepcopy(census["counts"]),
            "inventory_partition":{"flat_supported_ids":sorted(supported),"historically_recovered_ids":sorted(recovered),
                "residual_ids":list(ids),"uncaptured_occurrences":omitted},
            "scope_exclusions":{"outside_pr95_inventory":"not_audited_for_semantic_completeness",
                "multiple_producer_semantic_comparison":"only_pr115_pr118_local_zero_vector",
                "writer_completeness":"not_proven","guard_feasibility":"not_proven","timing":"not_proven",
                "functional_influence":"not_proven","design_coverage":"not_measured","rtl_equivalence":"not_performed"},
            "historical_graph_promoted":False,"new_historical_edges":0}


def audit_consolidated(ast,index,graph,producers):
    """Read-only replay of every producer on the same input objects."""
    before=digest([ast,index,graph])
    residual=audit_residuals(ast,index,graph);census=audit_capture(ast,index,graph)
    require(digest([ast,index,graph])==before,"reference_mutated")
    reports={}
    for name,fn in producers.items():
        reports[name]=json.loads(json.dumps(fn(ast,index,graph),allow_nan=False))
        require(digest([ast,index,graph])==before,"reference_mutated_by_"+name)
    result=reconcile(ast,residual,census,index,graph,reports)
    require(digest([ast,index,graph])==before,"reference_mutated_by_consolidation")
    return result,residual,census,reports
