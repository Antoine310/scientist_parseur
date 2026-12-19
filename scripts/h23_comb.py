"""Reconcile every saved block with raw RTL, pre-recorded witnesses and H22 set differences."""
from functools import lru_cache
from pathlib import Path
import sys

from rtlprep.comb_snapshot import build, lookup, SCHEMA
from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require, keyed
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import lex, source_bytes
from rtlprep.snapshot_conservation import compare_bytes
from scripts.h19_oracle import panel
from scripts.h22_inputs import read
from scripts.h22_gaps import PINS as H22
from scripts.h22_reference import reference
from scripts.h23_oracle import witness

PINS = {"cv32e40p": "84e32ffcece3d2c86be608ab7a4cd9c360424d4ae13af1f20f083d869028ba55",
        "cva6-rv64": "beb0c6ea9e8fda02a062bd59d41a6ef7ef3cd9cfa098690d3d51f77c12bbbeda"}


def evidence(reply: dict) -> tuple:
    def trail(steps):
        return [[s["at"], s["role"], digest([s["header"], s["labels"]])] for s in steps]

    o, p = reply["instance"], reply["process"]
    row = [o, reply["slot"], p, reply["operator_at"], reply["lhs"], reply["operator"],
           reply["rhs"], trail(reply["path"])]
    actions = [[o, p, a["kind"], a["at"], a["words"], trail(a["path"])] for a in reply["actions"]]
    return row, actions


def compare_block(block: dict, proc: dict, physical: tuple) -> None:
    raw, stream = physical
    tokens = block["tokens"]
    require(block["at"] == proc["at"] == [block["file"], *tokens[0][:2]]
            and tokens[0][2] == "always_comb", "wrong process origin")
    start, stop = tuple(tokens[0][:2]), tuple(tokens[-1][:2])
    expected = [(p, text) for pos, (p, _, text) in stream.items() if start <= pos <= stop]
    require(all((line, col) in stream for line, col, _ in tokens), "unknown start")
    actual = [(stream[line, col][0], text) for line, col, text in tokens]
    check = compare_bytes(raw, expected, actual)
    if proc["source"] == "matched":
        require(expected == actual and [block["file"], *stop] == proc["span"][1]
                and len(actual) == proc["projection"]["tokens"], "changed token boundary")
    else:
        previous = proc["byte_diagnostic"]
        require(proc["source"] == "different_token_stream" and
                [block["file"], *stop] == previous["span"][1]
                and all(previous[k] == v for k, v in check.items()), "boundary diagnosis drift")


def partition(prior: dict, expected: set, recovered: set) -> dict:
    absent = {(o, s) for o, _, s, *_ in prior["missing"]}
    old = expected - absent
    require(len(absent) == len(prior["missing"]) and absent <= expected and
            digest(sorted(expected)) == prior["keys_sha256"] and digest(sorted(old)) == prior["old_sha256"],
            "wrong H22 population")
    require(recovered == expected and recovered-old == absent, "regression or omission")
    return dict(before=len(old), after=len(recovered), delta=[list(k) for k in sorted(recovered-old)],
                retained_sha256=digest(sorted(recovered & old)), removed=[], remaining=[])


def audit(root: Path, views: dict, snapshot: dict, result: dict, oracle: dict, prior: dict) -> dict:
    ref = views["census"]
    require(result["schema"] == SCHEMA and result["files"] == ref["files"] and
            result["checksums"] == ref["configuration"]["files"] and all(
                result[k] == ref[k] for k in ("configuration_id", "population_sha256")), "wrong design")
    direct, alternate = keyed(views["delivery"]["items"]), keyed(views["written"]["items"])
    blocks = keyed(result["blocks"])
    procs = keyed(r for r in snapshot["processes"] if r["kind"] == "AlwaysComb")
    require(procs.keys() == blocks.keys(), "wrong block set")
    expected = {(r[0], r[1]): r for r in oracle["rows"]}
    require(len(expected) == len(oracle["rows"]), "duplicate oracle")
    actual, actions = set(), []

    @lru_cache(maxsize=12)
    def physical(idx):
        name = ref["files"][idx]
        raw = source_bytes(root, name, result["checksums"][name])
        stream, diag = lex(raw)
        require(not diag, "lexer diagnostics")
        return raw, stream

    for key, block in blocks.items():
        proc = procs[key]
        require(block["status"] == "indexed" and block["slots"] == proc["writes"]
                and block["slots"] and set(map(str, block["slots"])) == block["writes"].keys(),
                "write partition")
        compare_block(block, proc, physical(block["file"]))
        for i, s in enumerate(block["slots"]):
            k = key[0], s
            require(k not in actual and k in expected, "foreign or duplicate write")
            row, effects = evidence(lookup(block, s))
            require(row == expected[k], "control or operand mismatch")
            if i == 0:
                actions.extend(effects)
            actual.add(k)
            original = direct[k]
            if original["status"] == "physical":
                require(row[4:7] == [original[f] for f in ("lhs", "operator", "rhs")], "changed #401")
            else:
                written = alternate[k]
                words = [text for _, text in written["words"]]
                pivot = written["pivot"]
                require(original["status"] == "refused" and written["status"] == "exact"
                        and row[3] == written["words"][pivot][0] and
                        row[4:7] == [words[:pivot], words[pivot], words[pivot+1:]], "changed written")
    require(sorted(actions, key=encode) == oracle["actions"], "side action drift")
    return partition(prior, set(expected), actual)


def run(reports: Path, root: Path, stem: str, folder: Path) -> dict:
    views, _, snapshot, controls = read(reports, stem, folder)
    prior = reference(views, snapshot, controls)
    require(digest(prior) == H22[stem], "H22 drift")
    design, ref, _, _ = panel(reports, root, stem)
    oracle = witness(design, root, ref, snapshot)
    require(digest(oracle) == PINS[stem], "changed lexical witness")
    result = build(design, root, ref)
    result["comparison"] = audit(root, views, snapshot, result, oracle, prior)
    return result


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["counts"], result["comparison"]["after"])
