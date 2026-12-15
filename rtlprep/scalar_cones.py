"""Bounded binary cones across exact scalar ports and continuous copies."""
from .capture_omissions import at
from .completeness import measure
from .completeness_reference import digest
from .dynamic_conversion_candidates import require
from .instance_identity import LOOP_NAME, instance_catalog
from .sampled_nba import read_bit
from .symbols import SignalResolver


def connect(drivers, target, source, inverted, occurrence):
    require(target not in drivers, "multiple_scalar_drivers")
    drivers[target] = {"source": source, "inverted": inverted, "occurrence": occurrence}


def compose(drivers, leaves, target):
    steps, seen = [], set()
    name, inverted = target, False
    while name in drivers:
        require(name not in seen, "combinational_cycle")
        require(len(steps) < 64, "scalar_cone_depth")
        seen.add(name)
        step = drivers[name]
        inverted ^= step["inverted"]
        steps.append({"target": name, **step})
        name = step["source"]
    require(name in leaves, "unresolved_scalar_leaf")
    return {"source": name, "inverted": inverted, "steps_from_target": steps}


def evaluate(cone, values):
    return read_bit(values, cone["source"]) ^ int(cone["inverted"])


def extract(ast, top, configuration_id, normalize):
    report, views = measure(ast, top, configuration_id, normalize, structural_details=True)
    require(not report["view_errors"] and not report["opaque_scopes"] and
            not report["unmatched_view_occurrences"], "unavailable_scalar_views")
    resolver = SignalResolver(ast, views["index"])
    catalog = instance_catalog(ast)
    rows = {r["ast_path"]: r for r in report["items"] if not r["outside_reason"]}
    drivers, signals, inputs, registers = {}, set(), set(), set()
    processes = []
    for path, row in rows.items():
        if row["family"] != "instance":
            continue
        node = at(ast, path)
        owner = catalog[id(node)][0]
        require(LOOP_NAME.fullmatch(node["name"]), "escaped_instance_name")
        for member in node["body"]["members"]:
            kind, name = member["kind"], member.get("name")
            if kind in ("Net", "Variable", "Port"):
                require(LOOP_NAME.fullmatch(name) and member.get("type") == "logic"
                        and "initializer" not in member, "unsupported_scalar_declaration")
                signal = owner + "." + name
                if kind == "Port":
                    require(member["direction"] in ("In", "Out"), "unsupported_port_mode")
                    if owner == top and member["direction"] == "In":
                        inputs.add(signal)
                else:
                    require(signal not in signals and (kind == "Variable" or
                            member["netType"]["name"] == "wire"), "non_unique_or_resolved_net")
                    signals.add(signal)
            elif kind == "ProceduralBlock":
                require(member["procedureKind"] == "AlwaysFF", "unsupported_process")
                processes.append(member)
            elif kind == "ContinuousAssign":
                require("delay" not in member and "strength" not in member, "nonideal_driver")
            else:
                require(kind == "Instance", "unsupported_scalar_member")
    require(len(processes) <= 1, "concurrent_processes")
    require(len(signals) <= 4096, "scalar_signal_budget")
    for path, row in rows.items():
        key = row["id"]
        if row["family"] == "connection":
            fact = views["structure"].get(key, {})
            bits = fact.get("actual_lsb_first", [])
            require(len(bits) == 1 and bits[0]["kind"] == "bit" and bits[0]["bit"] == 0
                    and not bits[0]["outer_packed_indices"], "need_scalar_connection")
            formal, actual = fact["instance"] + "." + fact["port"], bits[0]["signal"]
            dst, src = (formal, actual) if fact["direction"] == "In" else (actual, formal)
            connect(drivers, dst, src, False, key)
        elif row["family"] == "assignment":
            assignment = at(ast, path)
            owner = catalog[id(at(ast, row["instance_ast_path"]))][0]
            lhs, rhs = assignment["left"], assignment["right"]
            require(lhs["kind"] == "NamedValue" and "op" not in assignment and
                    "timingControl" not in assignment, "unsupported_scalar_write")
            target = resolver.resolve_exact(owner, lhs)
            require(target in signals, "unknown_scalar_target")
            if assignment.get("isNonBlocking") is True:
                require(len(processes) == 1, "missing_clocked_process")
                registers.add(target)
                continue
            require(at(ast, path.rsplit("/", 1)[0])["kind"] == "ContinuousAssign",
                    "procedural_blocking_write")
            inverted = rhs["kind"] == "UnaryOp" and rhs.get("op") == "BitwiseNot"
            operand = rhs["operand"] if inverted else rhs
            require(operand["kind"] == "NamedValue", "unsupported_scalar_rhs")
            connect(drivers, target, resolver.resolve_exact(owner, operand), inverted, key)
    leaves = inputs | registers
    require(not inputs & registers and not drivers.keys() & leaves and signals == drivers.keys() | leaves,
            "ambiguous_or_missing_driver")
    cones = {s: compose(drivers, leaves, s) for s in sorted(signals)}
    return {"configuration_id": configuration_id, "scope": "scalar_binary_copy_and_complement",
            "reference_population_sha256": report["reference_population_sha256"],
            "register_flow_sha256": digest(views["graph"]["register_flow"]),
            "inputs": sorted(inputs), "registers": sorted(registers), "cones": cones}, views
