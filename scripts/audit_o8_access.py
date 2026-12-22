"""Reconcile O8-A observations with the pre-registered microcircuit oracle."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT/"benchmarks/o8a"
PIN = "5d1aef7094860d8e63b6020cc464baf06c4f2228f3839ac4a4d63a14ecf6ff5f"


def call(*args, status=0, cwd=ROOT):
    result = subprocess.run(args, cwd=cwd, timeout=30, capture_output=True, text=True)
    if result.returncode != status:
        raise ValueError(f"{args} returned {result.returncode}: {result.stderr[:500]}")
    return result


def check(index, graph, extra):
    expected = {"audit_top.a.cell_i": (8, "ca"), "audit_top.b.cell_i": (8, "cb")}
    if extra:
        expected["audit_top.optional_lane.spare"] = (18, "ca")
    leaves = [i for i in index["instances"] if i["module"] == "store_bit"]
    assert len(leaves) == len(expected) and {i["path"] for i in leaves} == expected.keys()
    assert index["source_fingerprint"] == graph["source_fingerprint"]
    bindings = graph["hierarchical_event_bindings"]["items"]
    flows = graph["register_flow"]["items"]
    assert len(flows) == len(expected)
    observations = []
    for leaf in sorted(leaves, key=lambda x: x["path"]):
        name = leaf["path"]
        line, clock = expected[name]
        assert leaf["source"]["line"] == line
        assert [(p["name"], p["direction"]) for p in leaf["ports"]] == [
            ("clk", "In"), ("en", "In"), ("d", "In"), ("q", "Out")]
        target = name+".clk"
        for _ in range(2 if line == 8 else 1):
            target, = [b["source"] for b in bindings if b["target"] == target]
        assert target == "audit_top."+clock
        flow, = [f for f in flows if f["target"] == name+".q"]
        assert flow["events"] == [dict(edge="PosEdge", signal=name+".clk")]
        yes, no = flow["paths"]
        assert yes["guards"] == [dict(kind="if", branch="then",
                                      condition=dict(kind="signal", path=name+".en"))]
        assert no["write_count"] == 0 and yes["write_count"] == 1
        write = yes["last_nonblocking_write"]
        assert write["source"]["line"] == 4
        item, = [e for e in graph["expressions"]["items"] if e["target"] == name+".q"]
        expr = item["expression"]
        assert expr["operator"] == "BinaryXor" and expr["left"]["path"] == name+".d"
        assert expr["right"]["operand"] == dict(kind="constant_reference", name="INV")
        observations.append(dict(instance=name, line=line, clock=target, flow_rhs=write["rhs"]))
    return observations


def rtlprep(folder, extra):
    cli = [sys.executable, "-m", "rtlprep"]
    dest = folder/"reports"
    call(*cli, "deps", folder/"design.json", "--out", dest)
    idx, deps = dest/"rtl_index.json", dest/"rtl_dependencies.json"
    leaves = check(json.loads(idx.read_bytes()), json.loads(deps.read_bytes()), extra)
    tree = json.loads(call(*cli, "query", idx, "tree").stdout)
    assert sorted(i["path"] for i in tree if i["module"] == "store_bit") == [
        item["instance"] for item in leaves]
    missing = call(*cli, "query", idx, "signal", "audit_top", "ghost", status=2)
    assert "Signal introuvable" in missing.stderr+missing.stdout
    trace = json.loads(call(*cli, "trace", deps, "fanout", "audit_top.mid", "--depth", "5").stdout)
    nodes = ["audit_top."+s for s in ("mid", "b.d", "b.cell_i.d", "b.cell_i.q", "b.q", "result")]
    assert not trace["truncated"]
    assert [(e["source"], e["target"]) for e in trace["edges"]] == list(zip(nodes, nodes[1:]))
    return dict(leaves=leaves, fanout=nodes, ghost_exit=2)


def kgraph(folder, binary):
    # External dependency in a dedicated venv, only used for the optional local comparison.
    db = folder/"comparison.db"
    assert call(binary, "--version", cwd=folder).stdout.strip() == "hdl-kgraph, version 2.5.0"
    call(binary, "build", ".", "--db", db, cwd=folder)

    def query(*args, status=0):
        return json.loads(call(binary, *args, "--db", db, "--json", status=status, cwd=folder).stdout)

    sites = query("query", "instances-of", "store_bit")
    assert sorted((r["instance_name"], r["line"]) for r in sites) == [("cell_i", 8), ("spare", 18)]
    assert query("query", "instances-of", "ghost", status=1) == []
    ports = call(binary.with_name("python"), "-I", "-c",
                 "import json;from pathlib import Path;from hdl_kgraph.storage.query import GraphQuery;"
                 "print(json.dumps(GraphQuery(Path('comparison.db')).port_map('store_bit',None)))",
                 cwd=folder)
    unit, = json.loads(ports.stdout)["units"]
    assert [(p["name"], p["direction"]) for p in unit["ports"]] == [
        ("clk", "input"), ("en", "input"), ("d", "input"), ("q", "output")]
    param, = unit["parameters"]
    assert param["name"] == "INV" and param["attrs"]["default"] == "0"
    driver, = query("query", "drivers", "mid")
    reader, = query("query", "drivers", "mid", "--readers")
    assert (driver["site"], reader["site"]) == ("audit_top.a", "audit_top.b")
    drivers = query("query", "drivers", "q")
    assert sorted((r["signal"], r["line"]) for r in drivers) == [("channel.q", 8), ("store_bit.q", 4)]
    return dict(sites=sites, unit=unit, driver=driver, reader=reader, drivers=drivers, ghost_exit=1,
                impact=query("impact", "store_bit"), clocks=query("query", "clock-domains"),
                cdc=query("query", "cdc"))


def run(binary=None):
    if not __debug__:
        raise RuntimeError("audit requires assertions")
    raw = (FIXTURE/"design.sv").read_bytes()
    assert sha256(raw).hexdigest() == PIN and raw.count(b"EXTRA = 0") == 1
    result = {}
    for extra in (0, 1):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            source = raw.replace(b"EXTRA = 0", b"EXTRA = 1") if extra else raw
            (folder/"design.sv").write_bytes(source)
            (folder/"design.json").write_bytes((FIXTURE/"design.json").read_bytes())
            profile = result[str(extra)] = dict(sha256=sha256(source).hexdigest())
            if binary:
                profile["hdl-kgraph"] = kgraph(folder, binary.absolute())
            profile["rtlprep"] = rtlprep(folder, extra)
            assert (folder/"design.sv").read_bytes() == source
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hdl-kgraph", type=Path)
    print(json.dumps(run(parser.parse_args().hdl_kgraph), sort_keys=True, indent=2))
