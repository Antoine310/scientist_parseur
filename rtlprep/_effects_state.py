"""Ordered process-local updates and alpha conversion of private signals."""
from __future__ import annotations

from collections import Counter, defaultdict
import re

from pyslang import ast, syntax as syn

from ._effects_sv import IDENT, MAX_VISITS, Word, require


def locals_map(c, inst, buf, raw, active):
    """Rename only if all spellings, including declarations, resolve locally."""
    reserved = {p.name for p in inst.body.portList} | {p.name for p in inst.body.parameters}
    sites, decls, refs = defaultdict(set), defaultdict(set), defaultdict(set)
    for w in raw:
        if w.kind == "Identifier":
            sites[w.text].add(w.pos)
        if w.text in (".*", "bind", "force", "release", "alias", "defparam"):
            return {}
    count = 0

    def visit(n):
        nonlocal count
        count += 1
        require(count <= MAX_VISITS, "private symbol budget")
        if isinstance(n, (ast.GenerateBlockSymbol, ast.GenerateBlockArraySymbol)) and n.isUninstantiated:
            return ast.VisitAction.Skip
        if isinstance(n, ast.HierarchicalValueExpression):
            reserved.add(n.symbol.name)
        if isinstance(n, (ast.NetSymbol, ast.VariableSymbol)) and n.location.buffer == buf:
            if isinstance(n.syntax, syn.DeclaratorSyntax) and isinstance(
                    n.syntax.parent, (syn.NetDeclarationSyntax, syn.DataDeclarationSyntax)):
                decls[n.name].add(n.location.offset)
        if isinstance(n, ast.NamedValueExpression) and n.sourceRange.start.buffer == buf:
            sym = n.symbol
            if isinstance(sym, (ast.NetSymbol, ast.VariableSymbol)) and sym.location.buffer == buf:
                refs[sym.name].add(n.sourceRange.start.offset)

    c.getRoot().visit(visit)
    candidates = []
    for name in dict.fromkeys(w.text for w in active):
        if (name not in reserved and len(decls.get(name, ())) == 1
                and sites[name] == decls[name] | refs[name]
                and ("_" in name or len(name) > 6) and len(name) > 3):
            candidates.append(name)
    # Prefer letters that distinguish siblings sharing the same prefix/suffix.
    pieces = {n: re.findall("[a-zA-Z0-9]+", n) for n in candidates}
    freq = Counter(w for words in pieces.values() for w in words)
    used = set(sites) | reserved | {"IN", "OUT", "CFG", "LET", "EFFECTS"}
    mapping = {}
    for name, parts in pieces.items():
        if not parts:
            continue
        rare = min(parts, key=lambda x: freq[x])
        initials = "".join(p[0] for p in parts)
        options = [rare[:1], rare[:2], initials, parts[0][0]+rare[:2], initials[:2]+rare[-1]]
        options.extend(rare[:1]+str(j) for j in range(1, 100))
        short = next((x.upper() for x in options if x.upper() not in used
                      and IDENT.fullmatch(x) and len(x) < len(name)), None)
        if short:
            used.add(short)
            mapping[name] = short
    return mapping


def rename(words, mapping):
    return [Word(mapping.get(w.text, w.text), w.kind, w.pos) if w.kind == "Identifier" else w
            for w in words]


def equations(control):
    """Keep process boundaries. Conditions record SV branch choices, not logical negation."""
    processes = []

    def statements(stmt, updates, guards):
        if stmt["kind"] == "write":
            updates.append(dict(order=len(updates), guards=guards, **stmt))
        elif "sequence" in stmt:
            for child in stmt["sequence"]:
                statements(child, updates, guards)
        elif "test" in stmt:
            for arm in ("yes", "no"):
                if stmt[arm]:
                    statements(stmt[arm], updates, guards + [dict(test=stmt["test"], arm=arm)])
        elif "arms" in stmt:
            for arm in stmt["arms"]:
                condition = dict(selector=stmt["selector"], case=stmt["case"], label=arm["label"])
                statements(arm["body"], updates, guards + [condition])
        else:
            updates.append(dict(order=len(updates), guards=guards, retained=stmt))

    def visit(stmt):
        if "process" in stmt:
            updates = []
            statements(stmt["body"], updates, [])
            processes.append(dict(process=stmt["process"], event=stmt.get("event"), updates=updates))
        for child in stmt.get("members", []):
            visit(child)
        if "test" in stmt and "process" not in stmt:
            for arm in ("yes", "no"):
                if stmt[arm]:
                    visit(stmt[arm])
        if "loop" in stmt:
            visit(stmt["body"])

    visit(control)
    return processes


def delay_paths(control, processes, ports, mapping):
    """A direct scalar input shifted towards bit zero and sampled on the same edge."""
    members = control["members"]
    if len(processes) != 1 or any(
            "process" not in m and m["kind"] not in ("DataDeclaration", "drive") for m in members):
        return []
    p = processes[0]
    event = p["event"] or ""
    if not re.fullmatch(r"@\((?:negedge \w+ or )?posedge \w+(?: or negedge \w+)?\)", event):
        return []
    writes = p["updates"]
    if not writes or not all(w.get("scheduled") and IDENT.fullmatch(w["lhs"]) for w in writes):
        return []
    inputs = {x["name"] for x in ports if x["direction"] == "In" and x["bits"] == 1}
    widths, drivers = {}, {}
    for m in members:
        if m["kind"] == "DataDeclaration":
            match = re.fullmatch(r"(?:logic|reg)\[(\d+):0\] (\w+);", m["sv"])
            if match:
                widths[match[2]] = int(match[1]) + 1
        if m["kind"] == "drive":
            match = re.fullmatch(r"assign (\w+)=(.*);", m["sv"])
            if not match or match[1] in drivers:
                return []
            drivers[match[1]] = match[2]
    result = []
    for shift in writes:
        chain = shift["lhs"]
        match = re.fullmatch(r"\{(\w+)," + re.escape(chain) + r"\[(\d+)(?::1)?\]\}", shift["rhs"])
        if not match or match[1] not in inputs or widths.get(chain) != int(match[2]) + 1:
            continue
        if (int(match[2]) != 1 and ":1" not in shift["rhs"]) or int(match[2]) < 1:
            continue
        guards = shift["guards"]
        if len(guards) > 1 or any(g.get("arm") != "no" for g in guards):
            continue
        normal = [w for w in writes if w["guards"] == guards]
        if len({w["lhs"] for w in normal}) != len(normal):
            continue
        if any(w not in normal and (not guards or w["guards"] != [
                dict(test=guards[0]["test"], arm="yes")]) for w in writes):
            continue
        for w in normal:
            rhs = drivers.get(w["rhs"], w["rhs"])
            if w is not shift and re.search(r"(?<![\w$])" + re.escape(chain) + r"\[0\]", rhs):
                target = mapping.get(w["lhs"], w["lhs"])
                via = mapping.get(chain, chain)
                if not re.fullmatch(r"[a-zA-Z0-9_&|!~^ ()\[\]]+", rhs):
                    continue
                expression = re.sub(r"[a-zA-Z_]\w*", lambda m: mapping.get(m[0], m[0]), rhs)
                result.append(f"Same arm, {match[1]}@n via {via}[0] -> {target}@n+{widths[chain]}"
                              f" at earliest. {target}′={expression}")
    return result
