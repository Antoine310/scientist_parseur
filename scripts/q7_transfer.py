"""Public Q7 offline transfer pilot. No provider, network or model calls."""
from pathlib import Path
from rtlprep import (native_hierarchy, native_bindings, native_processes, native_branches,
                     native_spans, native_macro_events, native_register_bodies, native_identifiers,
                     native_member_origin, native_delivery, native_chains, native_crossings,
                     native_scopes, signal_context, process_events, nba_decisions)
from rtlprep.census_query import file_sha
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.operator_lookup import encode
from rtlprep.port_paths import PortPaths
from scripts.q7_cases import CASES, PINS

ROOT = Path(__file__).resolve().parents[1]/"benchmarks"/"q7"


def snapshot(top):
    source = ROOT/(top+".sv")
    assert file_sha(source) == PINS[top]
    design = Design(ROOT/(top+".json"), top, (source,), (), ())
    ref = census(design, ROOT)
    base = design, ROOT, ref
    ports = native_bindings.bindings(design, native_hierarchy.project(design), ref)
    processes = native_processes.processes(*base)
    writes = native_spans.project(*base, ("assignment",), native_spans.assignment, "native_write_spans_v1")
    branches = native_spans.project(*base, native_branches.FAMILIES, native_branches.branch, "native_branch_spans_v1")
    names = native_identifiers.identifiers(*base)
    members = native_member_origin.recover(*base, names)
    macro = native_macro_events.recover(*base, processes)
    bodies = native_register_bodies.bodies(*base, writes, processes, macro)
    delivery = native_delivery.build(ROOT, ref, names, members, writes, bodies)
    chains = native_chains.build(*base, writes, branches)
    crossings = native_crossings.build(*base, ports, chains)
    scopes = native_scopes.build(*base, writes, branches, processes, chains)
    view = signal_context.build(ROOT, ports, crossings, delivery, chains, branches, scopes)
    timed = process_events.build(ROOT, view, processes)
    return nba_decisions.build(ROOT, timed, processes, delivery)
