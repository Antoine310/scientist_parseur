from collections import Counter
from copy import deepcopy

import pytest

from rtlprep.completeness_reference import digest
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_conservation import footprint, historical, audit, SOURCES
from scripts.h21_reference import compare_population, recount


def test_independent_top_excludes_inactive_and_preserves_copies(tmp_path):
    pytest.importorskip("pyslang")
    src = tmp_path / "top.sv"
    src.write_text("""
module cell_copy(input logic x, output logic y);
    always_comb y = x;
endmodule
module top(input logic a, output logic [1:0] b);
    if (1) begin: active
        for(genvar j=0; j<2; ++j) begin: copies
            cell_copy c(a,b[j]);
        end
    end else begin: disabled
        cell_copy removed(a,b[0]);
    end
endmodule
""")
    design = Design(tmp_path/"design.json", "top", (src,), (), ())
    ref = census(design, tmp_path)
    result = recount(design, tmp_path, ref)
    assert result["instances"] == 3 and result["processes"] == {"AlwaysComb": 2}
    assert result["outside_family"]["NamedValue"] > 0
    bad = deepcopy(ref)
    bad["instances"]["top.active.copies[1].c"]["sites"][0][2][1] += 1
    with pytest.raises(ValueError, match="top traversal"):
        recount(design, tmp_path, bad)


def test_same_size_location_or_kind_drift():
    ref = dict(instances={"o": dict(sites=[["net", "body", None], ["net", "body", None]])}, total=2)
    compare_population(ref, Counter({("net", ()): 2}))
    for wrong in [("port", ()), ("net", (0, 3, 1))]:
        with pytest.raises(ValueError, match="top traversal"):
            compare_population(ref, Counter({("net", ()): 1, wrong: 1}))


def test_deduplicate_nested_spans_fields_and_anchors():
    tokens = {(1, i+1): (i, "raw", t) for i, t in enumerate("x=y;z")}
    first, last = [0, 1, 1], [0, 1, 3]
    row = dict(span=[first, last], tokens=3, tokens_sha256=digest(["x", "=", "y"]))
    receipts = [(first, row), (first, row), (last, "y")]
    report = footprint(0, tokens, receipts, {(1, 3), (1, 4)})
    assert report["mask"] == "11740"
    assert (report["span_or_field"], report["anchors"], report["tokens"]) == (3, 2, 5)
    assert footprint(0, tokens, [], set())["mask"] == "00000"
    with pytest.raises(ValueError, match="raw token"):
        footprint(0, tokens, [(last, "z")], set())
    with pytest.raises(ValueError, match="raw sequence"):
        footprint(0, tokens, [(first, dict(row, tokens_sha256=digest(["y", "=", "x"])))], set())
    with pytest.raises(ValueError, match="invalid span"):
        footprint(0, tokens, [(first, dict(row, span=[first, [1, 1, 3]]))], set())


def test_overlaps_and_false_promotion():
    sites = {("o", 1): ["assignment", "body", None]}
    views = {name: {"items": {}} for name in (*SOURCES, "macro", "positions")}
    views.update({name: {"items": []} for name in ("ports", "slices", "domains", "residual")})
    views["baseline"] = {"families": {"assignment": {"statuses": {"compound": {"count": 1}}}}}
    row = dict(slot=1, status="compound")
    for group in ([], [row, row], [dict(row, slot=2)], [dict(row, status="matched")]):
        views["writes"]["items"] = {"o": group}
        with pytest.raises(ValueError):
            historical(sites, views)
    views["writes"]["items"] = {"o": [row]}
    assert historical(sites, views) == ({("o", 1): "compound"}, {})


def test_foreign_population_aborts_before_projection(tmp_path):
    base = dict(configuration_id="c", population_sha256="p")
    with pytest.raises(ValueError, match="foreign"):
        audit(tmp_path, {"census": base, "other": dict(base, configuration_id="d")}, base)
