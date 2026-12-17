"""Independent reader for the frozen O8-C panel. No imports from the summarizer or flow."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

from rtlprep.offline_tokens import RANK_SHA, tokenizer
from scripts.o8_simulation import simulate

ROOT = Path(__file__).resolve().parents[1]/"benchmarks"
PINS = {
    "off": "5d1aef7094860d8e63b6020cc464baf06c4f2228f3839ac4a4d63a14ecf6ff5f",
    "on": "4246bc5e54ec15220f1ef60da1ea8de5ddd3faf3bed754fe54727eaa026c6a18",
    "lanes": "dca8696775179570142f940b1b75958f18a19df31fa212778d0a64233289925d",
}


def source(key):
    raw = (ROOT/("o8c/lanes.sv" if key == "lanes" else "o8a/design.sv")).read_bytes()
    if key == "on":
        raw = raw.replace(b"EXTRA = 0", b"EXTRA = 1")
    assert sha256(raw).hexdigest() == PINS[key]
    return raw


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def oracle(key):
    if key == "lanes":
        return {"lanes.a": ("1110", 1), "lanes.b": ("0011", 12)}
    expected = {"audit_top.a.cell_i": ("1", 8), "audit_top.b.cell_i": ("1", 8)}
    if key == "on":
        expected["audit_top.optional_lane.spare"] = ("0", 1)
    return expected


def parse(name, text, mask, init):
    vector = len(mask) == 4
    filename = '"lanes.sv"' if vector else '"design.sv"'
    edge = "NegEdge" if vector else "PosEdge"
    signal, param, types = (("data", "MASK", "logic signed[3:0] -> logic[3:0]")
                            if vector else ("d", "INV", "bit -> logic"))
    header, *lines = text.splitlines()
    assert header == f"{edge} {name}.clk @ {filename}:3"
    operations = {}
    for index, (op, loc) in enumerate([("^", "4:13"), ("&", "5:16")][:1+int(vector)], 1):
        left, right = lines.pop(0).split(" @ ")
        assert right == filename+":"+loc
        prefix, metadata = left.split("[", 1)
        ident, eq, arg, operator, parameter = prefix.split()
        assert (ident, eq, arg, operator, parameter) == (
            "W"+str(index), "=", name+"."+signal, op, name+"."+param)
        assert metadata == f"{types}, bits={mask}, decl={filename}:1, init={filename}:{init}]"
        operations[ident] = (operator, int(metadata.split("bits=")[1].split(",")[0], 2))

    guards = [name+".en"] + ([name+".clear"] if vector else [])
    routes = {}
    for line in lines:
        test, action = line.split(" => ")
        assert test.startswith("If ")
        terms = test[3:].split(" && ")
        state = []
        for term, expected in zip(terms, guards, strict=True):
            assert term in (expected, "!"+expected)
            state.append(int(term == expected))
        code = tuple(state)
        assert code not in routes
        if action == "no local write":
            sequence = []
        else:
            writes, last = action.split(" | last ")
            sequence = writes.split(" then ")
            assert sequence[-1] == last
        wanted = [label for label, active in zip(("W1", "W2"), code) if active]
        assert sequence == wanted
        routes[code] = [operations[label] for label in sequence]
    assert set(routes) == set(product((0, 1), repeat=len(guards)))
    return routes


def compare(key, summaries, lines):
    expected = oracle(key)
    by_target = {s["target"]: s for s in summaries}
    assert len(by_target) == len(summaries) == len(expected)+1
    absent = by_target.pop(("lanes" if key == "lanes" else "audit_top")+".ghost")
    assert absent["status"] == "not_in_view" and "text" not in absent
    routes, pending = {}, set()
    for name, (mask, init) in expected.items():
        row = by_target[name+".q"]
        assert row["status"] == "local_paths" and row["matching_items"] == 1
        assert "No local write does not prove retention" in row["scope"]
        routes[name] = parse(name, row["text"], mask, init)
        pending.update(product([name], (0, 1), range(2 if key == "lanes" else 1), range(1 << len(mask))))
    no_write = 0
    for line in lines:
        tag, name, *values = line.split()
        assert tag == "OBS"
        en, clear, data, before, after = map(int, values)
        case = name, en, clear, data
        assert case in pending
        pending.remove(case)
        mask = expected[name][0]
        assert 0 <= before < 1 << len(mask)
        seq = routes[name][(en, clear) if key == "lanes" else (en,)]
        value = before
        for op, operand in seq:
            value = (data ^ operand) if op == "^" else (data & operand)
        # Separate binary reference, bit by bit, with clear taking priority.
        if en or clear:
            reference = sum((d == "1" and m == "1" if clear else d != m) << bit
                            for bit, (d, m) in enumerate(zip(reversed(format(data, f"0{len(mask)}b")),
                                                            reversed(mask), strict=True)))
        else:
            no_write += 1
            reference = before  # Only an observation on this single-writer fixture.
        assert value == reference == after, case
    assert not pending
    return dict(observed=len(lines), no_local_write=no_write,
                paths=sum(map(len, routes.values())), lines=lines)


def measure(key, raw, summaries, view, enc):
    digest = sha256(canonical(view).encode()).hexdigest()
    costs = {}
    for s in summaries:
        assert s["view_sha256"] == digest
        if s["status"] == "not_in_view":
            continue
        name = s["target"]
        item, = [i for i in view["items"] if i["target"] == name]
        assert item["process"] == s["process"]
        question = (f"For {name} with binary inputs, identify the clock edge, guarded writes, "
                    "effective parameter bits, last local write for each branch and source lines. "
                    "Do not infer global retention.\n\n")
        arms = dict(F="\n".join(f"{i} {line}" for i, line in enumerate(raw.decode().splitlines(), 1)),
                    J=canonical(dict(item=item, qualification=view["qualification"], caveat=view["caveat"],
                                     scope=view["scope"], schema=view["schema"], view_sha256=digest)),
                    S=canonical(s))
        costs[name] = {}
        for arm, body in arms.items():
            message = question+body
            costs[name][arm] = dict(input_tokens=len(enc.encode_ordinary(message)),
                                    message_sha256=sha256(message.encode()).hexdigest())
    return costs


def audit(folder, ranks):
    enc = tokenizer(ranks)
    flows = json.loads((folder/"decisions.json").read_bytes())
    reports = json.loads((folder/"summaries.json").read_bytes())
    assert flows.keys() == reports.keys() == PINS.keys()
    results = {}
    for key, pin in PINS.items():
        assert reports[key]["rtl_sha256"] == flows[key]["rtl_sha256"] == pin
        raw = source(key)
        responses = reports[key]["summaries"]
        result = compare(key, responses, simulate(key, raw))
        result["costs"] = measure(key, raw, responses, flows[key]["flow"], enc)
        results[key] = result
    return dict(profiles=results, tokenizer="cl100k_base", ranks_sha256=RANK_SHA)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(audit(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True))
