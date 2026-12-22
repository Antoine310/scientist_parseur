"""O8-A audit regressions using actual elaboration and mutated copies."""
import json
import shutil
import sys

import pytest

from scripts.audit_o8_access import call, check, FIXTURE, run

pytestmark = pytest.mark.skipif(shutil.which("slang") is None, reason="slang unavailable")


def test_two_profiles():
    results = run()
    assert results["0"]["sha256"] != results["1"]["sha256"]
    for key, profile in results.items():
        leaves = profile["rtlprep"]["leaves"]
        assert len(leaves) == 2+int(key)
        # Historical baseline. Reconcile explicitly when register_flow learns INV.
        assert all(w["flow_rhs"] == dict(kind="unknown", reason="condition_unresolved_symbol")
                   for w in leaves)


@pytest.fixture(scope="module")
def outputs(tmp_path_factory):
    root = tmp_path_factory.mktemp("o8")
    call(sys.executable, "-m", "rtlprep", "deps", FIXTURE/"design.json", "--out", root)
    return [(root/name).read_bytes() for name in ("rtl_index.json", "rtl_dependencies.json")]


@pytest.mark.parametrize("mutation", ["identity", "clock", "location", "origin", "guard", "operator"])
def test_drift(outputs, mutation):
    index, graph = map(json.loads, outputs)
    check(index, graph, 0)
    leaves = [i for i in index["instances"] if i["module"] == "store_bit"]
    if mutation == "identity":
        leaves[1]["path"] = leaves[0]["path"]
    elif mutation == "clock":
        for row in graph["hierarchical_event_bindings"]["items"]:
            if row["source"] == "audit_top.cb":
                row["source"] = "audit_top.ca"
    elif mutation == "location":
        leaves[0]["source"]["line"] = 18
    elif mutation == "origin":
        index["source_fingerprint"] = "foreign"
    elif mutation == "guard":
        graph["register_flow"]["items"][0]["paths"][0]["guards"] = []
    else:
        graph["expressions"]["items"][0]["expression"]["operator"] = "BinaryOr"
    with pytest.raises(AssertionError):
        check(index, graph, 0)
