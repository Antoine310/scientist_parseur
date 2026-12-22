"""Follow directory -> write -> complete controls -> cited physical lines across SDK sessions."""
import asyncio
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.write_context import write_view
from scripts.h24_lexical import pinned
from scripts.h24_relations import grade_blocks
from scripts.h25_client import connect
from scripts.h25_control_reference import check_operators, expected
from scripts.h25_text import snapshot_for


PINS = {
    "cv32e40p": "dcd08dbefc0f86cbf02b3a8762b50cea7c26319ffd77ad10573283cc6fcb776a",
    "cva6-rv64": "381f455e813ffc8235f200340beb29c9813dd155a7a5809a4837ed6a57c25bdc",
}
INDEX = ["slot", "process", "file", "process_at", "operator_at", "operator",
         "historical_compiler", "first_refusal", "controls", "actions"]


def decode(owner: str, anchor: dict, rows: list, file: int) -> tuple:
    """Parse only replies from the client. No access to control tables or RTL here."""
    cursor = iter(rows)

    def take(name, fields):
        item = next(cursor, None)
        require(item and item[0] == name and isinstance(item[1], dict)
                and item[1].keys() == set(fields.split()), "missing or foreign section")
        return item[1]

    def path(count):
        result = []
        for _ in range(count):
            frame = take("guard", "at role header alternatives")
            labels, n = [], frame["alternatives"]
            require(type(n) is int and n >= 0, "label count")
            while len(labels) < n:
                seq = take("alternatives", "first arms")
                require(type(seq["first"]) is int and seq["first"] == len(labels) and
                        isinstance(seq["arms"], list) and seq["arms"], "alternative ordering")
                labels.extend(seq["arms"])
            require(len(labels) == n, "extra alternative")
            result.append([[file, *frame["at"]], frame["role"], frame["header"], labels])
        return result

    a, proc = take("assignment", "lhs rhs"), anchor["process"]
    write = [owner, anchor["slot"], proc, [file, *anchor["operator_at"]], a["lhs"],
             anchor["operator"], a["rhs"], path(anchor["controls"])]
    actions = []
    for _ in range(anchor["actions"]):
        act = take("process_action", "at words kind controls")
        actions.append([owner, proc, act["kind"], [file, *act["at"]], act["words"], path(act["controls"])])
    require(next(cursor, None) is None, "extra section")
    return write, actions


async def follow(view, identity, index, blocks, files):
    async with connect(view, dict(identity, view="writes"), "syntax_index_only_request_slot", INDEX) as client:
        listing = await client.get("directory")
        require(encode(listing) == encode(sorted([k, len(v)] for k, v in index.items())), "owners")
        sites, actions, answer, partial = {}, {}, [], Counter()
        for owner, _ in listing:
            sites[owner] = await client.get("index", owner)
            require(encode(sites[owner]) == encode(index[owner]), "manifest or refusal changed")
            for row in sites[owner]:
                anchor = dict(zip(INDEX, row, strict=True))
                before = client.stats["detail"]["messages"]
                parts = await client.get("detail", owner, anchor["slot"], anchor=anchor)
                if client.stats["detail"]["messages"] - before > 1:
                    partial["writes"] += 1
                    partial["with_actions"] += bool(anchor["actions"])
                    partial["with_controls"] += bool(anchor["controls"])
                w, a = decode(owner, anchor, parts, files.index(anchor["file"]))
                answer.append(w)
                key = owner, anchor["process"]
                require(encode(actions.setdefault(key, a)) == encode(a), "inconsistent process actions")
        distinct = [r for group in actions.values() for r in group]
        score = grade_blocks(dict(rows=answer, actions=distinct), blocks)
        return dict(client.summary(), partial=dict(partial), score=score,
                    snapshot_bytes=len(encode(view))), sites


async def locations(view, identity, sites, expected_lines):
    columns = ["byte_offset", "word", "kind", "line", "column",
               "h23c_or_null[interior,macro_origin,macro_call,directives]"]
    async with connect(view, dict(identity, view="text"), "physical_tokens_only_activity_unknown",
                       columns) as client:
        wanted = {(row[2], row[4][0]) for group in sites.values() for row in group}
        require(wanted == expected_lines.keys(), "changed set of targets")
        actual = {}
        for file, line in sorted(wanted):
            rows = await client.get("operator_line", file, line)
            actual[file, line] = [row[:5] for row in rows]
            require(encode(actual[file, line]) == encode(expected_lines[file, line]), "physical line")
        return dict(client.summary(), operators=check_operators(sites, actual))


async def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    truth, index, blocks, lines, files = expected(reports, root, stem, folder)
    require(digest(truth) == PINS[stem], "oracle drift")
    identity = {k: truth[k] for k in ("configuration_id", "population_sha256")}
    result, sites = await follow(write_view(pinned(folder, stem, 565), pinned(folder, stem, 564)),
                                 identity, index, blocks, files)
    linked = await locations(snapshot_for(folder, stem), identity, sites, lines)
    require(encode(linked["operators"]) == encode(truth["returns"]), "operator drift")
    return dict(schema="h25_controls_v1", reference=truth, controls=result, physical=linked)


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = asyncio.run(run(Path(reports), Path(root).resolve(), stem, Path(folder)))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["controls"]["partial"])
