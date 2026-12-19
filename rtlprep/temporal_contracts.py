"""Small binary, local contracts over authenticated native reports. No simulation."""
from itertools import product
import re

from .native_ledger import require

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")


def overlay(words: list[str], rows: list[dict], bounds: list[tuple[str, int]],
            shapes: list[tuple[int, int, int]]) -> dict:
    """Recognize a complete pair of ascending loops, not just adjacent writes.

    shapes gives target bits, element bits and index bits for each blocking write.
    Bindings and evaluated loop bounds must come from the same elaboration.
    """
    require(len(rows) == len(shapes) == 4 and len(bounds) == 2, "loop population")
    require(len({r["slot"] for r in rows}) == 4 and all(
        r["operator"] == "=" and r["status"] == "physical" for r in rows), "blocking sites")
    a, b, x, y = rows
    names = [a["lhs"][0], b["lhs"][0]]
    index = x["lhs"][2:-1]
    require(len(set(names)) == 2 and all(NAME.fullmatch(n) for n in names)
            and index and y["rhs"] == ["1", "'b", "1"], "pair")
    entries, ports = [v for _, v in bounds]
    require(1 < entries <= 1024 and 0 < ports <= 64 and shapes[0][1] > 0
            and shapes[1][1] == 1, "bounds")
    for j, row in enumerate(rows):
        total, width, bits = shapes[j]
        require(total == width * entries and width == shapes[j % 2][1]
                and bits == (32 if j < 2 else (entries-1).bit_length())
                and entries & (entries-1) == 0, "selection width")
        require(row["lhs"] == [names[j % 2], "["] + (["i"] if j < 2 else index) + ["]"],
                "different destination")

    # Exact grammar. Keep the two record arrays and their enclosing bus explicit.
    base, hot = a["rhs"][:3], x["rhs"][:3]
    for prefix in (base, hot):
        require(len(prefix) == 3 and NAME.fullmatch(prefix[0]) and prefix[1] == "."
                and NAME.fullmatch(prefix[2]), "record array")
    require(base != hot and not {base[0], hot[0]}.intersection(names), "aliased input")
    first = base + ["[", "i", "]", "."]
    second = hot + ["[", "i", "]", "."]
    require(a["rhs"] == first + ["result"]
            and b["rhs"] == first + ["valid", "&", "(", "~"] + first + ["ex", ".", "valid", ")"]
            and index == second + ["trans_id"] and x["rhs"] == second + ["data"], "operands")
    condition = second + ["valid", "&&", "!"] + second + ["ex_valid"]
    expected = ["always_comb", "begin"]
    for j, (limit, _) in enumerate(bounds):
        require(re.fullmatch(r"\w+\.\w+", limit), "bound name")
        obj, field = limit.split(".")
        expected += ["for", "(", "int", "unsigned", "i", "=", "0", ";", "i", "<", obj, ".", field,
                     ";", "i", "++", ")", "begin"]
        if j:
            expected += ["if", "("] + condition + [")", "begin"]
        for r in rows[2*j:2*j+2]:
            expected += r["lhs"] + ["="] + r["rhs"] + [";"]
        expected += ["end"] * (j+1)
    require(words == expected + ["end"], "unsupported process")
    return dict(targets=names, slots=[r["slot"] for r in rows], entries=entries, ports=ports,
                width=shapes[0][1], index_bits=shapes[2][2], base="".join(base), port="".join(hot),
                guard="".join(condition), index="".join(index), priority="highest_eligible_index")


def paths(rule: dict) -> list[dict]:
    """Check a disjoint, total cover of abstract test outcomes. No reachability claim."""
    require(rule["status"] == "local_paths" and 1 <= len(rule["tests"]) <= 12
            and 1 <= len(rule["paths"]) <= 128, "path budget")
    ids = sorted(map(int, rule["tests"]))
    slots = set(map(int, rule["writes"]))
    routes, used = [], set()
    for path in rule["paths"]:
        arms, order = path["arms"], path["ordered"]
        require(len(dict(arms)) == len(arms) and all(t in ids and side in ("yes", "no")
                for t, side in arms), "arms")
        require(set(order) <= slots and len(set(order)) == len(order)
                and path["last"] == (order[-1] if order else None)
                and order == sorted(order, key=lambda s: rule["writes"][str(s)]["span"]), "write order")
        used.update(order)
        routes.append(dict(when=dict(arms), ordered=order, last=path["last"]))
    require(used == slots, "unreferenced write")
    for mask in product(("yes", "no"), repeat=len(ids)):
        outcome = dict(zip(ids, mask))
        require(sum(r["when"].items() <= outcome.items() for r in routes) == 1, "ambiguous or missing path")
    return routes


def event_rule(rule: dict, timing: dict, widths: dict[int, int]) -> dict:
    """Whole-register NBAs under a directly tested active-low asynchronous clear."""
    require(timing["status"] == "edge_nba_if_reached" and timing["procedure"] == "AlwaysFF"
            and len(timing["events"]) == 2, "process")
    (edge, clk, _), (reset_edge, rst, _) = timing["events"]
    require(edge == "posedge" and reset_edge == "negedge" and clk != rst, "event")
    routes = paths(rule)
    require(widths.keys() == set(map(int, rule["writes"])) and len(set(widths.values())) == 1
            and min(widths.values()) > 0, "target width")
    require(rule["tests"]["0"]["predicate"] in (["~", rst], ["!", rst], [rst, "==", "1", "'b", "0"])
            and all(0 in r["when"] for r in routes), "reset polarity")
    reset = [r for r in routes if r["when"][0] == "yes"]
    require(len(reset) == 1 and reset[0]["when"] == {0: "yes"} and len(reset[0]["ordered"]) == 1
            and rule["writes"][str(reset[0]["last"])]["rhs"] in (["'0"], ["1", "'b", "0"]), "clear")
    return dict(target=rule["target"], process=timing["owner"], span=timing["span"],
                width=min(widths.values()), clock=clk, reset=rst, tests=rule["tests"],
                writes=rule["writes"], routes=routes)


def check_writers(records: list[dict]) -> None:
    seen = set()
    for r in records:
        key = r["instance"], r["target"]
        require(key not in seen, "multiple local writers")
        seen.add(key)


def sampled_guards(records: list[dict]) -> list[dict]:
    """Cross-process test reads on the same local event, after native symbol checks."""
    check_writers(records)
    by_name = {(r["instance"], r["target"]): r for r in records}
    links = []
    for sink in records:
        for i, test in sink["tests"].items():
            for word in sorted(set(test["predicate"])):
                source = by_name.get((sink["instance"], word))
                if not source or source["process"] == sink["process"]:
                    continue
                require(all(source[k] == sink[k] for k in ("clock", "reset")), "different events")
                links.append(dict(instance=sink["instance"], writer=source["process"],
                                  reader=sink["process"], before=word, target=sink["target"],
                                  test=int(i), at=test["at"]))
    return links
