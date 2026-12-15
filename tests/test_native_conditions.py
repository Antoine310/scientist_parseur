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


def test_access_exact_assignment_tokens():
    from scripts.pilot_access import assignments
    from scripts.rtlprep_pilot import design

    lines = design(4, True).splitlines()
    rows = [dict(instance="pilot", status="physical", family="assignment", slot=i,
                 operator="=" if i < 7 else "<=", lhs=[name], rhs=rhs.split(),
                 span=[[0, i, start], [0, i, end]])
            for i, start, end, name, rhs in [
                (4, 10, 33, "chosen", "invert ? ~ d : d"), (5, 10, 29, "step", "chosen + 1 'b 1"),
                (6, 10, 19, "result", "step"), (8, 16, 21, "q", "'0"),
                (10, 15, 20, "q", "result"), (11, 16, 21, "q", "'0")]]
    assert len(assignments(lines, rows)) == 6
    for bad in [dict(slot=4), dict(rhs=["chosen", "+", "1'b1"]),
                dict(span=[[0, 5, 10], [0, 5, 26]]), dict(operator="<=")]:
        with pytest.raises(ValueError):
            assignments(lines, [rows[0], {**rows[1], **bad}, *rows[2:]])


def test_access_links_and_alternatives():
    from scripts.pilot_access import paths
    from scripts.rtlprep_pilot import design

    lines = design(8, False).splitlines()
    rows = {n: dict(slot=n+100, span=[[0, n, 1]]) for n in (4, 5, 6, 11)}

    def reply(a, b, c):
        return dict(instance="pilot", slot=c+100, status="present", paths=[[a+100, b+100, c+100]],
                    writes=[rows[i] for i in (a, b, c)], guards={}, predicates={})

    first, second = reply(4, 5, 6), reply(5, 6, 11)
    second.update(guards={"111": [[8, "no"], [11, "yes"]]},
                  predicates={str(i): dict(span=[[0, i, 9]]*2, lines=[lines[i-1]]) for i in (8, 11)})
    paths(lines, rows, [second, first], 11)
    for bad in [first, dict(second, paths=[[106, 105, 111]]),
                dict(second, guards={"111": [[8, "yes"], [11, "yes"]]})]:
        with pytest.raises(ValueError):
            paths(lines, rows, [first, bad], 11)
    with pytest.raises(ValueError):
        paths(lines, rows, [first], 11)


def test_access_declaration_multiplicity():
    from scripts.pilot_access import declarations

    lines = ["clk reset load clear invert", "d q", "chosen step result"]
    rows = []
    for n, line in enumerate(lines, 1):
        for word in line.split():
            for _ in range(2 if n < 3 else 1):
                rows.append(dict(slot=len(rows), status="matched", name=word,
                                 declaration=[0, n, line.index(word)+1]))
    data = dict(files=["pilot.sv"], declarations={"pilot": rows})
    declarations(lines, data)
    rows[-1]["declaration"][-1] += 1
    with pytest.raises(ValueError):
        declarations(lines, data)
