"""Instrument H20 without changing its decisions. Compare exact first errors by site."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.extended_priority import Extended
from rtlprep.native_ledger import keyed, require
from rtlprep.operator_lookup import encode
from rtlprep.process_coverage import measure
from scripts.h19_oracle import panel
from scripts.h20_reference import PINS, reference, seal
from scripts.h20_transfer import PIN
from scripts.h26_reference import INDEX, TERNARY, expected, history, seal as seal_sites


FIRST = "40ca4c4f93db29f2da00610906e7a4b89cedc4f866f6ac21dfdc4216c1ac8d57"


def binding(expr, iterators):
    kind = expr.kind.name
    if kind == "IntegerLiteral":
        return "literal", expr.value
    if kind == "NamedValue":
        if expr.symbol.kind.name == "Parameter":
            return "parameter", expr.symbol.value.value
        if expr.symbol in iterators:
            return "iterator", None
    return "signal", None


def instrument(sink: dict):
    class Observed(Extended):
        def capture(self, reason, node, item, at, token, **extra):
            category, value = binding(item, self.iterators)
            known = int(value) if value is not None and not value.hasUnknown else None
            sink.setdefault((self.owner, self.slot), dict(
                identity=[reason, self.locate(at), token, category],
                value=known, operand=item.kind.name, width=item.type.bitWidth,
                signed=item.type.isSigned, result_bits=node.type.bitWidth, **extra))

        def expr(self, node, depth=0):
            if node.kind.name == "ConditionalOp":
                self.capture(TERNARY, node, node.conditions[0].expr, node.syntax.question.location, "?",
                             arms=[node.left.type.bitWidth, node.right.type.bitWidth])
            return super().expr(node, depth)

        def address(self, expr, depth):
            try:
                return super().address(expr, depth)
            except ValueError as exc:
                if str(exc) == INDEX and (self.owner, self.slot) not in sink:
                    item, domain = expr.selector, expr.value.type.fixedRange
                    self.capture(INDEX, expr, item, item.sourceRange.start, str(item.syntax).strip(),
                                 domain=[domain.left, domain.right])
                raise
    return Observed


def inventory(reports, root, stem):
    design, ref, delivery, development = panel(reports, root, stem)
    owners = set(ref["instances"])
    full = reference(design, root, ref, owners)
    groups = [development]
    pins = [PINS[stem]]
    if stem == "cva6-rv64":
        groups.append(owners-development)
        pins.append(PIN)
    require(set.union(*groups) == owners and sum(map(len, groups)) == len(owners), "scope partition")
    for group, pin in zip(groups, pins, strict=True):
        require(seal({k: r for k, r in full.items() if k[0] in group}) == pin, "process inventory drift")
    return (design, root, ref, delivery, owners, full), groups


def baseline(args, groups, prior, *, compiler=Extended):
    data = measure(*args, compiler=compiler)
    hashes = [digest([r for r in data["items"] if r["instance"] in owners]) for owners in groups]
    require(hashes == prior["compiler_sha256"], "H20 result drift")
    old = keyed(prior["processes"])
    actual = keyed(data["items"])
    require(old.keys() == actual.keys(), "changed keys")
    for key, row in actual.items():
        p = old[key]
        require(p["compiler"] == row["status"] and p["first_refusal"] == row.get("reason")
                and (p["scope"] == "development") == (key[0] in groups[0]), "status or scope drift")
    return data


def check(records, truth):
    require(records.keys() == truth.keys(), "missing or extra observation")
    counts, addresses = Counter(), set()
    for key, r in records.items():
        require(encode(r["identity"]) == encode(truth[key]), f"wrong first barrier {key}")
        reason, point, _, kind = r["identity"]
        addresses.add(tuple(point))
        counts[reason+" / "+kind] += 1
        if reason == INDEX:
            left, right = r["domain"]
            require(type(r["value"]) is int and right <= r["value"] <= left, "not a known in-range index")
        else:
            require(r["arms"] == [r["result_bits"]]*2, "nonuniform arms")
    return dict(observations=len(records), physical_starts=len(addresses), groups=dict(counts))


def run(reports, root, stem, folder):
    prior = history(folder, stem)
    args, groups = inventory(reports, root, stem)
    ref = args[2]
    oracle = expected(root, stem, prior, ref)
    require(seal_sites(oracle) == (FIRST if stem == "cva6-rv64" else digest([])), "source expectations")
    seen = {}
    original = baseline(args, groups, prior, compiler=instrument(seen))
    selected = {(r["instance"], r["slot"]) for r in original["items"]
                if r["instance"] not in groups[0] and r.get("reason") in (INDEX, TERNARY)}
    observations = {k: v for k, v in seen.items() if k[0] not in groups[0]}
    require(selected == observations.keys(), "unattributed refusal")
    stats = check(observations, oracle)
    rows = [dict(instance=o, slot=s, file=ref["files"][r["identity"][1][0]], **r)
            for (o, s), r in sorted(observations.items())]
    return dict(schema="h26_obstacles_v1", configuration_id=ref["configuration_id"],
                population_sha256=ref["population_sha256"], prior=prior["compiler_sha256"],
                scope_counts=[dict(Counter(r["status"] for r in original["items"]
                                           if r["instance"] in owners)) for owners in groups],
                summary=stats, items=rows)


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    result = run(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["summary"])
