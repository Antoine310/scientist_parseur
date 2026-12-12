from collections import Counter
from pathlib import Path

import pytest

from rtlprep.evidence_catalog import load_catalog, query_catalog
from scripts.build_opentitan_evidence import FORMAL, SIM, build

CATALOG = Path(__file__).resolve().parents[1] / "evidence/opentitan-arbiters-pr280.json"


def test_opentitan_catalog_distinguishes_proofs_witnesses_and_observations():
    loaded = load_catalog(CATALOG)
    rows = query_catalog(loaded, design="OpenTitan")["items"]
    assert Counter(row["kind"] for row in rows) == {
        "formal_proof": 3, "formal_cover": 3, "simulation_observation": 6,
    }
    assert len({(row["provenance"]["artifact_id"], row["provenance"]["pointer"]) for row in rows}) == 12
    refs = {row["kind"]: row["provenance"]["artifact_id"] for row in rows}
    assert refs == {"formal_proof": FORMAL[3], "formal_cover": FORMAL[3], "simulation_observation": SIM[3]}
    assert all("mutated-reference" not in row["provenance"]["pointer"] for row in rows)
    assert sum(row["metrics"].get("vectors", 0) for row in rows) == 663


def test_untrusted_zip_refused_before_official_sources_are_read(tmp_path):
    archive = tmp_path / "altered.zip"
    archive.write_bytes(b"wrong ZIP content")
    with pytest.raises(ValueError, match="OpenTitan archive SHA256"):
        build(archive, archive, tmp_path / "missing-checkout")
