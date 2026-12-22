"""Public toy data only. No private source, nonce, task or answer."""
from copy import deepcopy

import pytest

from rtlprep.operator_lookup import encode
from scripts.lot7_audit import CAPS, check_cell, rebuild
from scripts.lot7_dry import control, prepare
from scripts.lot7_isolate import deliver, grade, isolated, reference
from scripts.lot7_overlap import normalized
from scripts.lot7_reserve import (
    INPUTS, files, plan, protected_paths, public, support, validate_case, verify_results,
)
from scripts.lot7_results import compare


def example():
    source = {"system.sv": "module toy #(parameter bit MODE=1'b0);\nwire w;\n\nendmodule\n"}
    sequences = [[i]*8 for i in range(256)] + [[2]*8, [4]*8, [0]*8, [1]+[0]*7]
    questions = [dict(question=f"test {j}", words=words)
                 for j, words in enumerate([[2]*8, [4]*8, [[0, 1]]+[0]*7])]
    rubrics = [dict(level=k, anchors=["system.sv:2"], obligation="toy") for k in (1, 2, 0)]
    case = dict(task="documentation", stratum="csr", mode=0, questions=questions,
                rubrics=rubrics, designs=[source])
    return case, dict(seq=sequences, traces=[deepcopy(sequences)])


def test_published_seals_and_no_inference():
    receipt = public()
    assert receipt["inputs"] != receipt["seal"]
    assert (receipt["families"], receipt["configurations"], receipt["questions"]) == (12, 24, 72)
    assert receipt["steps_per_simulator"] == 116480 and plan()["inference"] is False
    assert receipt["formal"] == {"proved": 16, "refuted": 16}


def test_package_rejects_bad_manifest_extra_files_and_links(tmp_path):
    for name in (*INPUTS, "inputs.sha256"):
        (tmp_path/name).write_bytes(b"x"*32)
    with pytest.raises(ValueError, match="private seal"):
        files(tmp_path, complete=False)
    (tmp_path/"extra").touch()
    with pytest.raises(ValueError, match="entries"):
        files(tmp_path, complete=False)
    (tmp_path/"extra").unlink()
    (tmp_path/"nonce").unlink()
    (tmp_path/"nonce").symlink_to(tmp_path/"cases.json")
    with pytest.raises(ValueError, match="file"):
        files(tmp_path, complete=False)


@pytest.mark.parametrize("damage", ["mode", "bool", "order", "width", "same", "two_bits", "hint"])
def test_witness_grid_and_prompt_integrity(damage):
    case, table = example()
    cell = ("documentation", "csr", 0, 0)
    validate_case(case, table, cell, plan())
    if damage == "mode":
        case["mode"] = False
    elif damage == "bool":
        table["seq"][0][0] = False
    elif damage == "order":
        table["seq"][0], table["seq"][2] = table["seq"][2], table["seq"][0]
    elif damage == "width":
        table["traces"][0][1][0] = 2**32
    elif damage == "same":
        table["traces"][0][-1] = table["traces"][0][-2]
    elif damage == "two_bits":
        table["seq"][-1][1] = 1
    else:
        case["questions"][2]["answer"] = 0
    with pytest.raises(ValueError):
        validate_case(case, table, cell, plan())


@pytest.mark.parametrize("ref", ["bad.sv:1", "system.sv:3", "system.sv:5", "system.sv:01"])
def test_rubric_requires_nonempty_source_lines(ref):
    case, _ = example()
    with pytest.raises(ValueError):
        support(dict(case["rubrics"][0], anchors=[ref]), case["designs"][0], 1)


def test_base_pc_controls_activation_and_refusal():
    # Address 1 holds the authorized operation in both programs, but only
    # the second program reaches it. The first jumps straight to address 3.
    programs = [[0, 0xd0, 0, 0xc0]+[0]*12]*2
    base = [[3]*8, [1]*8]
    traces = [base, [[3]*8, [1]+[2]*7], None, [[3]+[4]*7, [1]*8]]
    assert protected_paths(programs, traces, 1) == dict(protected=1, denied_difference=1, activated=1)
    traces[3] = base
    with pytest.raises(ValueError, match="vacuous"):
        protected_paths(programs, traces, 1)
    traces[1][0][2] = 9
    with pytest.raises(ValueError, match="outside authorization"):
        protected_paths(programs, traces, 1)


def test_divergence_in_second_simulator_is_not_averaged(tmp_path):
    _, table = example()
    tables = {"0": table}
    sims = {"icarus.json": encode({"0": table["traces"]}), "verilator.json": b"{}"}
    with pytest.raises(ValueError, match="simulation mismatch"):
        verify_results(sims, tables, plan())
    with pytest.raises(ValueError, match="incomplete run"):
        compare(tmp_path, tables, plan())


def test_lexical_screen_rejects_renames_but_preserves_references():
    shape = normalized(b"module m; assign a=b+4'hf; endmodule // ok")
    assert shape == normalized(b"module u; /* ok */ assign x=y+5; endmodule")
    assert shape != normalized(b"module u; assign x=x+5; endmodule")
    assert shape != normalized(b"module u; assign x=y-5; endmodule")


