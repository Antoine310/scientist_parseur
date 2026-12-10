from collections import Counter
import json

from rtlprep.evidence_catalog import load_catalog, query_catalog
from scripts.build_opentitan_filter_evidence import CATALOG, PINS_FILE


def test_filter_catalog_preserves_types_scopes_and_pinned_pointers():
    loaded = load_catalog(CATALOG)
    pins = json.loads(PINS_FILE.read_bytes())
    all_items = query_catalog(loaded, design="OpenTitan")["items"]
    assert Counter(entry["kind"] for entry in all_items) == {
        "simulation_observation": 3, "formal_proof": 3, "formal_cover": 3,
    }
    by_id = {entry["id"]: entry for entry in all_items}
    for window, count in ((2, 330), (3, 782), (4, 1810)):
        for label, kind, archive, pointer, metrics in (
            ("ports", "simulation_observation", "simulation", f"/profiles/cycles-{window}", {"observations": count}),
            ("equivalence", "formal_proof", "formal", f"/results/prove-cycles-{window}", {}),
            ("bypass-witness", "formal_cover", "formal", f"/results/cover-cycles-{window}", {"witnesses": 1}),
        ):
            entry = by_id[f"opentitan.prim_filter.cycles{window}.{label}"]
            source = entry["provenance"]
            assert entry["kind"] == kind and entry["scope"] == f"AsyncOn=0, Cycles={window}, pinned upstream RTL."
            assert source["pointer"] == pointer
            assert {key: source[key] for key in pins[archive]} == pins[archive]
            if label == "ports":
                assert entry["metrics"]["observations"] == count
            else:
                assert entry["metrics"] == metrics
                assert "initial clock sample" in " ".join(entry["assumptions"])
            assert "CDC" in " ".join(entry["limits"])
