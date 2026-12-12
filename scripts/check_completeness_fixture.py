"""Reconcile the generate fixture against an authored occurrence oracle."""
import argparse
from collections import Counter
import json
from pathlib import Path

from rtlprep.capture_omissions import at


def verify(folder):
    report = json.loads((folder / "completeness.json").read_bytes())
    graph = json.loads((folder / report["views"]["graph"]["file"]).read_bytes())
    index = json.loads((folder / report["views"]["index"]["file"]).read_bytes())
    assert report["status"] == "passed" and report["unmatched_view_occurrences"] == 0
    families = report["families"]
    assert (families["instance"]["in_scope"], families["assignment"]["in_scope"],
            families["connection"]["in_scope"], families["generate_iteration"]["in_scope"]) == (4, 6, 6, 3)
    assert families["assignment"]["representation"]["outside_scope"] == 4
    assert families["assignment"]["representation"]["represented"] == 6
    assert families["generate_loop"]["in_scope"] == 1
    assert families["generate_scope"]["in_scope"] == 3
    assert families["connection"]["representation"]["partial"] == 6
    loop = "generated_loop_instances.lane"
    expected = {(f"{loop}[{i}].{branch}.leaf", f"{loop}[{i}].mapped")
                for i, branch in ((4, "direct"), (1, "alternate"), (-2, "direct"))}
    incoming, outgoing, matched_instances = set(), set(), set()
    for row in report["items"]:
        assert row["semantic_fidelity"]["evidence"] == []
        if row["family"] == "connection":
            loc, = row["locators"]
            edge = at(graph, loc["pointer"])
            if edge["kind"] == "port_input":
                assert edge["source"] == "generated_loop_instances.data_i"
                incoming.add(edge["target"].removesuffix(".data_i"))
            else:
                assert edge["kind"] == "port_output"
                outgoing.add((edge["source"].removesuffix(".data_o"), edge["target"]))
        elif row["family"] == "instance":
            loc, = row["locators"]
            matched_instances.add(at(index, loc["pointer"])["path"])
    assert incoming == {path for path, _ in expected}
    assert outgoing == expected
    assert matched_instances == incoming | {"generated_loop_instances"}
    counts = Counter((r["family"], r["representation"]) for r in report["items"])
    for family, metadata in families.items():
        assert metadata["observed"] == sum(metadata["representation"].values())
        assert all(counts[family, status] == value for status, value in metadata["representation"].items())
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    verify(parser.parse_args().folder)
