"""Compare each target to a fresh visitor index, including repeated or absent locations."""
from collections import Counter
from pathlib import Path

from rtlprep.native_census import census
from rtlprep.native_ledger import require
from rtlprep.syntax_map import DETACHED, NO_SYNTAX


def rebind(design, root: Path, data: dict) -> None:
    from pyslang.parsing import Token
    numbers, seen, extra, compounds = {}, Counter(), Counter(), {}

    def register(trees, manager, names):
        def visit(node):
            if not isinstance(node, Token):
                numbers[node] = len(numbers)
        for tree in trees:
            tree.root.visit(visit)

    def verify(node, actual):
        sy = getattr(node, "syntax", None)
        target = NO_SYNTAX if sy is None else numbers.get(sy, DETACHED)
        require(type(actual) is int and actual == target, "moved syntax link")

    def check(o, s, family, node):
        require(seen[o] == s, "changed ordinal")
        verify(node, data["links"][o][s])
        if family == "assignment" and node.isCompound:
            def track(child):
                if child.kind.name == "BinaryOp" and child.syntax is None:
                    compounds[o, child] = s
            node.visit(track)
        fact = data["implicit"].get(o, {}).get(str(s))
        if fact is not None:
            require(node.syntax is None, "unexpected implicit fact")
            if family == "variable":
                expected = [family, node.name, int(node.flags)]
            elif family == "instance":
                expected = [family, o, data["census"]["instances"][o]["module"]]
            elif family == "call":
                expected = [family, node.subroutineName, len(node.arguments)]
            else:
                require(family == "binary_operator" and
                        fact.get("compound_assignment") == compounds.get((o, node)), "wrong compound parent")
                expected = [family, node.op.name]
            require(expected == fact["identity"], "misplaced implicit fact")
        seen[o] += 1

    def other(o, node, role):
        kind, saved_role, actual = data["outside"][o][extra[o]]
        require((node.kind.name, role) == (kind, saved_role), "changed outside kind")
        verify(node, actual)
        if kind == "NamedValue" and actual == NO_SYNTAX:
            sym = node.symbol
            require(data["names"].get(o, {}).get(str(extra[o])) == [
                "name", sym.kind.name, sym.name, sym.hierarchicalPath], "moved symbol")
        extra[o] += 1

    actual = census(design, root, observe_trees=register, observe=check, observe_other=other)
    actual.pop("source_fingerprint")
    require(actual == data["census"] and len(numbers) == len(data["nodes"]), "foreign reference")
    for owner in actual["instances"]:
        require(seen[owner] == len(data["links"][owner]) and extra[owner] == len(data["outside"][owner]),
                "unexpected extra occurrence")


def verify_supplement(data: dict, gaps: dict, views: dict) -> None:
    """Read from the pinned reports, independent of the supplementary key selectors."""
    expected = {}
    owners = data["links"]
    for owner, group in owners.items():
        for slot, target in enumerate(group):
            if target >= 0:
                continue
            row = gaps["rows"][owner][slot]
            family = row[0]
            key = owner, str(slot)
            if family in ("binary_operator", "variable", "call", "instance"):
                continue
            if family == "parameter":
                expected[key] = {"iterations"}
            elif family == "genvar":
                expected[key] = {"identifiers"}
            elif family == "member_access":
                expected[key] = {"delivery"}
            elif family == "assignment":
                expected[key] = {"adapters"} if row[1] == "actual" else {"adapters", "written"}
            else:
                require(family in ("conversion", "element_select", "range_select", "connection"),
                        "unreviewed fallback")
                expected[key] = {gaps["profiles"][i]["view"] for i in row[6]} - {"crossings", "nba-decisions"}
    supplied = {(o, s): rec for o, group in data["supplement"].items() for s, rec in group.items()}
    require({k: set(v) for k, v in supplied.items()} == expected, "missing or extra alternate fields")
    for name in {v for group in expected.values() for v in group}:
        remaining = {k for k in expected if name in expected[k]}
        if name == "iterations":
            pairs = ((o, r["parameter"], r) for o, group in views["constructs"]["links"].items()
                     for r in group)
        else:
            rows = views[name]["items"]
            pairs = ((r["instance"], r["slot"], r) for r in rows) if isinstance(rows, list) else (
                (o, r["slot"], r) for o, group in rows.items() for r in group)
        for owner, slot, value in pairs:
            key = owner, str(slot)
            if key in remaining:
                require(supplied[key][name] == value, "alternate fields changed")
                remaining.remove(key)
        require(not remaining, "unverified alternate fields")


def verify_identities(data: dict, views: dict, pin: str) -> None:
    from rtlprep.completeness_reference import digest
    from rtlprep.native_ledger import keyed

    written = keyed(views["written"]["items"])
    symbols = {"BinaryAnd": "&=", "BinaryOr": "|=", "Add": "+="}
    expected = {(o, s) for o, links in data["links"].items() for s, i in enumerate(links)
                if i < 0 and str(s) not in data["supplement"].get(o, {})}
    expected_names = {(o, s) for o, group in data["outside"].items()
                      for s, (kind, _, i) in enumerate(group) if kind == "NamedValue" and i == NO_SYNTAX}
    counts = Counter()
    attached = set()
    for owner, group in data["implicit"].items():
        for key, fact in group.items():
            entry = tuple(fact["identity"])
            slot = int(key)
            require((owner, slot) in expected and
                    data["census"]["instances"][owner]["sites"][slot][0] == entry[0], "wrong implicit role")
            expected.remove((owner, slot))
            counts[entry] += 1
            if entry[0] == "binary_operator":
                parent = owner, fact["compound_assignment"]
                row = written[parent]
                require(parent not in attached and row["previous"] == "compound" and
                        row["words"][row["pivot"]][1] == symbols[entry[1]], "operator mismatch")
                attached.add(parent)
    require(attached == {k for k, r in written.items() if r["previous"] == "compound"}, "missing compound")
    for owner, group in data["names"].items():
        for slot, binding in group.items():
            key = owner, int(slot)
            require(key in expected_names, "foreign reference")
            expected_names.remove(key)
            counts[tuple(binding)] += 1
    require(not expected and not expected_names, "missing implicit data")
    observed = dict(total=sum(counts.values()), identities=digest(sorted(counts.items())),
                    classes=dict(Counter(f[0] for f in counts.elements())))
    require(digest(observed) == pin, "implicit identities changed")
