from pathlib import Path
import re

import pytest

from scripts.lot1_overlap import compare, read_pinned


def sample():
    ids = dict(configuration_id="c", population_sha256="p", files=["f"], checksums=["s"])
    writes = [dict(instance=name, slot=1, family="assignment", status=status, lhs=["d"])
              for name, status in zip("abcde", ["physical"] * 3 + ["expanded", "refused"])]
    native = dict(ids, schema="native_delivery_v1", items=writes + [dict(family="member_access")])
    context = dict(ids, schema="signal_context_v3",
                   facts={w["instance"]: {"1": dict(w, guards=[])} for w in writes[:2]},
                   items=[dict(readers=[["a", 1]], writers=[["b", 1]]), dict(writers=[["a", 1]])])
    return native, context


def test_same_slot_in_two_instances_and_repeated_reference():
    assert compare(*sample()) == dict(assignments=5, physical=3, expanded=1, refused=1,
                                      shared=2, physical_only=1, references=3, multi_reference=1)


@pytest.mark.parametrize("field", ["schema", "configuration_id", "population_sha256", "files", "checksums"])
def test_reject_incompatible_context(field):
    native, context = sample()
    context[field] = "changed"
    with pytest.raises(ValueError, match=field):
        compare(native, context)


def test_duplicate_and_misplaced():
    native, context = sample()
    native["items"].append(native["items"][0])
    with pytest.raises(ValueError, match="duplicate"):
        compare(native, context)
    native["items"].pop()
    context["facts"]["c"] = context["facts"].pop("a")
    with pytest.raises(ValueError, match="misplaced"):
        compare(native, context)


def test_refusal_or_mutated_assignment():
    native, context = sample()
    native["items"][0]["lhs"] = ["q"]
    with pytest.raises(ValueError, match="changed"):
        compare(native, context)
    native["items"][0]["status"] = "refused"
    with pytest.raises(ValueError, match="physical"):
        compare(native, context)


@pytest.mark.parametrize("refs", [[], [["b", 1], ["c", 1]]])
def test_unreferenced_or_dangling(refs):
    native, context = sample()
    context["items"][0]["writers"] = refs
    with pytest.raises(ValueError, match="dangling"):
        compare(native, context)


def test_digest_before_parse(tmp_path):
    path = tmp_path / "input"
    path.write_text("invalid json")
    with pytest.raises(ValueError, match="digest"):
        read_pinned(path, "0" * 64)


def test_inventory_snapshot_and_links():
    root = Path(__file__).resolve().parents[1]
    doc = root / "docs/lot1-acquis.md"
    text = doc.read_text()
    for path in re.findall(r'\]\(([^)#]+)', text):
        if path.startswith("https://"):
            continue
        assert (doc.parent / path).is_file(), path
    modules = []
    rows = doc.with_name("lot1-modules.txt").read_text().splitlines()
    for row in rows:
        key, *names = row.split()
        assert names and text.count(f"| {key} |") == 1
        modules.extend(names)
    assert len({row.split()[0] for row in rows}) == len(rows) == 14
    assert len(modules) == len(set(modules)) == 285
    assert set(modules) <= {path.stem for path in (root / "rtlprep").glob("*.py")}
