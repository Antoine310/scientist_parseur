"""Re-elaborate H16 and check the recorded operands against native syntax."""
from pathlib import Path

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_ledger import require
from rtlprep.runner import fingerprint
from scripts.h14_unfiltered import SCOPE


def replay(root: Path, reference: dict, writes: dict, refusals: dict, written: dict) -> dict:
    """Only call with a digest-pinned census. Keep no Slang nodes after traversal."""
    from pyslang.parsing import Token

    root = root.resolve()
    cfg = reference["configuration"]
    design = Design(root / "cva6-rv64.json", cfg["top"], tuple(root / p for p in cfg["sources"]),
                    tuple(root / p for p in cfg["includes"]), tuple(cfg["defines"]))
    observations, connections, symbols = {}, {}, {}

    def visit(owner, slot, family, node, locate):
        if owner not in SCOPE:
            return
        key = owner, slot
        if family == "instance":
            rows = reference["instances"][owner]["sites"]
            ids = [i for i, site in enumerate(rows) if site[0] == "connection"]
            connections.clear()
            connections.update(zip(ids, node.portConnections, strict=True))
            symbols.clear()
        if family in ("net", "variable"):
            symbols[node] = slot
        if family != "assignment":
            return
        row = writes[key]
        lhs, rhs = node.left, node.right
        obs = observations[key] = dict(lhs_kind=lhs.kind.name, rhs_kind=rhs.kind.name)
        if key in refusals:
            rec = refusals[key]
            require((rec["left"], rec["right"]) == (lhs.kind.name, rhs.kind.name), "operand kinds")
            if rec["status"] == "output_adapter":
                con = connections[rec["connection"]]
                require(con.expression == node and con.port.name == rec["port"]
                        and con.port.direction.name == "Out" and node.syntax is None
                        and not node.isCompound and not node.isNonBlocking and node.timingControl is None
                        and rhs.kind.name == "EmptyArgument", "output root")
                return

        words = []

        def collect(t):
            if isinstance(t, Token):
                at = locate(t.location)
                require(at is not None and not t.isMissing, "nonphysical token")
                words.append([at, t.rawText])

        node.syntax.visit(collect)
        if key in written:
            rec = written[key]
            require(words == rec["words"] and rec["status"] == "exact", "lexical receipt")
            op = rec["pivot"]
            obs.update(operator=words[op][1], rhs_written=words[op+1][0],
                       rhs_elaborated=locate(rhs.sourceRange.start))
            if row["reason"] == "compound":
                require(node.isCompound and obs["operator"] == "+=", "compound")
            else:
                require(row["reason"] == "operand_origin" and words[op+1][1] == "("
                        and obs["rhs_written"] != obs["rhs_elaborated"], "operand origin")
            return

        require([words[0][0], words[-1][0]] == row["span"]
                and [t for _, t in words] == row["lhs"] + [row["operator"]] + row["rhs"]
                and row["operator"] == ("<=" if node.isNonBlocking else "="), "physical syntax")
        # Resolve by declaration identity, never by spelling or source line.
        refs = set()

        def read(child):
            if child.kind.name == "NamedValue" and not child.hasHierarchicalReference:
                if child.symbol in symbols:
                    refs.add(symbols[child.symbol])

        rhs.visit(read)
        obs.update(reads=sorted(refs), target=symbols.get(lhs.symbol)
                   if lhs.kind.name == "NamedValue" and not lhs.hasHierarchicalReference else None)

    fresh = census(design, root, observe_location=visit)
    # This fingerprint includes absolute paths. All portable fields must match.
    require(fresh == dict(reference, source_fingerprint=fingerprint(design)), "native replay")
    require(observations.keys() == writes.keys(), "native assignments")
    return observations
