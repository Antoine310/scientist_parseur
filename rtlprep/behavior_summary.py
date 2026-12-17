"""Small, source-linked local NBA summaries for a selected target."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from .native_ledger import require
from .operator_lookup import encode
from .parameter_flow import parameter_flow

OPS = {"BinaryXor": "^", "BinaryAnd": "&", "BinaryOr": "|"}
SCOPE = ("Binary inputs. Local NBA order only. Last means last scheduled write on this path. "
         "No local write does not prove retention. No feasibility or cross-process guarantee.")


class Unavailable(ValueError):
    """The selected record cannot safely be rendered in this notation."""


def _name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z_$][a-zA-Z0-9_$]*(?:\[-?\d+\])?"
                                                     r"(?:\.[a-zA-Z_$][a-zA-Z0-9_$]*(?:\[-?\d+\])?)*", value):
        raise Unavailable("unsupported_name")
    return value


def _loc(loc):
    if not loc or not loc.get("file") or not loc.get("line"):
        raise Unavailable("missing_location")
    return json.dumps(loc["file"])+":"+str(loc["line"])


def _write(write):
    rhs = write["rhs"]
    if rhs["kind"] != "parameter_bitwise":
        raise Unavailable(rhs.get("reason", "unsupported_rhs"))
    operands = []
    for arg in rhs["operands"]:
        if arg["kind"] == "signal":
            operands.append(_name(arg["path"]))
        else:
            p = arg["parameter"]
            cast = " -> "+arg["type"] if arg["conversion"] else ""
            operands.append(f'{_name(p["instance"])}.{_name(p["name"])}'
                            f'[{p["type"]}{cast}, bits={p["bits"]}, '
                            f'decl={_loc(p["declaration"])}, init={_loc(p["initializer"])}]')
    expression = (" "+OPS[rhs["operator"]]+" ").join(operands)
    return f'W{write["order"]} = {expression} @ {_loc(rhs["location"])}:{rhs["location"]["column"]}'


def _render(item):
    if item["coverage"] != "syntactic_paths_supported":
        raise Unavailable(item.get("reason", "partial_process"))
    if len(item["events"]) != 1:
        raise Unavailable("multiple_events")
    edge, = item["events"]
    header = f'{edge["edge"]} {_name(edge["signal"])} @ {_loc(item["source"])}'
    definitions, alternatives = {}, []
    require(item["path_count"] == len(item["paths"]) > 0, "missing paths")
    for path in item["paths"]:
        writes = path["writes_in_execution_order"]
        require(path["write_count"] == len(writes) and
                path["last_nonblocking_write"] == (writes[-1] if writes else None), "write drift")
        guards = []
        for guard in path["guards"]:
            cond = guard["condition"]
            if cond["kind"] != "signal":
                raise Unavailable("unsupported_guard")
            prefix = {"then": "", "else": "!"}[guard["branch"]]
            guards.append(prefix+_name(cond["path"]))
        seq = []
        for write in path["writes_in_execution_order"]:
            order = write["order"]
            text = _write(write)
            require(definitions.setdefault(order, text) == text, "conflicting write")
            seq.append(f"W{order}")
        condition = " && ".join(guards) or "always"
        action = (" then ".join(seq)+" | last "+seq[-1]) if seq else "no local write"
        alternatives.append(f"If {condition} => {action}")
    return "\n".join([header, *(definitions[k] for k in sorted(definitions)), *alternatives])


def summarize(view: dict, target: str) -> dict:
    """Select one complete local writer from a trusted parameter_flow_v1 result."""
    require(view.get("schema") == "parameter_flow_v1" and isinstance(target, str)
            and bool(target.strip()), "schema or target")
    matches = [i for i in view["items"] if i["target"] == target]
    result = dict(schema="local_nba_summary_v1", target=target, scope=SCOPE,
                  view_sha256=sha256(encode(view)).hexdigest(), matching_items=len(matches))
    counts = view["counts"]
    if view["identity_policy"] != "exact_semantic_address":
        return dict(result, status="unproven_identity")
    if counts["truncated"] or counts["partial_processes"] or counts["unresolved_target_assignments"]:
        return dict(result, status="incomplete_inventory")
    if not matches:
        return dict(result, status="not_in_view")
    if len(matches) != 1:
        return dict(result, status="multiple_writers")
    try:
        text = _render(matches[0])
    except Unavailable as exc:
        return dict(result, status="unsupported", reason=str(exc))
    response = dict(result, status="local_paths", process=matches[0]["process"], text=text)
    if len(encode(response)) > 65536:
        return dict(result, status="summary_limit")
    return response


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ast", type=Path)
    parser.add_argument("--top", required=True)
    parser.add_argument("--target", required=True)
    args = parser.parse_args()
    flow = parameter_flow(json.loads(args.ast.read_bytes()), expected_top=args.top)
    print(json.dumps(summarize(flow, args.target), ensure_ascii=False, indent=2))
