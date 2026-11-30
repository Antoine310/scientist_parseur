"""PR132: explicit local knowledge boundaries, not a transitive proof engine.

Strict mode returns only typed local candidates and stopping reasons.
Exploratory mode adds a separate, one-hop signal-level hint page from the
exact bound historical graph. Hints never extend typed relations.
"""
from collections import defaultdict
from copy import deepcopy

from .knowledge_query import CHANNELS, LIMITS, records, require, string, nat
from .census_query import MAX_GRAPH_BYTES, _load, _compact_bytes

MODES = ("strict", "exploratory")
MAX_PAGE = 100
MAX_RESPONSE_BYTES = 256 * 1024
MAX_GRAPH_NODES = 100000
MAX_GRAPH_EDGES = 200000
SCOPE = "local_knowledge_frontier"
EDGE_KINDS = {"data", "control", "event", "port_input", "port_output"}


def load_bound_graph(path, snapshot):
    graph, digest = _load(path, MAX_GRAPH_BYTES)
    check_binding(snapshot, graph, digest)
    return graph, digest


def check_binding(snapshot, graph, digest):
    require(isinstance(graph,dict) and type(graph.get("schema_version")) is int
            and graph["schema_version"]==1 and graph.get("top")==snapshot["top"]
            and graph.get("source_fingerprint")==snapshot["source_fingerprint"]
            and digest==snapshot["input_sha256"]["rtl_dependencies.json"],
            "frontier graph provenance mismatch")


def root_record(snapshot,category,assignment_id,target,outer_index):
    channel=snapshot["channels"].get(category)
    if channel is None:
        return "not_published","channel_not_published",None
    report=channel["report"]
    if category=="selection_composition":
        matches=[r for r in records(category,report) if r["assignment_id"]==assignment_id]
        require(len(matches)<=1,"duplicate frontier occurrence")
        if not matches:
            return "unknown","assignment_not_observed_in_channel",None
        row=matches[0]
        if row["status"]=="refused":
            return "refused","producer_refused",row
    else:
        if target!=report["target"]:
            return "unknown","outside_explicit_packed_target",None
        if outer_index in report["unobserved_lanes"]:
            return "unknown","unobserved_lane_not_hold",None
        if outer_index not in report["observed_lanes"]:
            return "unknown","outside_reported_lane_domain",None
        matches=[r for r in records(category,report) if r["outer_index"]==outer_index]
        require(len(matches)==1,"packed lane occurrence disagreement")
        row=matches[0]
    return "characterized_local_candidate","local_model_only",row


def local_frontiers(category,record):
    if record is None or record["status"]!="candidate":
        return []
    p=record["payload"];out=[]
    def add(signal,outer,bits,role,reason,eligible,**extra):
        out.append({"frontier_id":len(out),"signal":signal,"outer_packed_indices":outer,
                    "bits_lsb_first":bits,"role":role,"stop_reason":reason,
                    "exploration_eligible":eligible,**extra})
    if category=="selection_composition":
        grouped=defaultdict(set)
        for pair in p["candidate"]["pairs"]:
            key=(pair["source"],tuple(pair["source_packed_indices"]),pair["role"])
            grouped[key].add(pair["source_bit"])
        for (signal,outer,role),bits in sorted(grouped.items()):
            add(signal,list(outer),sorted(bits),role,"local_coordinate_scope_end",True)
    else:
        # Keep valuation indices so the union of possible actions is never
        # mistaken for simultaneous writes or a feasible combined path.
        actions=defaultdict(list)
        for i,row in enumerate(p["truth_table"]):
            a=row["action"];actions[(a["kind"],a.get("source"))].append(i)
        for (kind,source),indices in sorted(actions.items()):
            if kind=="sampled_word":
                add(source,[],list(range(32)),"sampled_word","event_local_sample_boundary",True,
                    valuation_indices=indices)
            elif kind=="local_hold":
                add(p["target"],[p["outer_index"]],list(range(32)),"previous_word",
                    "previous_value_not_traversed",False,valuation_indices=indices)
            else:
                require(kind=="local_zero","unexpected local action")
                add(None,[p["outer_index"]],list(range(32)),"local_zero",
                    "local_constant_not_permanent",False,valuation_indices=indices,value=0)
        for coord in p["guard_coordinates"]:
            add(coord["signal"],[],[coord["bit"]],"guard","guard_feasibility_not_proven",True)
        for ev in p["events"]:
            add(ev["signal"],[],None,"event","event_not_data_or_clock_proof",False,edge=ev["edge"])
    return out


