"""Retrospective size and spending bounds. No policy, inference, or per-task export."""
import argparse
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import subprocess

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.lot7_audit import ARMS, MANIFEST, rebuild, measure
from scripts.lot7_dry import prepare
from scripts.lot7_reserve import digest, parse_json, public, read_file, verified

ROOT = Path(__file__).resolve().parents[1] / "benchmarks"
SEAL = "3084c815f49fcfd4b31afaaca3b0c7dbf30beea3fabfb277572b42a723d723b4"


def inputs() -> tuple[dict, dict]:
    raw = read_file(ROOT / "lot8/plan.json")
    require(digest(raw) == SEAL, "lot 8 plan drift")
    plan = parse_json(raw)
    require(plan["selector"] == "deferred" and plan["o8j"] == "missing"
            and plan["api_calls"] == plan["spend_nusd"] == 0, "offline contract")
    sources = {}
    for name, pin in plan["pins"].items():
        buf = read_file(ROOT / name)
        require(digest(buf) == pin, "historical drift")
        sources[name] = parse_json(buf)
    require(public()["questions"] == plan["panels"]["lot7"]["questions"], "population")
    return plan, sources


def bounds(rows: list[dict], arms) -> dict:
    """Columns are fixed alternatives. Every row must contain the same options."""
    names = set(arms)
    require(rows and len(names) == len(arms) >= 2, "empty or duplicate alternatives")
    wins = dict.fromkeys(arms, 0)
    totals = dict.fromkeys(arms, 0)
    ties = ideal = 0
    for row in rows:
        require(row.keys() == names and all(type(n) is int and n >= 0 for n in row.values()),
                "unpaired or invalid observation")
        floor = min(row.values())
        ideal += floor
        tied = sum(n == floor for n in row.values()) > 1
        ties += tied
        for arm, n in row.items():
            totals[arm] += n
            wins[arm] += not tied and n == floor
    fixed = min(totals.values())
    require(0 <= ideal <= fixed and sum(wins.values()) + ties == len(rows), "accounting")
    return dict(n=len(rows), totals=totals, fixed=fixed, ideal=ideal,
                margin=fixed-ideal, unique_min=wins, ties=ties)


def partition(groups: dict, arms) -> dict:
    cells = {key: bounds(rows, arms) for key, rows in groups.items()}
    combined = bounds([row for rows in groups.values() for row in rows], arms)
    lower = sum(cell["fixed"] for cell in cells.values())
    require(combined["ideal"] <= lower <= combined["fixed"], "group ordering")
    return dict(all=combined, by_group=cells, group_floor=lower)


def h17(data: dict, spec: dict) -> dict:
    """Strata always reflect the original scope. No censoring of over-cap inputs."""
    require(data["encoder"] == "cl100k_base", "H17 encoding")
    grid = {}
    for row in data["rows"]:
        key = row["scope"], row["i"]
        require(type(row["i"]) is int and key not in grid, "H17 duplicate")
        grid[key] = row
    questions = range(spec["questions"])
    require(grid.keys() == {(s, i) for s in spec["scopes"] for i in questions}, "H17 population")
    csr = {i for i in questions if "core/csr_regfile.sv" in grid["original", i]["files"]}
    require(len(csr) == 4, "H17 strata")
    arms = spec["arms"]
    results = {}
    for scope in spec["scopes"]:
        full, bodies = defaultdict(list), defaultdict(list)
        excess = dict.fromkeys(arms, 0)
        for i in questions:
            row, ref = grid[scope, i], grid["original", i]
            require(row["net"] == ref["net"] and set(ref["files"]) <= set(row["files"]), "H17 pair")
            group = "csr" if i in csr else "non_csr"
            full[group].append({k: row[k] for k in arms})
            bodies[group].append({"raw": row["plain_body"], "table": row["table_body"]})
            for k in arms:
                excess[k] += row[k] > spec["historical_cap"]
        results[scope] = dict(input_tokens=partition(full, arms), over_cap=excess,
                              all_pairs_fit=not any(excess.values()), unnumbered_bodies=partition(bodies, arms))
    return results


