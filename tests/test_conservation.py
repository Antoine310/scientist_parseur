import pytest

from rtlprep.conservation import summarize


def test_access_does_not_promote_omission():
    row = dict(id="one", family="assignment", representation="omitted", source_line="verified")
    result = summarize([row])["assignment"]
    assert result["fields"]["unassessed"] == result["mcp_line"]["unassessed"] == 1
    assert result["representation"]["omitted"] == result["source_line"]["verified"] == 1
    with pytest.raises(ValueError, match="duplicate"):
        summarize([row, row])
    with pytest.raises(ValueError, match="invalid"):
        summarize([dict(row, fields="proven")])


def test_reference_does_not_trust_changed_source(tmp_path):
    import shutil
    from rtlprep.conservation import reference
    from scripts.check_slice_writers import FIX, measure
    if not shutil.which("slang"):
        pytest.skip("slang unavailable")
    source = tmp_path / "slice_writers.sv"
    shutil.copyfile(FIX / source.name, source)
    ast, report, _, _ = measure(source, tmp_path / "run", root=tmp_path)
    assert reference(ast, report, tmp_path)["items"]
    source.write_text("// changed")
    with pytest.raises(ValueError, match="source mismatch"):
        reference(ast, report, tmp_path)
