"""Cross-check object containment against independently anchored child spans."""
from collections import Counter
import json
from pathlib import Path
import sys

from rtlprep.manifest import load_design
from rtlprep.native_processes import processes, FAMILIES
from scripts.check_local_writers import load


def verify(result, ref, writes):
    assert all(result[k] == ref[k] == writes[k] for k in ("configuration_id", "population_sha256"))
    counts = Counter()
    for path, block in ref["instances"].items():
        rows = result["items"].get(path, [])
        assert [r["slot"] for r in rows] == [i for i, site in enumerate(block["sites"]) if site[0] in FAMILIES]
        facts = {r["slot"]: r for r in rows + writes["items"].get(path, [])}
        pairs = result["relations"].get(path, [])
        assert [p[0] for p in pairs] == [i for i, site in enumerate(block["sites"])
                                        if site[0] in ("assignment", "signal_event", "implicit_event")]
        for child, parent in pairs:
            family = block["sites"][child][0]
            if parent is None:
                counts["unlinked_"+family] += 1
                continue
            assert parent < child and block["sites"][parent][0] == "process"
            counts["linked_"+family] += 1
            if facts[parent]["status"] == facts[child]["status"] == "matched":
                a, b = facts[parent]["body"]
                c, d = facts[child]["span"]
                assert a <= c <= d <= b
                counts["physical_"+family] += 1
    return dict(counts)


def check(manifests, cv32, cv64, native, writes, out):
    out.mkdir(parents=True)
    for stem, root in (("cv32e40p", cv32), ("cva6-rv64", cv64)):
        name = stem+".json"
        ref = load(native / name)
        result = processes(load_design(manifests / name), root, ref)
        result["counts"] = verify(result, ref, load(writes / name))
        expected = (1437, 8950, 981, 6574, 404) if stem == "cva6-rv64" else (246, 2758, 120, 1570, 120)
        assert (result["totals"]["matched"], *(result["counts"][key] for key in (
            "linked_assignment", "linked_signal_event", "physical_assignment", "physical_signal_event"))) == expected
        print(stem, result["totals"], result["counts"])
        encoded = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        assert len(encoded) <= 16*1024*1024
        (out / name).write_bytes(encoded)


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