def h12(rows: list, spec: dict) -> dict:
    """Preserve all four scores, compute like-score bounds only on the frozen trio."""
    arms = spec["arms"]
    all_arms = arms + spec["excluded_from_equal_score"]
    questions = range(spec["questions"])
    observations = {}
    for row in rows:
        key = row["i"], row["arm"]
        require(type(row["i"]) is int and key not in observations and row["status"] == "response",
                "H12 duplicate or missing response")
        require(all(type(row[k]) is bool for k in ("valid", "trace", "citations", "exact"))
                and row["exact"] == (row["valid"] and row["trace"] and row["citations"]), "H12 score")
        a, b, r, cost = (row[k] for k in ("input_tokens", "output_tokens", "reasoning_tokens", "cost_nusd"))
        require(all(type(n) is int and n >= 0 for n in (a, b, r, cost)) and r <= b
                and cost == a*spec["input_nusd"] + b*spec["output_nusd"], "H12 billing")
        observations[key] = dict(row, total_tokens=a+b)
    require(observations.keys() == {(i, k) for i in questions for k in all_arms}, "H12 population")
    metrics = ("input_tokens", "output_tokens", "total_tokens", "cost_nusd")
    totals = {k: {m: sum(observations[i, k][m] for i in questions)
                  for m in (*metrics, "reasoning_tokens", "exact")} for k in all_arms}
    require([totals[k]["exact"] for k in all_arms] == [12, 12, 12, 3], "H12 score group")
    return dict(totals=totals, equal_score={
        m: bounds([{k: observations[i, k][m] for k in arms} for i in questions], arms) for m in metrics})


def sensitivity(families: list, arms) -> dict:
    """Drop all six positions of one lineage, then recompute the best fixed cost."""
    require(len(families) == 12 and all(len(f) == 6 for f in families), "family population")
    ratios = []
    for i in range(len(families)):
        keep = [r for j, family in enumerate(families) if i != j for r in family]
        b = bounds(keep, arms)
        require(b["fixed"] > 0, "zero denominator")
        ratios.append(Fraction(b["margin"], b["fixed"]))
    return dict(omissions=len(ratios), minimum=str(min(ratios)), maximum=str(max(ratios)))


def breakeven(totals: dict, prices: list) -> dict:
    """Output tokens to save in aggregate to offset the input delta alone."""
    require(all(type(p) is int and p > 0 for p in prices), "price ratio")
    result = {}
    for a, b in (("raw", "index"), ("index", "edges"), ("raw", "edges")):
        delta = totals[b] - totals[a]
        result[f"{a}_to_{b}"] = dict(input_delta=delta, output_to_offset={
            str(p): max(0, -(-delta // p)) for p in prices})
    return result


def lot7(plan: dict, root: Path, ranks: Path, scratch: Path, report: Path) -> dict:
    """Authenticated private input only. Group labels and oracles never enter the messages."""
    original = parse_json(read_file(report))
    original.pop("setup_ns")
    require(digest(encode(original)) == plan["dry_no_timing_sha256"], "dry run drift")
    spec = plan["panels"]["lot7"]
    data = verified(root)
    cases = parse_json(data["cases.json"])
    require(tuple(spec["arms"]) == ARMS and len(cases) == 2*spec["families"], "arm or family drift")
    enc = tokenizer(ranks)
    groups, hashes, families = defaultdict(list), [], []
    for i, case in enumerate(cases):
        if i % 2 == 0:
            families.append([])
        key = case["task"] + "/" + case["stratum"]
        base = case["designs"][0]
        index, graph = prepare(base, scratch)
        for task in case["questions"]:
            blobs = rebuild(base, task, case["task"] == "modification", index, graph)
            hashes.extend(digest(buf) for buf in blobs)
            row = dict(zip(ARMS, measure(blobs, enc), strict=True))
            groups[key].append(row)
            families[-1].append(row)
    require(len(set(hashes)) == len(hashes) == 3*spec["questions"]
            and digest(data["nonce"] + encode(sorted(hashes))) == MANIFEST == original["manifest"],
            "message population")
    result = partition(groups, ARMS)
    require(set(groups) == original["cells"].keys(), "strata")
    for key, cell in result["by_group"].items():
        ref = original["cells"][key]
        require(cell["n"] == ref["questions"] and all(cell["totals"][a] == ref[a] for a in ARMS),
                "cell totals")
    return dict(input_tokens=result, leave_family_out=sensitivity(families, ARMS),
                break_even=breakeven(result["all"]["totals"], spec["output_price_ratios"]),
                output_tokens=None, quality=None, full_cost=None)


def report(private=None) -> dict:
    plan, src = inputs()
    panels = plan["panels"]
    return dict(schema="lot8.margins.v1", plan=SEAL, selector=plan["selector"],
                o8j=plan["o8j"], api_calls=0, spend_nusd=0,
                h12=h12(src["h12/results.json"], panels["h12"]),
                h17=h17(src["h17/plan.json"], panels["h17"]),
                lot7=lot7(plan, *private) if private is not None else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", nargs=4, type=Path, metavar=("VAULT", "RANKS", "SCRATCH", "DRY"))
    args = parser.parse_args()
    try:
        result = report(args.private)
    except (OSError, ValueError, KeyError, TypeError, RecursionError, AttributeError, subprocess.SubprocessError):
        parser.exit(1, "Margin audit rejected. Check local inputs.\n")
    print(encode(result).decode())
