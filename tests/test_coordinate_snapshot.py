import json

import pytest

from rtlprep.census_query import file_sha
from rtlprep.coordinate_snapshot import load_coordinates, query


def test_coordinate_pin_refusal_and_pair_binding(tmp_path):
    path = tmp_path / "view.json"
    item = dict(configuration_id="a"*64, population="b"*64, ast_sha256="c"*64, id="d"*64,
                kind="conditional_nba_destination", status="unknown", reason="unknown_index",
                source={"line": 1}, ast_path="/site", premises=["if executed"], limitations=["local"])

    def save(rows):
        path.write_text(json.dumps(dict(schema="nba_coordinates_v1", items=rows)))
        return file_sha(path)

    digest = save([item])
    data = load_coordinates(path, digest)
    query(data)["items"][0].clear()
    assert query(data, "a"*64)["items"] == [item]
    for args in ({"offset": 1}, {"limit": 17}, {"site_id": "missing"}):
        with pytest.raises(ValueError):
            query(data, **args)
    with pytest.raises(ValueError, match="duplicate"):
        load_coordinates(path, save([item, item]))
    with pytest.raises(ValueError, match="digest mismatch"):
        load_coordinates(path, digest)
    with pytest.raises(ValueError, match="baseline"):
        load_coordinates(path, save([dict(item, bits=[0])]))
    with pytest.raises(ValueError, match="unbound"):
        load_coordinates(path, save([dict(item, pairs=[{"sites": ["d"*64, "e"*64]}])]))
