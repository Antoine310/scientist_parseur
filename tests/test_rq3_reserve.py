"""Public schema fixtures only. No private evaluation case is loaded by CI."""
import json

import pytest

from scripts.verify_rq3_reserve import COMMON, RECEIPT, inventory, verify


def save(path, data):
    path.write_text(json.dumps(data))


@pytest.fixture
def package(tmp_path):
    root = tmp_path/"example"
    root.mkdir()
    for name in COMMON - {"simulations.json"}:
        (root/name).write_bytes(b"x"*32)
    results = {}
    # Toy identity tables to exercise the verifier, not experimental designs.
    table = [i//64 for i in range(1024)]
    for i in range(8):
        folder = root/f"{i:016x}"
        folder.mkdir()
        (folder/"target.sv").write_text(f"// fixture {i}\n")
        tasks, answers = [], {}
        for j, initial in enumerate((0, 1, 2, None)):
            key = f"{i*4+j:016x}"
            steps = [dict(a=0, b=1, d=0)] * (1 + (j == 2))
            tasks.append(dict(id=key, initial=initial, steps=steps))
            answers[key] = dict(trace=None if j == 3 else [j]*len(steps),
                                witnesses=[0, 1] if j == 3 else [], support=[1])
        save(folder/"questions.json", tasks)
        save(folder/"oracle.json", dict(table=table, answers=answers))
        results[folder.name] = dict(icarus=table, verilator=table)
    save(root/"simulations.json", dict(icarus="Icarus Verilog version example",
                                       verilator="Verilator 5.040 fixture", results=results))
    return root


def test_commitment(package):
    receipt = inventory(package)
    assert (receipt["families"], receipt["questions"], receipt["abstentions"],
            receipt["transitions_per_simulator"]) == (8, 32, 8, 8192)
    verify(package, receipt)
    with pytest.raises(ValueError, match="receipt"):
        verify(package, json.loads(RECEIPT.read_bytes()))
    (package/"task.txt").write_text("different")
    with pytest.raises(ValueError, match="receipt"):
        verify(package, receipt)


@pytest.mark.parametrize("change", ["extra", "link", "duplicate", "nonce", "family", "hardlink"])
def test_boundary(package, change):
    folder = package/("0"*16)
    if change == "extra":
        (folder/"answers.txt").touch()
    if change in ("link", "hardlink"):
        path = folder/"target.sv"
        target = path.rename(package.parent/"external")
        if change == "link":
            path.symlink_to(target)
        else:
            path.hardlink_to(target)
    if change == "duplicate":
        (folder/"target.sv").write_bytes((package/f"{1:016x}"/"target.sv").read_bytes())
    if change == "nonce":
        (package/"nonce").write_bytes(b"x")
    if change == "family":
        folder.rename(package.parent/"removed")
    with pytest.raises(ValueError):
        inventory(package)


@pytest.mark.parametrize("field,bad", [("initial", True), ("initial", 16), ("steps", []),
                                        ("steps", [dict(a=0, b=2, d=1)]), ("id", f"{4:016x}"),
                                        ("solution", 0)])
def test_bad_public_input(package, field, bad):
    path = package/("0"*16)/"questions.json"
    data = json.loads(path.read_bytes())
    data[0][field] = bad
    save(path, data)
    with pytest.raises(ValueError):
        inventory(package)


@pytest.mark.parametrize("index,field,bad", [(0, "support", [2]), (0, "support", [1, 1]),
                                              (0, "trace", [False]), (2, "trace", [1, 2]),
                                              (3, "trace", [0]), (3, "witnesses", [0, 0])])
def test_bad_reference(package, index, field, bad):
    path = package/("0"*16)/"oracle.json"
    data = json.loads(path.read_bytes())
    data["answers"][f"{index:016x}"][field] = bad
    save(path, data)
    with pytest.raises(ValueError):
        inventory(package)


def test_same_result_is_not_abstention_evidence(package):
    path = package/("0"*16)/"oracle.json"
    data = json.loads(path.read_bytes())
    data["table"][80] = 0
    data["answers"][f"{1:016x}"]["trace"] = [0]
    save(path, data)
    sims = package/"simulations.json"
    doc = json.loads(sims.read_bytes())
    for table in doc["results"]["0"*16].values():
        table[80] = 0
    save(sims, doc)
    with pytest.raises(ValueError, match="indistinguishable"):
        inventory(package)


@pytest.mark.parametrize("tool", ["verilator", "icarus"])
def test_unqueried_transition_still_checked(package, tool):
    path = package/"simulations.json"
    data = json.loads(path.read_bytes())
    data["results"]["0"*16][tool][-1] = 0
    save(path, data)
    with pytest.raises(ValueError, match="simulation discrepancy"):
        inventory(package)
