import pytest
from scripts.audit_hdlx_inputs import census, pinned


def test_disambiguate_targets_pairs_and_descriptions():
    pair = dict(code="always", description="a")
    project = {"one": [dict(block_descriptions=[pair, dict(pair, description="b")])]}
    result = census("blocks", [pair, pair, dict(pair, description="c")], project)
    assert result["rows"] == result["target_found"] == result["target_ambiguous"] == 3
    assert result["unique_origin"] == result["distinct_pairs"] == 2
    assert result["no_origin"] == 1 and result["paper"] == 100
    with pytest.raises(ValueError):
        census("blocks", [dict(pair, code=" ")], project)


def test_inventory_does_not_run_downloader(tmp_path):
    folder = tmp_path/"hdlsearch/benchmark_generation/generated"
    folder.mkdir(parents=True)
    for name in ("modules", "signals", "blocks", "one"):
        (folder/(name+".json")).write_text("[]")
    (tmp_path/"scripts").mkdir()
    (tmp_path/"scripts/download_verilog_database.py").write_text(
        "REPO_MAP: dict = {}\nPENDING_REPOS: tuple = ()\nraise RuntimeError()")
    (tmp_path/"hdlsearch/run_benchmark.py").write_text("raise RuntimeError()")
    with pytest.raises(ValueError, match="input drift"):
        pinned(tmp_path)
