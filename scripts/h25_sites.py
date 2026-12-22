"""Exercise discovery, each instance, each negative and every historical position over stdio."""
import asyncio
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.context_delivery import site_view
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h21_audit import load
from scripts.h24_lexical import pinned
from scripts.h25_client import connect
from scripts.h25_site_reference import expected, reconcile


PINS = {
    "cv32e40p": "5090367c256913c820fa4f3f27f910359e516ed20d375f55598c55218d50abe9",
    "cva6-rv64": "7034b8629f1ef0ba08f013b15d59979c9f00a11dd141041811d01474530f90d1",
}


async def run(reports: Path, stem: str, folder: Path) -> dict:
    data = load(reports, stem)
    cfg, pop, groups, negative, lost = expected(folder, stem, data["positions"])
    require(digest(groups) == PINS[stem], "oracle drift")
    snapshot = site_view(pinned(folder, stem, 564), data["census"], data["positions"])
    identity = dict(configuration_id=cfg, population_sha256=pop, view="sites")
    columns = ["slot", "family", "role", "census_location", "historical", "position_receipt"]
    async with connect(snapshot, identity, "historical_status_only", columns) as client:
        listing = await client.get("directory")
        require(encode(listing) == encode(sorted([k, len(v)] for k, v in groups.items())), "directory")
        full, filtered, direct = {}, {}, {}
        for owner, _ in listing:
            full[owner] = await client.get("instance", owner)
            filtered[owner] = await client.get("negatives", owner, negatives=True)
            for row in filtered[owner]:
                direct[owner, row[0]] = await client.get("single_negative", owner, row[0])
        score = reconcile(groups, full, filtered, direct, negative, lost)
        return dict(client.summary(), schema="h25_sites_v1", score=score,
                    snapshot_bytes=len(encode(snapshot)))


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = asyncio.run(run(Path(reports), stem, Path(folder)))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["messages"]["instance"])
