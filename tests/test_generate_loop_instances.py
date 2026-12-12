from copy import deepcopy

import pytest

from rtlprep.index import build_index
from rtlprep.instance_identity import instance_catalog


def array():
    anchor = dict(source_file="fixture.sv", source_line=4, source_column=13)
    instance = {"kind": "Instance", "name": "u", "body": {"name": "leaf", "members": []}}

    def iteration(value, slot):
        return {"kind": "GenerateBlock", "name": "", "branchKind": "LoopIteration",
                "constructIndex": slot, "isUninstantiated": False, "members": [
                    {"kind": "Parameter", "name": "g", "type": "integer", "value": str(value),
                     "isPort": False, "isLocal": True, "isBody": True, **anchor},
                    deepcopy(instance),
                ]}

    return {"kind": "GenerateBlockArray", "name": "bank", "loopVariable": "178 g", "members": [
        {"kind": "Genvar", "name": "g", **anchor}, iteration(-3, 10), iteration(7, 0),
    ]}


def design(node):
    return {"design": {"kind": "Root", "members": [{"kind": "Instance", "name": "top",
                                    "body": {"name": "top", "members": [node]}}]}}


def test_label_comes_from_value_and_ignores_iteration_order_and_number():
    node = array()
    node["members"].reverse()
    index = build_index(design(node), expected_top="top")
    rows = {r["path"]: r for r in index["instances"]}
    assert set(rows) == {"top", "top.bank[7].u", "top.bank[-3].u"}
    assert rows["top.bank[-3].u"]["generate_scopes"] == ["bank[-3]"]
    assert rows["top.bank[-3].u"]["parent"] == "top"


@pytest.mark.parametrize(("field", "value"), [
    ("value", "7"), ("value", "9999999999"), ("value", "0x0"),
    ("source_line", 5), ("isLocal", False), ("name", "lookalike"), ("initializer", {}),
])
def test_unproven_binding_and_duplicate_values_refuse(field, value):
    node = array()
    node["members"][1]["members"][0][field] = value
    with pytest.raises(ValueError, match="unproven_generate_instance_scope"):
        instance_catalog(design(node))


def test_inactive_iteration_is_excluded_and_legacy_no_instance_arrays_are_unchanged():
    node = array()
    node["members"][2]["isUninstantiated"] = True
    assert len(instance_catalog(design(node))) == 2
    node["members"][1]["members"][-1] = {"kind": "Variable", "name": "untracked", "type": "logic"}
    index = build_index(design(node), expected_top="top")
    assert [r["path"] for r in index["instances"]] == ["top"]
    assert index["signals"] == []
