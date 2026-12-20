"""Audit the message received for every file and every H22 gap line."""
import asyncio
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.context_delivery import text_view
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h24_isolation import isolated
from scripts.h24_lexical import pinned
from scripts.h24_readback import request
from scripts.h25_client import connect
from scripts.h25_text_reference import expected


PINS = {
    "cv32e40p": "90b262d9f7df256fb7f2178dfd474c9f13e27228235d67c1aaede2f58cbaed90",
    "cva6-rv64": "3716ad5c950043c04fe4cb84ce3f4760a6f58eab8227fcab561d99aec9a40705",
}


def snapshot_for(folder: Path, stem: str) -> dict:
    readback = isolated("coordinate", request(folder, stem))
    return text_view(readback, pinned(folder, stem, 567))


async def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    truth, groups, targets = expected(reports, root, stem, folder)
    require(digest(truth) == PINS[stem], "oracle drift")
    snapshot = snapshot_for(folder, stem)
    identity = dict(configuration_id=truth["configuration_id"],
                    population_sha256=truth["population_sha256"], view="text")
    columns = ["byte_offset", "word", "kind", "line", "column",
               "h23c_or_null[interior,macro_origin,macro_call,directives]"]
    async with connect(snapshot, identity, "physical_tokens_only_activity_unknown", columns) as client:
        listing = await client.get("directory")
        require(encode(listing) == encode(sorted([k, len(v)] for k, v in groups.items())), "directory")
        for name, _ in listing:
            received = await client.get("file", name)
            require(encode(received) == encode(groups[name]), "file drift")
        origins = 0
        for (name, line), expected_rows in sorted(targets.items()):
            received = await client.get("line", name, line)
            require(encode(received) == encode(expected_rows), "line drift")
            origins += sum(r[-1] is not None for r in received)
        require(origins == truth["origin_count"], "missing origin on return to line")
        return dict(client.summary(), schema="h25_text_v1", reference=truth,
                    origins_delivered_by_line=origins, snapshot_bytes=len(encode(snapshot)))


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = asyncio.run(run(Path(reports), Path(root).resolve(), stem, Path(folder)))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["messages"]["line"])
