"""Freeze physical return paths independently of the H24 reader and the MCP adapter."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_hierarchy import elaborate
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel
from scripts.h21_audit import load
from scripts.h22_inputs import PINS as H21
from scripts.h23_physical import PINS as H23
from scripts.h23_physical_oracle import witness
from scripts.h24_lexical import REFERENCE
from scripts.h24_lexical_reference import reference
from scripts.h25_site_reference import frozen


def skipped(design, root: Path, names: list) -> tuple:
    from pyslang import parsing

    frontend, compilation, _ = elaborate(design)
    manager = frontend.sourceManager
    counts, occurrences, cache = Counter(), Counter(), {}

    def visit(token):
        if not isinstance(token, parsing.Token):
            return
        for item in token.trivia:
            if item.kind != parsing.TriviaKind.Directive:
                continue
            for part in getattr(item.syntax(), "disabledTokens", ()):
                if not part.rawText:
                    counts["empty"] += 1
                    continue
                loc = part.location
                if not manager.isFileLoc(loc):
                    counts["indirect"] += 1
                    continue
                if loc.buffer not in cache:
                    name = Path(manager.getFullPath(loc.buffer)).resolve().relative_to(root).as_posix()
                    require(name in names, "foreign disabled token")
                    cache[loc.buffer] = name
                occurrences[cache[loc.buffer], loc.offset, part.rawText] += 1

    for tree in compilation.getSyntaxTrees():
        tree.root.visit(visit)
    return occurrences, counts


def expected(reports: Path, root: Path, stem: str, folder: Path) -> tuple:
    data = load(reports, stem)
    physical = reference(data, root)
    require(digest(physical) == REFERENCE[stem], "lexer drift")
    design, census, _, _ = panel(reports, root, stem)
    for k in ("configuration_id", "population_sha256"):
        require(census[k] == data["census"][k], "foreign configuration")
    history = frozen(folder / "561.json", H21[stem][0])
    extra = witness(design, root, census, history)
    require(digest(extra) == H23[stem][1], "physical reference drift")
    names = [entry["file"] for entry in physical]
    lookup = {(names[r[0]], r[1]): r[6:] for r in extra}
    require(len(lookup) == len(extra), "duplicate origin")
    disabled, counts = skipped(design, root, names)
    counts.update(direct_visits=sum(disabled.values()), distinct=len(disabled))
    groups, targets = {}, defaultdict(set)
    for entry in physical:
        name = entry["file"]
        rows = groups[name] = []
        for row in entry["rows"]:
            offset, word, _, line, _ = row
            origin = lookup.pop((name, offset), None)
            if origin is not None:
                targets[name, line].add("H22")
            hits = disabled.pop((name, offset, word), 0)
            if hits:
                counts["matched"] += 1
                counts["matched_visits"] += hits
                counts["also_h22"] += origin is not None
                targets[name, line].add("disabled")
            rows.append(row + [origin])
    require(not lookup, "missing raw token")
    counts.update(unmatched=len(disabled), unmatched_visits=sum(disabled.values()))
    lines = defaultdict(list)
    for name, rows in groups.items():
        for row in rows:
            address = name, row[3]
            if address in targets:
                lines[address].append(row)
    report = dict(configuration_id=census["configuration_id"], population_sha256=census["population_sha256"],
                  raw_reference=REFERENCE[stem], origins=H23[stem][1], origin_count=len(extra),
                  tokens=sum(map(len, groups.values())), files=len(groups), groups=digest(groups),
                  disabled=dict(counts), unmatched=sorted([*key, n] for key, n in disabled.items()),
                  lines=len(lines), by_reason=dict(Counter("+".join(sorted(x)) for x in targets.values())),
                  keys=digest(sorted([*k, sorted(v)] for k, v in targets.items())))
    return report, groups, lines


if __name__ == "__main__":
    reports, root, stem, folder, target = sys.argv[1:]
    summary, _, _ = expected(Path(reports), Path(root).resolve(), stem, Path(folder))
    with Path(target).open("xb") as f:
        f.write(encode(summary))
    print(stem, digest(summary), summary["lines"], summary["disabled"], summary["by_reason"])
