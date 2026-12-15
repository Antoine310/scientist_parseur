"""Exhaustive end-to-end stdio replay against source reports."""
import asyncio
from collections import defaultdict
from pathlib import Path
import sys

from rtlprep.census_query import file_sha
from rtlprep.native_delivery import MAX_BYTES
from rtlprep.native_packets import build, SCOPE
from rtlprep.operator_lookup import encode
from scripts.check_local_writers import load


async def replay(path, delivery, chains, context, branches, root):
    from rtlprep.raw_anchors import source_bytes
    sources = {}
    conditions = {(p, r["slot"]): r["predicate"] for p, rows in branches["items"].items()
                  for r in rows if "predicate" in r}
    from mcp import Client, StdioServerParameters
    sha = file_sha(path)
    params = StdioServerParameters(command=sys.executable, args=["-m", "rtlprep.native_packets", str(path), sha])
    writes = {(r["instance"], r["slot"]): r for r in delivery["items"] if r["status"] == "physical"}
    expected, guards = defaultdict(set), defaultdict(dict)
    for p, block in chains["items"].items():
        outgoing = defaultdict(list)
        for i, j in block["edges"]:
            outgoing[i].append(j)
        for i, j in block["edges"]:
            for k in outgoing[j]:
                if len({i, j, k}) == 3:
                    expected[p, k].add((i, j, k))
        for i, j, side in block["guards"]:
            guards[p].setdefault(str(i), []).append([j, side])
        for i, _, actual in block["disagreements"]:
            guards[p][str(i)] = actual
    assert {k: len(v) for k, v in expected.items()} == {(p, i): r["paths"] for p, i, r in context["samples"]}
    peak = total = 0
    async with Client(params) as client:
        for (p, slot), group in sorted(expected.items()):
            result = await client.call_tool("rtl_native_chain", dict(instance=p, slot=slot))
            assert not result.is_error
            page = result.structured_content
            assert page["snapshot_sha256"] == sha and page["scope"] == SCOPE
            assert page["paths"] == [list(t) for t in sorted(group)]
            sites = {s for t in group for s in t}
            assert sorted(page["writes"], key=lambda r: r["slot"]) == [writes[p, s] for s in sorted(sites)]
            assert page["guards"] == {str(s): guards[p][str(s)] for s in sites if str(s) in guards[p]}
            assert set(page["predicates"]) == {str(j) for group_ in page["guards"].values() for j, _ in group_}
            assert page["instance"] == p and page["slot"] == slot and page["status"] == "present"
            assert all(page[k] == delivery[k] for k in ("configuration_id", "population_sha256"))
            for key, name in page["files"].items():
                assert delivery["files"][int(key)] == name
                assert page["checksums"][name] == delivery["checksums"][name]
            for key, predicate in page["predicates"].items():
                span = conditions[p, int(key)]
                assert predicate["span"] == span
                (i, start, _), (_, end, _) = span
                name = page["files"][str(i)]
                if name not in sources:
                    sources[name] = source_bytes(root, name, page["checksums"][name]).split(b"\n")
                assert [v.encode() for v in predicate["lines"]] == sources[name][start-1:end]
            peak = max(peak, len(encode(page)))
            total += len(group)
        missing = await client.call_tool("rtl_native_chain", dict(instance="absent", slot=0))
        assert not missing.is_error and missing.structured_content["status"] == "no_path_in_view"
        assert (await client.call_tool("rtl_native_chain", dict(instance="absent", slot=-1))).is_error
    return dict(snapshot_sha256=sha, queries=len(expected), paths=total, peak_bytes=peak)


def check(cv32, cv64, reports, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        delivery, branches, chains, scopes, context = (load(reports/("rq-native-"+k)/name)
            for k in ("delivery", "branches", "chains", "scopes", "context"))
        raw = encode(build(root, delivery, branches, chains, scopes))
        assert len(raw) <= MAX_BYTES
        path = out/name
        path.write_bytes(raw)
        summary = asyncio.run(replay(path, delivery, chains, context, branches, root))
        print(stem, summary)
        (out/(stem+"-replay.json")).write_bytes(encode(summary))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
