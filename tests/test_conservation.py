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
