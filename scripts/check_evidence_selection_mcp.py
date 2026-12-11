"""Reconcile direct and MCP retrieval for selected development contexts."""
import argparse
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.evidence_catalog import require
from scripts.prepare_evidence_representation_tasks import questions
from scripts.run_evidence_representation_pilot import CASES, compact
from scripts.select_evidence_task_context import load_case, select

PAGE = 2


async def retrieve(call, query, digest):
    offset, total = 0, None
    ids, rows, pages = set(), [], []
    while True:
        params = {**query, "offset": offset, "limit": PAGE}
        page = await call(params)
        require(page["catalog_sha256"] == digest and page["offset"] == offset,
                "MCP catalog identity or offset")
        if total is None:
            total = page["total"]
        current = page["items"]
        require(page["total"] == total and len(current) <= PAGE and offset + len(current) <= total,
                "MCP page population")
        for row in current:
            require(row["id"] not in ids, "MCP repeated evidence identity")
            ids.add(row["id"])
        rows.extend(current)
        pages.append({"request": params, "total": total, "ids": [row["id"] for row in current],
                      "next_offset": page["next_offset"],
                      "sha256": sha256(compact(page).encode()).hexdigest()})
        following = page["next_offset"]
        if following is None:
            require(len(rows) == total, "MCP truncated the result without continuation")
            return rows, pages
        require(current and following == offset + len(current) < total, "MCP invalid continuation")
        offset = following


async def run(out):
    from mcp import Client, StdioServerParameters

    results = {}
    for case in CASES:
        path, digest, item, catalog = load_case(case)
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "rtlprep", "mcp", "--evidence-catalog", str(path),
        ])
        async with Client(params) as client:
            async def call(query):
                reply = await client.call_tool("rtl_evidence_catalog", query)
                require(not reply.is_error, "MCP selection query error")
                return reply.structured_content

            for task in (q for q in questions() if q["case"] == case):
                names, direct = select(catalog, task["question"])
                queries = [{"design": name} for name in names]
                if not queries:
                    queries = [{"item_id": item}] if item is not None else [{}]
                items, records = [], []
                for query in queries:
                    fetched, pages = await retrieve(call, query, digest)
                    items.extend(fetched)
                    records.extend(pages)
                groups = {r["id"]: r for r in items}
                require(len(groups) == len(items), "overlapping design queries")
                reference_ids = [r["id"] for r in json.loads(direct)["items"]]
                require(groups.keys() == set(reference_ids), "retrieved identities differ from the direct context")
                served = {"schema_version": 1, "items": [groups[key] for key in reference_ids]}
                require(compact(served).encode() == direct, "direct/MCP evidence differs")
                results[task["id"]] = {
                    "catalog_sha256": digest, "context_sha256": sha256(direct).hexdigest(),
                    "item_ids": reference_ids, "pages": records,
                }
            missing, pages = await retrieve(call, {"item_id": "absent.fixture"}, digest)
            require(not missing and len(pages) == 1, "MCP absence receipt")

    result = {"scope": "direct_and_mcp_same_selected_content", "tasks": results,
              "calls": sum(len(row["pages"]) for row in results.values()),
              "absence_controls": len(CASES)}
    with out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    asyncio.run(run(args.out))


if __name__ == "__main__":
    main()