def test_projection_and_empty_reader(tmp_path):
    case, _ = example()
    task, base = case["questions"][0], case["designs"][0]
    msg = deliver(base, task, False)
    assert msg["rtl"]["system.sv"][2] == [3, ""]
    assert set(msg) == {"format", "question", "words", "rtl"}
    assert rebuild(base, task, False, {}, {}) == (
        encode(msg), encode(dict(msg, index={})), encode(dict(msg, index={}, graph={})))
    isolated(encode(msg), tmp_path)
    with pytest.raises(ValueError, match="reader"):
        isolated(encode(dict(msg, gold=[])), tmp_path)
    with pytest.raises(ValueError, match="task"):
        deliver(base, dict(task, support=[]), False)
    with pytest.raises(ValueError, match="scope"):
        prepare({"../system.sv": ""}, tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("j", range(3))
def test_reference_never_scores_itself(j):
    case, table = example()
    control(case, table, j)
    answer = reference(case, table, j)
    given = dict(answer, support=["system.sv:2", "system.sv:4"], explanation="unchecked")
    check = grade(case, table, j, encode(given))
    assert check["status"] == "review" and check["extra"] == 1
    assert check["strict_success"] is None and check["abstained"] == (j == 2)
    if j == 2:
        answer["witnesses"].reverse()
        assert grade(case, table, j, encode(answer))["status"] == "mismatch"
    absent = dict(given, trace=None, witnesses=[])
    assert grade(case, table, j, encode(absent))["status"] == "mismatch"


def test_reject_invalid_response_or_patch_no_execution(tmp_path):
    case, table = example()
    answer = reference(case, table, 0)
    for buf in (b"{}", b"\xff", b" "*65537, b'{"patch":null,' + encode(answer)[1:],
                encode(dict(answer, trace=[True]*8)), encode(dict(answer, support=["system.sv:3"])),
                encode(dict(answer, support=answer["support"]*2)), encode(dict(answer, patch="x"))):
        assert grade(case, table, 0, buf)["status"] == "invalid"
    case["task"] = "modification"
    case["designs"].append({"system.sv": "test modification"})
    table["traces"].append(table["traces"][0])
    path = tmp_path / "never"
    patch = dict(answer, patch=f"open({str(path)!r},'w').close()")
    result = grade(case, table, 0, encode(patch))
    assert result["patch_review"] and result["strict_success"] is None
    assert not path.exists()


def test_no_graph_rows_in_token_budgets():
    rows = [(10, 20, 8192)] * 11 + [(10, 20, 8193)]
    cell = dict(bases=4, questions=12, graph_edges=7, warnings=0, anchors=12, pointed=0,
                raw=120, index=240, edges=8192*12+1)
    for cap in CAPS:
        for arm in ("raw", "index", "edges"):
            cell[f"{arm}_{cap}"] = 11 if arm == "edges" and cap == 8192 else 12
    check_cell(cell, rows, 7, 0, [(0, 1)]*12)
    cell["edges"] += cell["graph_edges"]
    with pytest.raises(ValueError, match="counter drift"):
        check_cell(cell, rows, 7, 0, [(0, 1)]*12)


def test_scoring_uses_verified_snapshot_and_explicit_missing(monkeypatch, tmp_path):
    import io
    from types import SimpleNamespace
    from scripts import lot7_isolate as reader

    case, table = example()
    data = {"expected.json": encode({"0": table}), "cases.json": encode([case])}
    monkeypatch.setattr(reader, "verified", lambda path: data)
    monkeypatch.setattr(reader.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(b"")))
    assert reader.select(tmp_path, 0, scoring=True)["status"] == "missing"
    assert reader.select(tmp_path, 1, scoring=False)["words"] == [4]*8
    for i in [-1, True, 72]:
        with pytest.raises(ValueError, match="task index"):
            reader.select(tmp_path, i, scoring=False)


def test_dry_producer_keeps_units_separate(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from scripts import lot7_dry as runner

    cases, tables = [], {}
    for task in ("documentation", "diagnostic", "modification"):
        for stratum in ("csr", "non_csr"):
            for _ in range(4):
                case, table = example()
                case.update(task=task, stratum=stratum)
                for q in case["questions"]:
                    q["question"] += f" / {len(cases)}"
                if task == "modification":
                    case["designs"] *= 3
                    table["traces"] *= 3
                tables[str(len(cases))] = table
                cases.append(case)
    pack = {"cases.json": encode(cases), "expected.json": encode(tables), "nonce": bytes(32)}
    graph = {"edges": [{"location": {"file": "system.sv", "line": 2}}], "warnings": []}
    monkeypatch.setattr(runner, "verified", lambda path: pack)
    monkeypatch.setattr(runner, "prepare", lambda *args: ({}, graph))
    monkeypatch.setattr(runner, "tokenizer", lambda path: SimpleNamespace(encode_ordinary=lambda text: [1, 2]))
    monkeypatch.setattr(runner, "isolated", lambda *args: None)
    monkeypatch.setattr(runner.subprocess, "check_output", lambda *a, **k: b"slang version 12.1.0+42710c788")
    result = runner.exercise(tmp_path, tmp_path, tmp_path)
    assert result["total"]["edges"] == 144 and result["total"]["graph_edges"] == 24
    assert result["total"]["pointed"] == 72 and result["messages"] == 216
    assert result["strict_success"] is result["output_tokens"] is None
