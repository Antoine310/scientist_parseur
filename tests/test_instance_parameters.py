from copy import deepcopy
import shutil

import pytest

from rtlprep.instance_parameters import InstanceParameters, bits, integral
from scripts.check_o8_parameters import check, profiles


def example():
    row = dict(kind="Parameter", name="P", addr=42, type="bit", value="1'b1",
               isLocal=False, isPort=True, source_file="t.sv", source_line=1, source_column=9,
               initializer=dict(type="bit", constant="1'b1", source_file_start="t.sv",
                                source_line_start=3, source_column_start=2))
    node = dict(kind="Instance", name="u", body=dict(name="leaf", members=[row]))
    return dict(design=dict(members=[node])), row


def test_binding_and_copy():
    ast, _ = example()
    params = InstanceParameters(ast)
    ref = dict(kind="NamedValue", symbol="42 P", type="bit", constant="1'b1")
    assert params.resolve("u", ref)["bits"] == "1"
    assert params.resolve("other", ref) is None
    for changes in (dict(symbol="43 P"), dict(symbol="42 Q"), dict(type="logic"),
                    dict(kind="Parameter"), dict(constant="1'b0"), dict(constant=None)):
        assert params.resolve("u", dict(ref, **changes)) is None
    params.report()["items"][0]["bits"] = "0"
    assert params.resolve("u", ref)["bits"] == "1"


@pytest.mark.parametrize("value", ["1'bx", "1'bz", "1'b2", "2'b1", "1'sb1", "-1'b1", "1", None])
def test_unqualified_bits(value):
    ast, row = example()
    row["value"] = value
    record = InstanceParameters(ast).report()["items"][0]
    assert record["status"] == "unsupported_value_or_type" and "bits" not in record


def test_signed_limits_and_unsupported_type():
    shape = integral("logic signed[3:0]")
    assert bits("-4'sd8", shape) == "1000"
    assert bits("4'sd7", shape) == "0111"
    for value in ("4'sd8", "-4'sd9", "4'd7", "4'sbx"):
        assert bits(value, shape) is None
    assert integral("logic[64:0]") is None
    assert integral("custom") is None


def test_reject_ambiguity_and_missing_evidence():
    ast, row = example()
    row["initializer"]["constant"] = "1'b0"
    assert InstanceParameters(ast).report()["items"][0]["status"] == "initializer_disagreement"
    del row["source_file"]
    assert InstanceParameters(ast).report()["items"][0]["status"] == "missing_location"
    ast["design"]["members"][0]["body"]["members"].append(deepcopy(row))
    with pytest.raises(ValueError, match="duplicate"):
        InstanceParameters(ast)


@pytest.mark.skipif(not shutil.which("slang"), reason="slang unavailable")
def test_elaboration():
    for key, _, _, ast in profiles():
        check(key, ast)
