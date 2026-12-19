"""Validate the external application reserve without executing any of its programs."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import stat

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.lot6_build import protocol, SEAL
from scripts.lot6_pairs import slots
from scripts.verify_rq3_reserve import parse_json, read_file

ROOT = Path(__file__).resolve().parents[1] / "benchmarks/lot7"
PLAN_SHA = "e5875a75198c58b7faa860c773a09f3dc853de410d2540c66af69e767cb20bd9"
RECEIPT_SHA = "59d6befa7ac85079c3cbc9333208248a964e98619383a064b59560305dbbbb81"
INPUT_SHA = "509358382f5497689c1d70cfb2b7bc983453110116b5985f0a5fe6bd9731e345"
INPUTS = ("nonce", "cases.json", "expected.json", "spec.py", "freeze.py", "designs.py",
          "cases.py", "replay.py")
RESULTS = ("icarus.json", "verilator.json", "checks.json", "screen.json")


def digest(buf: bytes) -> str:
    return sha256(buf).hexdigest()


def plan() -> dict:
    raw = read_file(ROOT / "plan.json")
    require(digest(raw) == PLAN_SHA, "plan changed")
    p = parse_json(raw)
    require(p["protocol_sha256"] == SEAL and p["inference"] is False
            and p["budget_nusd"] == 0 and protocol()["future"]["status"] == "blocked", "protocol")
    return p


def files(root: Path, *, complete: bool) -> dict:
    require(stat.S_ISDIR(root.lstat().st_mode), "package path")
    names = INPUTS + ("inputs.sha256",) + (RESULTS if complete else ())
    require({p.name for p in root.iterdir()} == set(names), "package entries")
    data = {n: read_file(root / n) for n in names}
    manifest = b"".join(f"{digest(data[n])}  {n}\n".encode() for n in INPUTS)
    require(len(data["nonce"]) == 32 and manifest == data["inputs.sha256"]
            and digest(data["nonce"] + manifest) == INPUT_SHA, "private seal")
    return data


def support(rubric: dict, sources: dict, level: int):
    require(set(rubric) == {"level", "anchors", "obligation"} and type(rubric["level"]) is int
            and rubric["level"] == level and type(rubric["obligation"]) is str
            and rubric["obligation"].strip(), "rubric")
    refs = rubric["anchors"]
    require(type(refs) is list and refs and len(refs) == len(set(refs)), "citations")
    for ref in refs:
        path, _, n = ref.partition(":")
        require(path in sources and re.fullmatch("[1-9][0-9]{0,4}", n), "source reference")
        lines = sources[path].splitlines()
        require(int(n) <= len(lines) and lines[int(n)-1].strip(), "line bounds")


def protected_paths(programs: list, traces: list, change: int) -> Counter:
    """Follow the base PC. Only use base-path equivalence before an authorized change."""
    base, feature, mutant = traces[0], traces[change], traces[change+2]
    allowed = 2 * (5 + change) + 1
    counts = Counter()
    for words, a, b, c in zip(programs[:256], base[:256], feature[:256], mutant[:256]):
        instructions = [words[pc] >> 4 for pc in [0] + [word & 15 for word in a[:-1]]]
        if allowed not in instructions:
            require(a == b, "unexpected effect outside authorization")
            counts["protected"] += 1
            counts["denied_difference"] += (allowed-1 in instructions and c != a)
        elif a != b:
            counts["activated"] += 1
    require(all(counts[k] > 0 for k in ("protected", "denied_difference", "activated")), "vacuous control")
    return counts


def validate_case(case: dict, oracle: dict, cell: tuple, p: dict) -> dict:
    task, stratum, _, mode = cell
    require(set(case) == {"task", "stratum", "mode", "questions", "rubrics", "designs"}
            and type(case["mode"]) is int and (case["task"], case["stratum"], case["mode"]) ==
            (task, stratum, mode), "cell")
    designs = case["designs"]
    cpu = task == "modification"
    require(len(designs) == len(p["variants"][task]) and len({encode(d) for d in designs}) == len(designs),
            "variants")
    names = {"system.sv"} | ({"bridge.sv", "receiver.sv"} if task == "diagnostic" else set())
    marker = f"parameter bit MODE=1'b{mode}"
    for d in designs:
        require(d.keys() == names and all(type(v) is str and v.strip() for v in d.values())
                and d["system.sv"].count(marker) == 1, "sources")
    size = p["common_sequences"] + p["probes_per_configuration"]
    programs, traces = oracle["seq"], oracle["traces"]
    require(len(programs) == size and len(traces) == len(designs), "experiments")
    require(all(len(s) == (16 if cpu else 8) and all(type(x) is int and 0 <= x < 256 for x in s)
                for s in programs) and [s[0] for s in programs[:256]] == list(range(256)), "stimuli")
    for variant in traces:
        require(len(variant) == size and all(len(row) == p["steps"] and all(
            type(x) is int and 0 <= x < 2**32 for x in row) for row in variant), "trace dimensions")
    lo, hi = programs[-2:]
    require(lo[0] % 2 == 0 and hi == [lo[0]+1, *lo[1:]]
            and traces[0][-2] != traces[0][-1], "ambiguity witnesses")
    require(len(case["questions"]) == len(case["rubrics"]) == 3, "task count")
    for j, level in enumerate([*p["levels"][task], 0]):
        question = case["questions"][j]
        stimulus = programs[256+j] if j < 2 else [[lo[0], hi[0]], *lo[1:]]
        require(question.keys() == {"question", "words"} and type(question["question"]) is str
                and question["question"].strip() and encode(stimulus) == encode(question["words"]), "prompt")
        support(case["rubrics"][j], designs[0], level)
    if cpu:
        for i in (1, 2):
            base, feature, mutant = traces[0], traces[i], traces[i+2]
            require(feature[255+i] != base[255+i], "vacuous change")
            require(base[:64] == feature[:64] == mutant[:64] and
                    all(word < 192 for program in programs[:64] for word in program), "regression")
            protected_paths(programs, traces, i)
    return {k: v.replace(marker, "parameter bit MODE=0") for k, v in designs[0].items()}


def validate_grid(cases: list, tables: dict, p: dict):
    cells = [row["cell"][:4] for row in slots(protocol()["future"])[::6]]
    require(len(cases) == len(cells) == 24 and tables.keys() == {str(i) for i in range(24)}, "grid")
    unique, signatures, lineages, tasks = set(), set(), set(), set()
    for i, (case, cell) in enumerate(zip(cases, cells)):
        tab = tables[str(i)]
        normalized = validate_case(case, tab, cell, p)
        signatures.add(digest(encode(tab["traces"][0][:256])))
        unique.add(digest(encode(case["designs"][0])))
        for question in case["questions"]:
            tasks.add(digest(encode([case["designs"][0], question])))
        if i % 2:
            require(previous == normalized and case["questions"] == cases[i-1]["questions"]
                    and tab["seq"] == tables[str(i-1)]["seq"], "configuration pair")
        else:
            previous = normalized
            lineages.add(digest(encode(normalized)))
    require((len(unique), len(signatures), len(lineages), len(tasks)) == (24, 24, 12, 72),
            "family or transcript collision")


def verify_results(data: dict, tables: dict, p: dict) -> dict:
    traces = {k: v["traces"] for k, v in tables.items()}
    for sim in p["simulators"]:
        require(data[sim+".json"] == encode(traces), "simulation mismatch")
    checks = parse_json(data["checks.json"])
    require(checks["versions"] == ["Icarus Verilog version 14.0 (devel) (s20260301-1164-g0b15315c1-dirty)",
                                  "Verilator 5.040 2025-08-30 rev v5.040",
                                  "Yosys 0.71+50 (git sha1 583f380c6, Release, Clang /usr/bin/clang++ 21.1.8)"],
            "toolchain")
    require(checks["proofs"].keys() == {str(n) for n in range(16, 24)}, "formal scope")
    outcomes = Counter()
    for group in checks["proofs"].values():
        require([r["variant"] for r in group] == [1, 2, 3, 4], "formal variants")
        for r in group:
            positive = r["variant"] < 3
            require(r["outcome"] == ("proved" if positive else "refuted")
                    and re.fullmatch("[a-f0-9]{64}", r["source_sha"])
                    and "-seq 6 -set rst 0 -set-at 1 rst 1 -set allowed 0 -prove-skip 1" in r["cmd"]
                    and ("-verify" if positive else "-falsify") in r["cmd"]
                    and (positive or r["rows"]), "formal evidence")
            if not positive:
                signals = {}
                for line in r["rows"]:
                    n, key, *_, bits = line.split()
                    require((int(n), key) not in signals and re.fullmatch("[01]+", bits), "model")
                    signals[int(n), key] = int(bits, 2)
                bus = [signals[n, r"\d"] >> 4 for n in range(1, 7)]
                ok = [signals[n, r"\ok"] for n in range(2, 7)]
                denied = (r["variant"] + 3)*2
                require(ok[0] == 1 and 0 in ok[1:] and denied in bus[1:5] and denied+1 not in bus,
                        "unqualified counterexample")
            outcomes[r["outcome"]] += 1
    return dict(outcomes)


def receipt(data: dict) -> dict:
    p = plan()
    cases, tables = parse_json(data["cases.json"]), parse_json(data["expected.json"])
    validate_grid(cases, tables, p)
    outcomes = verify_results(data, tables, p)
    screen = parse_json(data["screen.json"])
    require(screen["previous"] == 16 and screen["old_exact"] == screen["normalized_matches"] == 0
            and screen["normalized_families"] == 12 and screen["git_rtl"] > 0, "reuse")
    manifest = [[key, digest(data[key])] for key in sorted(data)]
    variants = sum(len(c["designs"]) for c in cases)
    return dict(schema="applications_receipt_v1", plan=PLAN_SHA, inputs=INPUT_SHA,
                seal=digest(encode(manifest)), families=len(cases)//2, configurations=len(cases),
                questions=sum(len(c["questions"]) for c in cases), abstentions=len(cases),
                variants=variants, steps_per_simulator=variants*260*p["steps"], formal=outcomes)


def verified(root: Path) -> dict:
    """Return only the checked bytes, with no second read from the package."""
    data = files(root, complete=True)
    require(encode(receipt(data)) == encode(public()), "package drift")
    return data


def public():
    raw = read_file(ROOT / "receipt.json")
    require(digest(raw) == RECEIPT_SHA, "receipt drift")
    r, p = parse_json(raw), plan()
    require(r["inputs"] == INPUT_SHA and r["plan"] == PLAN_SHA
            and r["questions"]*2 == len(slots(protocol()["future"]))
            and r["families"]*2 == r["configurations"] == r["abstentions"] == p["abstentions"]
            and r["variants"] == sum(map(len, p["variants"].values()))*8
            and r["steps_per_simulator"] == r["variants"]*260*p["steps"]
            and r["formal"] == {"proved": 16, "refuted": 16}, "receipt grid")
    return r


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    if args.private:
        try:
            verified(args.private)
        except (OSError, ValueError, KeyError, TypeError, RecursionError, AttributeError):
            parser.exit(1, "Private verification rejected. Inspect on the evaluator host.\n")
    print(encode(public()).decode())
