import pytest
from rtlprep.pilot_conditions import CONDITIONS, verify


def test_file_boundary(tmp_path):
    for condition, names in CONDITIONS.items():
        (tmp_path/condition).mkdir()
        for name in names:
            (tmp_path/condition/name).write_text(name)
    verify(tmp_path)
    leak = tmp_path/"B"/"answers.json"
    leak.write_text("[]")
    with pytest.raises(ValueError):
        verify(tmp_path)
    leak.unlink()
    (tmp_path/"C"/"pilot.sv").write_text("different")
    with pytest.raises(ValueError):
        verify(tmp_path)
