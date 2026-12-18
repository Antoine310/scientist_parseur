"""One edge of the pinned four-bit relay. No general expression evaluator."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.q7_cases import PINS
from scripts.relay_order import check


def model(root):
    data = json.loads((root/"relay-map.json").read_bytes())
    tables = json.loads((root/"relay-order.json").read_bytes())
    require(data["files"] == {"relay.sv": PINS["relay"]} and tables == check(data), "receipt drift")
    ports = data["ports"]
    require(ports == {"relay."+p: "relay."+v for p, v in [
        ("a.clk", "clk"), ("a.x", "data"), ("a.y", "u"), ("a.take", "load"),
        ("a.clear", "wipe"), ("b.x", "u"), ("b.y", "v"), ("b.invert", "neg"),
        ("c.clk", "clk"), ("c.x", "v"), ("c.y", "result"), ("c.send", "fire")]},
        "relay wiring")
    comb = data["transform"]
    require(len(comb) == 2 and all(r["operator"] == "=" and r["lhs"] == ["y"]
            and r["timing"]["status"] == "always_comb" for r in comb.values())
            and {r["guards"][0]["arm"]: r["rhs"] for r in comb.values()}
            == {"yes": ["~", "x"], "no": ["x", "+", "4", "'d", "1"]}, "transform drift")
    actions = {}
    for instance, table in tables.items():
        writes = data["records"][instance]["decision"]["writes"]
        for bits, row in table["rows"].items():
            winner = row["winner"]
            rhs = writes[str(winner)]["rhs"] if winner is not None else []
            require(rhs in ([], ["x"], ["4", "'d", "0"]), "unsupported RHS")
            actions[instance, bits] = "keep" if not rhs else "sample" if rhs == ["x"] else "zero"

    def register(instance, controls, old, sample):
        bits = "".join(str(controls[ports[instance+"."+k]]) for k in tables[instance]["names"])
        return {"keep": old, "sample": sample, "zero": 0}[actions[instance, bits]]

    def step(u, result, data_in, flags):
        require(all(type(v) is int and 0 <= v < 16 for v in (u, result, data_in, flags)), "binary")
        controls = {"relay."+k: (flags >> i) & 1 for i, k in enumerate(("fire", "neg", "load", "wipe"))}

        def transform(value):
            return (~value if controls["relay.neg"] else value+1) & 15

        new = register("relay.a", controls, u, data_in)
        published = register("relay.c", controls, result, transform(u))
        return new, transform(new), published

    return step


def unpack(i):
    return i >> 12, (i >> 8) & 15, (i >> 4) & 15, i & 15


def reference(u, result, data, flags):
    captured = (u, data, 0, 0)[flags >> 2]
    values = range(15, -1, -1) if flags & 2 else [*range(1, 16), 0]
    return captured, values[captured], values[u] if flags & 1 else result


def compare(step):
    h = sha256()
    for i in range(65536):
        args = unpack(i)
        observed = step(*args)
        require(observed == reference(*args), f"transition {i}")
        h.update(bytes(observed))
    return dict(transitions=65536, sha256=h.hexdigest())


if __name__ == "__main__":
    print(json.dumps(compare(model(Path(sys.argv[1])/"rq-o8-views")), sort_keys=True))
