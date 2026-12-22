"""Fresh Slang integration is separate from the pure control-path mutations."""
from copy import deepcopy
import pytest

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_control import population, trace
from rtlprep.native_spans import bounds
from scripts.h19_oracle import oracle
from scripts.h19_paths import compare


def test_repeated_locations_keep_distinct_instances():
    rows = [dict(instance=o, slot=9, status="path", process=1,
                 path=[dict(slot=4, at=[0, 3, 5], arm="else")]) for o in ("x", "y")]
    report = dict(items=rows, totals={"path": 2},
                  processes=[dict(instance=o, slot=1, kind="always_comb", at=[0, 2, 1])
                             for o in ("x", "y")])
    reference = {(o, 9): ["always_comb", [0, 2, 1], [[[0, 3, 5], "else"]]] for o in ("x", "y")}
    assert compare(report, reference)["roles"] == {"else": 2}
    for fault in ("duplicate", "omission", "arm", "origin", "refusal"):
        broken = deepcopy(report)
        item = broken["items"][1]
        if fault == "duplicate":
            item["instance"] = "x"
        elif fault == "omission":
            broken["items"].pop()
        elif fault == "arm":
            item["path"][0]["arm"] = "then"
        elif fault == "origin":
            item["path"][0]["at"][2] += 1
        else:
            item["status"] = "refused"
        with pytest.raises(ValueError):
            compare(broken, reference)


def test_scope_and_identity():
    ref = dict(instances={"top": {"sites": [["assignment"]]}}, files=["a"],
               configuration_id="A", population_sha256="B", configuration={"files": {}})
    view = dict(configuration_id="A", population_sha256="B", files=["a"], checksums={}, items=[])
    with pytest.raises(ValueError, match="denominator"):
        population(ref, view, {"top"})
    view["items"].append(dict(family="assignment", instance="top", slot=0))
    assert len(population(ref, view, {"top"})) == 1
    for field in ("population_sha256", "configuration_id", "files", "checksums"):
        with pytest.raises(ValueError, match="foreign"):
            population(ref, dict(view, **{field: None}), {"top"})
    with pytest.raises(ValueError, match="foreign"):
        population(ref, view, {"sub"})


def fixture(tmp_path, text):
    pytest.importorskip("pyslang")
    src = tmp_path/"top.sv"
    src.write_text(text)
    design = Design(tmp_path/"design.json", "top", (src,), (), ())
    rows = []

    def receipt(o, s, family, node, locate):
        if family == "assignment":
            if node.isCompound:
                rows.append(dict(family=family, instance=o, slot=s, status="refused",
                                 reason="compound"))
                return
            rows.append(dict(family=family, instance=o, slot=s, status="physical",
                             operator=node.syntax.operatorToken.rawText,
                             span=bounds(node.syntax, locate)))

    ref = census(design, tmp_path, observe_location=receipt)
    view = dict(items=rows, checksums=ref["configuration"]["files"],
                **{k: ref[k] for k in ("files", "population_sha256", "configuration_id")})
    return design, tmp_path, ref, view, set(ref["instances"])


MIXED = """module top(input logic a,b, input logic [1:0] sel, output logic [1:0] q);
always_comb begin
  q = 0;
  if (a)
    for (int i=0; i<2; i++)
      case (sel)
        0,1: if (b) q[i]=1; else q[i]=0;
        default: q[i]=a;
        2: q[i]=b;
      endcase
  else q=2;
end
endmodule
"""


def test_mixed_arms_default_and_loop(tmp_path):
    args = fixture(tmp_path, MIXED)
    report = trace(*args)
    expected = oracle(*args)
    compare(report, expected)
    # Slang stores default separately. The source order must still be recoverable.
    assert [w["span"][0][1] for w in report["items"]] == [3, 7, 7, 9, 8, 11]
    written = sorted(report["items"], key=lambda w: w["span"])
    assert [[step["arm"] for step in w["path"]] for w in written] == [
        [], ["then", "for", "item0", "then"], ["then", "for", "item0", "else"],
        ["then", "for", "default"], ["then", "for", "item1"], ["else"]]
    report["items"][1]["path"].reverse()
    with pytest.raises(ValueError, match="disagreement"):
        compare(report, expected)
    args[3]["items"][0]["span"][0][1] += 1
    with pytest.raises(ValueError, match="drift"):
        trace(*args)


def test_unsupported_loop_is_not_unguarded(tmp_path):
    args = fixture(tmp_path, "module top(output logic q); initial repeat(2) q=0; endmodule")
    report = trace(*args)
    assert report["totals"] == {"partial": 1}
    assert report["items"][0]["reason"] == "statement_RepeatLoop"
