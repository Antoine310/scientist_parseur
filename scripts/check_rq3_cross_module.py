"""Independent join by named physical wires for the 7R CVA6 snapshot."""
from collections import defaultdict
from pathlib import Path
import re
import sys

from rtlprep.raw_anchors import source_bytes
from scripts.check_local_writers import load


def audit(root, crossing, ports, chains, delivery, result):
    assert len(crossing["items"]) == len(ports["items"]) == 4108
    for report in (ports, chains, delivery, result):
        for key in ("configuration_id", "population_sha256"):
            assert report[key] == crossing[key]
    assert result["files"] == delivery["files"]
    sites = {(r["instance"], r["slot"]): r for r in delivery["items"]}
    bindings = {(p["instance"], p["slot"]): p for p in ports["items"]}
    assert len(bindings) == 4108
    wires = defaultdict(lambda: {"In": [], "Out": []})
    for row in crossing["items"]:
        if "source" not in row:
            continue
        path = row["instance"]
        port = bindings[path, row["slot"]]
        block = chains["items"].get(path, {})
        if port["direction"] == "Out":
            slots = [slot for slot, sym in block.get("targets", []) if sym == row["source"][1]]
        else:
            slots = [slot for slot, syms in block.get("reads", []) if row["sink"][1] in syms]
        if slots:
            wires[port["parent"], port["signal"]][port["direction"]].append((port, slots))
    expected, lines = {}, {}
    for (_, signal), group in wires.items():
        for out in group["Out"]:
            for inp in group["In"]:
                if out[0]["instance"] == inp[0]["instance"]:
                    continue
                points, address = set(), []
                for p, slots in (out, inp):
                    i, n, _ = p["source"]
                    name = delivery["files"][i]
                    if name not in lines:
                        lines[name] = source_bytes(root, name, delivery["checksums"][name]).decode().splitlines()
                    pat = r"\."+re.escape(p["port"])+r"\s*\(\s*"+re.escape(signal.split(".")[-1])+r"\s*\)"
                    assert re.search(pat, lines[name][n-1])
                    address.append((p["instance"], p["port"]))
                    points.add((i, n))
                    for slot in slots:
                        start, end = sites[p["instance"], slot]["span"]
                        assert start[0] == end[0]
                        points.update((start[0], k) for k in range(start[1], end[1]+1))
                assert tuple(address) not in expected
                expected[tuple(address)] = signal, sorted(points)
    actual = {tuple(map(tuple, r["address"])): (r["signal"], list(map(tuple, r["required"])))
              for r in result["samples"]}
    assert len(expected) == len(result["samples"]) == 135 and expected == actual
    for src, dst, net, points in (
        ("csr_regfile_i.halt_csr_o", "controller_i.halt_csr_i", "halt_csr_ctrl",
         [(101, 257), (103, 2826), (104, 1227), (104, 1407)]),
        ("controller_i.halt_o", "i_frontend.halt_i", "halt_ctrl",
         [(101, 257), (104, 719), (104, 1410), (170, 406)]),
    ):
        address = tuple(tuple(("cva6."+key).rsplit(".", 1)) for key in (src, dst))
        assert actual[address] == ("cva6."+net, points)
    assert [result["files"][i] for i in (101, 103, 104, 170)] == [
        "core/controller.sv", "core/csr_regfile.sv", "core/cva6.sv", "core/frontend/frontend.sv"]
    print("CVA6 RV64: 135 named connections checked, including both halt links")


if __name__ == "__main__":
    audit(Path(sys.argv[1]), *(load(Path(path)) for path in sys.argv[2:]))
