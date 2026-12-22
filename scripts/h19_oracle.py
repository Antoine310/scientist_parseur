"""H19 reference: walk UP from each physical assignment, independently of native control."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_ledger import keyed, require
from rtlprep.runner import fingerprint
from scripts.lot3_hybrid import SCOPE, inputs


PINS = {
    "cva6-rv64": "35c4e44a9cf4ce34b95cb3a86f92391cd4f3efcd367f1a37e34e9f37a9e68800",
    "cv32e40p": "53aa6755660f4786cc672ef751342201dd9c89b8f51bc6c9bb15af7ef401d12f",
}


def panel(reports: Path, root: Path, stem: str):
    data = inputs(reports, stem)
    ref = data["native-census"]
    cfg = ref["configuration"]
    root = root.resolve()
    design = Design(root/"design.json", cfg["top"], tuple(root/p for p in cfg["sources"]),
                    tuple(root/p for p in cfg["includes"]), tuple(cfg["defines"]))
    owners = set(SCOPE) if stem == "cva6-rv64" else set(ref["instances"])
    expected = dict(ref, source_fingerprint=fingerprint(design))
    return design, expected, data["native-delivery"], owners


def parents(syntax, locate):
    """First physical token of each control and its lexical alternative, outside first."""
    path = []
    child = syntax
    for _ in range(256):
        parent = child.parent
        if parent is None:
            return ["unresolved", None, []]
        kind = parent.kind.name
        if kind == "ContinuousAssign":
            return ["continuous", None, []]
        if kind in {"AlwaysBlock", "AlwaysFFBlock", "AlwaysCombBlock", "AlwaysLatchBlock",
                    "InitialBlock", "FinalBlock"}:
            return [parent.keyword.rawText, locate(parent.keyword.location), path[::-1]]
        if kind == "ConditionalStatement":
            role = "else" if child.kind.name == "ElseClause" else "then"
        elif kind == "ForLoopStatement":
            role = "for"
        elif kind == "CaseStatement":
            if child.kind.name == "DefaultCaseItem":
                role = "default"
            else:
                alternatives = [part for part in parent.items if part.kind.name != "DefaultCaseItem"]
                role = "item" + str(alternatives.index(child))
        elif kind in {"SequentialBlockStatement", "ElseClause", "ExpressionStatement",
                      "TimingControlStatement", "StandardCaseItem", "DefaultCaseItem"}:
            child = parent
            continue
        else:
            return ["unresolved", None, []]
        path.append([locate(parent.getFirstToken().location), role])
        child = parent
    raise ValueError("syntax depth budget")


def oracle(design, root, ref, delivery, owners):
    physical = keyed(r for r in delivery["items"] if r["family"] == "assignment"
                     and r["instance"] in owners and r["status"] == "physical")
    records = {}

    def visit(owner, slot, family, node, locate):
        key = owner, slot
        if family == "assignment" and key in physical:
            require(locate(node.syntax.getFirstToken().location) == physical[key]["span"][0],
                    "assignment origin")
            records[key] = parents(node.syntax, locate)

    require(census(design, root, observe_location=visit) == ref, "reference drift")
    require(records.keys() == physical.keys(), "missing physical occurrence")
    return records


def seal(records):
    return digest([[o, s, *records[o, s]] for o, s in sorted(records)])


if __name__ == "__main__":
    reports, root, stem = sys.argv[1:]
    design, ref, delivery, owners = panel(Path(reports), Path(root), stem)
    paths = oracle(design, Path(root).resolve(), ref, delivery, owners)
    require(seal(paths) == PINS[stem], "oracle drift")
    print(stem, seal(paths), Counter(row[0] for row in paths.values()),
          Counter("item" if arm.startswith("item") else arm for _, _, p in paths.values() for _, arm in p))