def structural_hints(graph,frontiers):
    """Only direct incoming stored signal edges; no traversal or bit lifting."""
    nodes=graph.get("nodes");edges=graph.get("edges")
    require(isinstance(nodes,list) and len(nodes)<=MAX_GRAPH_NODES
            and all(string(n,1024) for n in nodes) and len(set(nodes))==len(nodes),
            "invalid frontier graph nodes")
    require(isinstance(edges,list) and len(edges)<=MAX_GRAPH_EDGES,"frontier graph edge budget")
    known=set(nodes);targets=defaultdict(list)
    for f in frontiers:
        if f["exploration_eligible"]:
            require(f["signal"] in known,"frontier endpoint not in bound graph")
            targets[f["signal"]].append(f["frontier_id"])
    hints=[];seen=set()
    for i,e in enumerate(edges):
        require(isinstance(e,dict) and isinstance(e.get("source"),str)
                and isinstance(e.get("target"),str) and e["source"] in known and e["target"] in known
                and e.get("kind") in EDGE_KINDS and type(e.get("sequential")) is bool,
                "malformed historical edge")
        if e["target"] not in targets:
            continue
        require(i not in seen,"duplicate hint edge ordinal");seen.add(i)
        # Event links are not data. Sequential and port links remain hints,
        # not crossings of proved time or hierarchy domains.
        reason=("event_edge_not_data" if e["kind"]=="event" else
                "sequential_edge_not_cycle_proof" if e["sequential"] else
                "port_binding_not_coordinate_proof" if e["kind"] in ("port_input","port_output") else
                "signal_level_not_coordinate_proof")
        hints.append({"historical_edge_ordinal":i,"frontier_ids":targets[e["target"]],
                      "edge":e,"status":"structural_hint_only","stop_reason":reason,
                      "coordinate_mapping":None,"guaranteed_cycles":None})
    return hints


def query_frontier(snapshot,*,mode,category,assignment_id=None,target=None,outer_index=None,
                   graph=None,graph_sha256=None,limit=20,offset=0):
    """Caller supplies an admitted snapshot and, optionally, bound parsed graph.

    CLI/MCP bind graph bytes at admission; this in-memory API does not
    authenticate callers or recompute a file digest from a parsed object.
    """
    require(mode in MODES,"explicit frontier mode required")
    require(category in CHANNELS,"unknown frontier category")
    if category=="selection_composition":
        require(nat(assignment_id) and target is None and outer_index is None,
                "selection frontier requires assignment_id only")
    else:
        require(assignment_id is None and string(target,1024) and nat(outer_index,31),
                "packed frontier requires exact target and outer_index")
    require(type(limit) is int and 1<=limit<=MAX_PAGE and nat(offset),"invalid frontier pagination")
    require((graph is None)==(graph_sha256 is None),"incomplete graph binding")
    if graph is not None:
        check_binding(snapshot,graph,graph_sha256)
    status,reason,record=root_record(snapshot,category,assignment_id,target,outer_index)
    frontiers=local_frontiers(category,record)
    channel=snapshot["channels"].get(category)
    state="disabled_in_strict_mode";total=None;items=[];next_offset=None
    if mode=="exploratory":
        if status!="characterized_local_candidate":
            state="no_characterized_root"
        elif not any(f["exploration_eligible"] for f in frontiers):
            state="no_eligible_frontier"
        elif graph is None:
            state="graph_not_configured"
        else:
            hints=structural_hints(graph,frontiers)
            total=len(hints);items=hints[offset:offset+limit]
            next_offset=offset+limit if offset+limit<total else None
            state="published_signal_level_hints"
    result={"schema_version":1,"scope":SCOPE,"mode":mode,"category":category,
            "query":{"assignment_id":assignment_id,"target":target,"outer_index":outer_index},
            "root_status":status,"stop_reason":reason,"record":record,"frontiers":frontiers,
            "producer":channel["producer"] if channel else None,
            "report_sha256":channel["report_sha256"] if channel else None,
            "top":snapshot["top"],"source_fingerprint":snapshot["source_fingerprint"],
            "input_sha256":snapshot["input_sha256"],"limits":dict(LIMITS),
            "origin":"stored_local_candidates_not_reexecuted",
            "current_sources":"not_checked_by_query",
            "integrity":"structural_and_digest_check_not_authentication",
            "typed_composition":"not_performed","transitive_traversal":"not_performed",
            "structural_hints":{"status":state,"total":total,"offset":offset,
                                "next_offset":next_offset,"items":items}}
    require(len(_compact_bytes(result))<=MAX_RESPONSE_BYTES,"frontier response byte budget; reduce limit")
    return deepcopy(result)
