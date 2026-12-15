"""Read-only validation of an external 7E package. Never run bundled code."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import stat

from rtlprep.native_ledger import require
from scripts.oracle_evidence_representation import parse_json

COMMON = {"nonce", "task.txt", "tb.sv", "oracle.py", "generate.py", "replay.py", "simulations.json"}
CASE = {"target.sv", "questions.json", "oracle.json"}
SIMULATORS = {"icarus", "verilator"}
RECEIPT = Path(__file__).resolve().parents[1] / "benchmarks/rq3-reserve-v1.json"


def identifier(token: object) -> bool:
    return type(token) is str and bool(re.fullmatch("[0-9a-f]{16}", token))


def bounded(x: object, limit: int = 16) -> bool:
    return type(x) is int and 0 <= x < limit


def vector(values: object, size: int) -> bool:
    return type(values) is list and len(values) == size and all(bounded(x) for x in values)


def read_file(path: Path) -> bytes:
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= 2**20, "file")
    return path.read_bytes()


def check_case(inputs: list, references: dict, line_count: int, seen: set) -> None:
    require(type(inputs) is list and len(inputs) == 4, "questions")
    require(type(references) is dict and len(references) == 4, "answers")
    profile = Counter()
    stimuli = set()
    for task in inputs:
        require(type(task) is dict and set(task) == {"id", "initial", "steps"}, "question schema")
        key, initial, steps = task["id"], task["initial"], task["steps"]
        require(identifier(key) and key not in seen and key in references, "question identity")
        seen.add(key)
        require(initial is None or bounded(initial), "initial state")
        require(type(steps) is list and len(steps) in (1, 2), "steps")
        addresses = []
        for step in steps:
            require(type(step) is dict and set(step) == {"a", "b", "d"}, "step schema")
            a, b, d = step["a"], step["b"], step["d"]
            require(bounded(a, 2) and bounded(b, 2) and bounded(d), "stimulus")
            addresses.append(32*a + 16*b + d)
        stimuli.add((initial, *addresses))
        profile[initial is None, len(steps)] += 1
        answer = references[key]
        require(type(answer) is dict and set(answer) == {"support", "trace", "witnesses"}, "answer schema")
        support = answer["support"]
        require(type(support) is list and support and all(type(i) is int and 1 <= i <= line_count
                                                          for i in support), "citation bounds")
        require(support == sorted(set(support)), "citation order")
    require(len(stimuli) == 4 and profile == {(False, 1): 2, (False, 2): 1, (True, 1): 1}, "plan")


def check_transitions(tasks: list, oracle: dict, observed: dict) -> None:
    require(type(oracle) is dict and set(oracle) == {"table", "answers"}, "oracle")
    table = oracle["table"]
    require(vector(table, 1024) and type(observed) is dict and set(observed) == SIMULATORS, "table")
    for result in observed.values():
        require(vector(result, 1024) and table == result, "simulation discrepancy")
    for task in tasks:
        answer = oracle["answers"][task["id"]]
        states = answer["witnesses"]
        unknown = task["initial"] is None
        if unknown:
            require(answer["trace"] is None and vector(states, 2) and states[0] != states[1], "witnesses")
        else:
            require(states == [] and vector(answer["trace"], len(task["steps"])), "trace shape")
            states = [task["initial"]]
        finals = set()
        for state in states:
            trace = []
            for step in task["steps"]:
                state = table[((state * 2 + step["a"]) * 2 + step["b"]) * 16 + step["d"]]
                trace.append(state)
            require(unknown or answer["trace"] == trace, "trace mismatch")
            finals.add(state)
        require(not unknown or len(finals) == 2, "indistinguishable histories")


def inventory(root: Path) -> dict:
    require(not root.is_symlink() and root.is_dir(), "package directory")
    repo = Path(__file__).resolve().parents[1]
    require(not root.resolve().is_relative_to(repo), "package inside development repository")
    groups = {p.name for p in root.iterdir()} - COMMON
    require(len(groups) == 8 and all(map(identifier, groups)), "family count")
    files = {f: read_file(root/f) for f in COMMON}
    require(len(files["nonce"]) == 32, "nonce")
    sims = parse_json(files["simulations.json"])
    require(type(sims) is dict and set(sims) == {"verilator", "icarus", "results"}
            and sims["verilator"].startswith("Verilator 5.040 ")
            and sims["icarus"].startswith("Icarus Verilog version ")
            and set(sims["results"]) == groups, "simulation manifest")
    sources, seen = set(), set()
    for name in sorted(groups):
        folder = root/name
        require(not folder.is_symlink() and folder.is_dir()
                and {p.name for p in folder.iterdir()} == CASE, "case directory")
        case = {f: read_file(folder/f) for f in CASE}
        files.update({name+"/"+k: v for k, v in case.items()})
        rtl = case["target.sv"].decode("utf-8")
        require(rtl.strip() and rtl not in sources, "duplicate source")
        sources.add(rtl)
        tasks, oracle = parse_json(case["questions.json"]), parse_json(case["oracle.json"])
        check_case(tasks, oracle["answers"], len(rtl.splitlines()), seen)
        check_transitions(tasks, oracle, sims["results"][name])
    # Canonical, unambiguous framing. Keep all individual hashes private.
    manifest = [[key, sha256(files[key]).hexdigest()] for key in sorted(files)]
    digest = sha256(json.dumps(manifest, separators=(",", ":")).encode()).hexdigest()
    return dict(schema="rq3_reserve_v1", sha256=digest, families=len(groups), questions=len(seen),
                abstentions=len(groups), transitions_per_simulator=1024*len(groups))


def verify(root: Path, receipt: dict) -> None:
    result = inventory(root)
    require(json.dumps(result, sort_keys=True) == json.dumps(receipt, sort_keys=True), "receipt mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    try:
        verify(parser.parse_args().directory, parse_json(RECEIPT.read_bytes()))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        parser.exit(1, "Reserve rejected. Check files, schema, traces and receipt privately.\n")
    print("Verified 7E package against the published receipt.")
