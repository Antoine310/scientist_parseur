"""Per-occurrence procedural control ancestry. No evaluation or write ordering."""
from collections import Counter

from .native_census import census
from .native_ledger import keyed, require
from .native_processes import KEYWORDS
from .native_spans import bounds

CONTROLS = {"conditional", "case", "procedural_loop"}
STATEMENTS = {"List", "Block", "Conditional", "Case", "ForLoop", "ExpressionStatement",
              "Empty", "Timed", "VariableDeclaration"}


def population(ref: dict, delivery: dict, owners: set[str]) -> dict:
    require(owners and owners <= ref["instances"].keys(), "foreign scope")
    require(all(delivery[k] == ref[k] for k in ("population_sha256", "configuration_id", "files"))
            and delivery["checksums"] == ref["configuration"]["files"], "foreign write receipt")
    writes = keyed(r for r in delivery["items"]
                   if r["family"] == "assignment" and r["instance"] in owners)
    expected = {(o, s) for o in owners for s, site in enumerate(ref["instances"][o]["sites"])
                if site[0] == "assignment"}
    require(writes.keys() == expected, "assignment denominator")
    return writes


def alternatives(family, node):
    """Use semantic arm membership, irrespective of shared physical coordinates."""
    if family == "conditional":
        yield "then", node.ifTrue
        if node.ifFalse is not None:
            yield "else", node.ifFalse
    elif family == "case":
        for i, group in enumerate(node.items):
            yield f"item{i}", group.stmt
        if node.defaultCase is not None:
            yield "default", node.defaultCase
    elif node.kind.name == "ForLoop":
        yield "for", node.body


def trace(design, root, ref: dict, delivery: dict, owners: set[str], *, inspect=None) -> dict:
    """Attach the native slot of each enclosing decision, from outermost to innermost."""
    from pyslang import ast
    writes = population(ref, delivery, owners)
    pending, processes, records = {}, {}, []
    budget = 5_000_000

    def spend():
        nonlocal budget
        budget -= 1
        require(budget >= 0, "control visit budget")

    def visit(owner, slot, family, node, locate):
        if owner not in owners:
            return
        if inspect is not None:
            inspect(owner, slot, family, node, locate)
        if family == "process":
            kind = KEYWORDS.get(node.procedureKind.name)
            syntax = node.syntax
            start = locate(syntax.keyword.location) if hasattr(syntax, "keyword") else None
            reason = None if kind and start else "process_origin"
            proc = dict(instance=owner, slot=slot, kind=kind, at=start, limit=reason)
            processes[owner, slot] = proc

            def mark(child):
                spend()
                if isinstance(child, ast.Statement) and child.kind.name not in STATEMENTS:
                    proc["limit"] = "statement_" + child.kind.name
                if isinstance(child, ast.BlockStatement) and child.blockKind.name != "Sequential":
                    proc["limit"] = "parallel"
                if isinstance(child, ast.AssignmentExpression):
                    require((owner, child) not in pending, "two process owners")
                    pending[owner, child] = (slot, [])

            node.body.visit(mark)
        elif family in CONTROLS:
            origin = locate(node.syntax.getFirstToken().location) if node.syntax else None
            for role, action in alternatives(family, node):
                def append(child):
                    spend()
                    if isinstance(child, ast.AssignmentExpression) and (owner, child) in pending:
                        _, path = pending[owner, child]
                        require(len(path) < 256 and (not path or path[-1]["slot"] < slot),
                                "duplicate arm or excessive path")
                        path.append(dict(slot=slot, at=origin, arm=role))
                action.visit(append)
        elif family == "assignment":
            w = writes[owner, slot]
            process, path = pending.pop((owner, node), (None, []))
            record = dict(instance=owner, slot=slot, process=process, path=path)
            records.append(record)
            if w["status"] != "physical":
                require(w["status"] in ("refused", "expanded"), "unknown receipt")
                record.update(status=w["status"], reason=w.get("reason"))
                return
            syntax = node.syntax
            require(syntax and bounds(syntax, locate) == w["span"]
                    and w["operator"] == ("<=" if node.isNonBlocking else "="), "write drift")
            record["span"] = w["span"]
            parent = syntax.parent.kind.name if syntax.parent else ""
            if process is None:
                record["status"] = "continuous" if parent == "ContinuousAssign" else "unresolved"
            else:
                limit = processes[owner, process]["limit"]
                if parent != "ExpressionStatement" or any(not item["at"] for item in path):
                    limit = "control_origin"
                record.update(status="partial" if limit else "path", reason=limit)

    require(census(design, root, observe_location=visit) == ref, "control census drift")
    require(not pending and keyed(records).keys() == writes.keys(), "control denominator")
    return dict(schema="native_control_v1", configuration_id=ref["configuration_id"],
                population_sha256=ref["population_sha256"], processes=list(processes.values()),
                items=records, totals=dict(Counter(r["status"] for r in records)))
