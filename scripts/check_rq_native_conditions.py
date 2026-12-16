"""Build three public pilot conditions and exercise both real MCP servers."""
import asyncio
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from rtlprep.manifest import load_design
from rtlprep.native_branches import branch, FAMILIES
from rtlprep.native_census import census
from rtlprep.native_chains import build as chains
from rtlprep.native_delivery import build as delivery
from rtlprep.native_identifiers import identifiers
from rtlprep.native_packets import build as packets
from rtlprep.native_spans import project, assignment
from rtlprep.operator_lookup import encode
from rtlprep.pilot_conditions import CONDITIONS, verify
from scripts.pilot_access import audit
from scripts.rtlprep_pilot import generate


async def replay(folder, manifest):
    replies = []
    from mcp import Client, StdioServerParameters
    for name, args in (("delivery.json", ["rtlprep", "mcp", "--native-snapshot"]),
                       ("chains.json", ["rtlprep.native_packets"])):
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", *args, str(folder/name), manifest["sha256"][name]])
        async with Client(params) as client:
            if name == "delivery.json":
                page = await client.call_tool("rtl_native_sites", dict(family="assignment"))
                assert not page.is_error
                sites = page.structured_content
                rows = page.structured_content["items"]
                assert len(rows) == 6 and all(r["status"] == "physical" for r in rows)
                assert [r["operator"] for r in rows].count("<=") == 3
            else:
                count = guarded = 0
                for address in manifest["ends"]:
                    page = await client.call_tool("rtl_native_chain", address)
                    assert not page.is_error
                    result = page.structured_content
                    replies.append(result)
                    count += len(result["paths"])
                    for write in result["writes"]:
                        if write["lhs"] == ["q"] and write["rhs"] == ["result"]:
                            links = result["guards"][str(write["slot"])]
                            assert sorted((result["predicates"][str(j)]["span"][0][1], side)
                                          for j, side in links) in (
                                [(8, "no"), (10, "yes")], [(8, "no"), (11, "yes")])
                            guarded += 1
                assert count == 2 and guarded == 1
    print("ACCESS", encode(audit(folder, sites, replies)).decode())
    return [sites, *replies]


def build(root, dest, width, clear_last):
    public, _ = generate(root, width, clear_last)
    design = load_design(root/"design.json")
    ref = census(design, root)
    names = identifiers(design, root, ref)
    writes = project(design, root, ref, ("assignment",), assignment, "native_write_spans_v1")
    branches = project(design, root, ref, FAMILIES, branch, "native_branch_spans_v1")
    graph = chains(design, root, ref, writes, branches)
    assert not ref["families"].get("member_access") and writes["totals"] == {"matched": 6}
    assert not graph["totals"]["disagreements"]
    empty = dict(configuration_id=ref["configuration_id"], population_sha256=ref["population_sha256"], items={})
    view = delivery(root, ref, names, empty, writes, empty)
    packet = packets(root, view, branches, graph, empty)
    index = dict(files=ref["files"], declarations={
        p: [r for r in items if ref["instances"][p]["sites"][r["slot"]][0] in ("port", "variable", "net")]
        for p, items in names["items"].items()})
    assert any(r.get("name") == "q" for r in index["declarations"]["pilot"])
    files = {"pilot.sv": (root/"pilot.sv").read_bytes(), "questions.json": encode(public),
             "index.json": encode(index), "delivery.json": encode(view), "chains.json": encode(packet)}
    tools = dict(sha256={k: sha256(files[k]).hexdigest() for k in ("delivery.json", "chains.json")},
                 ends=[dict(instance=p, slot=int(i)) for p, d in packet["items"].items() for i in d["paths"]])
    files["tools.json"] = encode(tools)
    for condition, allowed in CONDITIONS.items():
        folder = dest/condition
        folder.mkdir(parents=True)
        for name in allowed:
            (folder/name).write_bytes(files[name])
    verify(dest)
    asyncio.run(replay(dest/"C", tools))
    print(dest.name, public["source_sha256"], "MCP OK")


def check(out):
    for width in (4, 8):
        for clear_last in (True, False):
            with TemporaryDirectory() as tmp:
                build(Path(tmp)/"design", out/f"w{width}-{int(clear_last)}", width, clear_last)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
