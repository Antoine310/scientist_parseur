"""Reconcile local paths with frozen truth tables and two historical views."""
from copy import deepcopy
import json

from rtlprep.dependencies import build_dependency_graph
from rtlprep.parameter_flow import parameter_flow
from scripts.check_o8_parameters import profiles


def verify(key, top, ast):
    graph = build_dependency_graph(ast, expected_top=top)
    view = parameter_flow(ast, expected_top=top)
    assert view["identity_policy"] == "exact_semantic_address"
    assert not view["counts"]["truncated"]
    historical = deepcopy(view["items"])
    for item in historical:
        for path in item["paths"]:
            for write in path["writes_in_execution_order"]:
                write["rhs"] = write["rhs"]["historical_rhs"]
            last = path["last_nonblocking_write"]
            if last and "historical_rhs" in last["rhs"]:
                last["rhs"] = last["rhs"]["historical_rhs"]
    assert historical == graph["register_flow"]["items"]
    lanes = key == "lanes"
    masks = ({"lanes.a": "1110", "lanes.b": "0011"} if lanes else
             {"audit_top.a.cell_i": "1", "audit_top.b.cell_i": "1"})
    if key == "on":
        masks["audit_top.optional_lane.spare"] = "0"
    expressions = graph["expressions"]["items"]
    sites = set()
    for item in view["items"]:
        name = item["target"].removesuffix(".q")
        mask = masks.pop(name)
        assert item["events"] == [dict(edge="NegEdge" if lanes else "PosEdge", signal=name+".clk")]
        table = ({"00": [], "01": [5], "10": [4], "11": [4, 5]} if lanes else {"0": [], "1": [4]})
        for path in item["paths"]:
            assert [g["condition"]["path"] for g in path["guards"]] == [
                name+"."+s for s in (("en", "clear") if lanes else ("en",))]
            code = "".join({"then": "1", "else": "0"}[g["branch"]] for g in path["guards"])
            writes = path["writes_in_execution_order"]
            assert [w["source"]["line"] for w in writes] == table.pop(code)
            assert path["last_nonblocking_write"] == (writes[-1] if writes else None)
            for write in writes:
                rhs = write["rhs"]
                line = write["source"]["line"]
                sites.add((item["target"], line))
                expr, = [e["expression"] for e in expressions
                         if e["target"] == item["target"] and e["source"] == write["source"]]
                assert rhs["operator"] == expr["operator"] == ("BinaryXor" if line == 4 else "BinaryAnd")
                data, constant = rhs["operands"]
                assert data["path"] == expr["left"]["path"] == name+(".data" if lanes else ".d")
                assert constant["conversion"] and expr["right"]["kind"] == "conversion"
                p = constant["parameter"]
                assert p["instance"] == name and p["bits"] == mask
                assert p["name"] == expr["right"]["operand"]["name"] == ("MASK" if lanes else "INV")
                assert rhs["shape"] == dict(width=len(mask), signed=False, four_state=True)
                assert rhs["historical_rhs"] == dict(kind="unknown", reason="condition_unresolved_symbol")
        assert not table
    assert not masks and len(sites) == len(expressions)
    return view


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps({key: dict(rtl_sha256=digest, flow=verify(key, top, ast))
                      for key, top, digest, ast in profiles()}, sort_keys=True))
