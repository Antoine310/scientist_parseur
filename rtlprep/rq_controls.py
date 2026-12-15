"""Field-level control supplements. No execution or reachability inference."""
from .array_dependencies import Unsupported
from .capture_omissions import at
from .completeness_delta import snapshot
from .completeness_reference import digest
from .dynamic_conversion_candidates import require
from .instance_identity import instance_catalog
from .packed_members import STRUCT, observed_members, token
from .rq_control import descendants, projected
from .rq_enrichment import binary_origins, conversion, obstacles, selection
from .rq_expressions import compare_tree
from .rq_links import addresses
from .rq_population import reconcile
from .symbols import SignalResolver
from .typed_layout import Types


def member_bit(ast, node, instance, declarations, types, observations):
    """Match one scalar bit of a packed parameter, without inferring an offset."""
    base = node["value"]
    require(base["kind"] == "NamedValue" and node["type"] == "bit", "member_shape")
    addr, name = base["symbol"].split(maxsplit=1)
    paths = declarations.get(addr, [])
    require(len(paths) == 1 and paths[0].rsplit("/", 1)[0] == instance+"/body/members", "scope")
    decl = at(ast, paths[0])
    raw = base["type"]
    require(decl["kind"] == "Parameter" and decl["name"] == name and decl["type"] == raw
            and decl.get("value") and decl["value"] == base.get("constant"), "parameter")
    alias = types.types.get(raw, {})
    match = STRUCT.fullmatch(alias.get("target", ""))
    require(not types.truncated and match and alias["kind"] == "TypeAlias"
            and raw.split(" ", 1)[1].startswith(match[2]+"::"), "struct")
    field, member = token(node)
    entries = [s for s in match[1].split(";") if s and s.split()[-1] == member]
    forward, reverse = observations
    require(entries == ["bit "+member] and forward.get((raw, member)) == {field}
            and reverse.get(field) == {(raw, member)}, "field_identity")
    require(node.get("constant") in ("1'b0", "1'b1"), "non_binary_field")
    return dict(member=member, value=node["constant"][-1], declaration=paths[0],
                parameter=name, type_sha256=digest(alias), binding="serialized_member")


def guard_slot(view, slot, branch):
    if not view:
        return None
    guards = view["guards"]
    if not 0 <= slot < len(guards) or branch not in ("ifTrue", "ifFalse"):
        raise ValueError("invalid guard slot")
    guard = guards[slot]
    if guard["kind"] != "if" or guard["branch"] != ("then" if branch == "ifTrue" else "else"):
        raise ValueError("wrong guard branch")
    return guard["expression"]


def controls(ast, report, index, graph, before, linked):
    reconcile(report, before)
    left = linked["residual"]
    if linked["stage"] != 359 or digest(left) != linked["residual_sha256"]:
        raise ValueError("stale controls")
    rows = snapshot(report)
    groups = descendants(rows)
    owners, resolver = instance_catalog(ast), SignalResolver(ast, index)
    types, declarations = Types(ast), addresses(ast)
    observations = observed_members(ast, types)
    fields, controls = {}, {}
    for key, paths in left.items():
        row = rows[key]
        path, instance = row["ast_path"], row["instance_ast_path"]
        old = before["items"][key]
        if paths != [path] or old["status"] != "partial" or row["family"] not in ("conditional", "process"):
            raise ValueError("unexpected control identity")
        owner = owners[id(at(ast, instance))][0]

        def resolve(node, owner=owner):
            return resolver.resolve_exact(owner, node)

        links = []
        for assignment, slot in groups[key]:
            site = rows[assignment]
            view = projected(graph, site)
            if not view or row["family"] == "process":
                links.append(dict(assignment=assignment, projection="present" if view else "missing"))
                continue
            branch = site["ast_path"][len(path)+1:].split("/")[0]
            expression = guard_slot(view, slot, branch)
            prefix = path+"/conditions/0/expr"
            test = at(ast, prefix)
            if compare_tree(test, expression, resolve, lambda *_: None) != "partial":
                raise ValueError("changed comparison")
            positions = []
            for p, reason in obstacles(test, expression, resolve, prefix):
                node = at(ast, p)
                positions.append(p)
                if p in fields:
                    continue
                try:
                    if node["kind"] == "MemberAccess":
                        fact = member_bit(ast, node, instance, declarations, types, observations)
                    elif reason == "Conversion":
                        pair = conversion(node)
                        fact = dict(types=pair, **binary_origins(pair))
                    elif reason == "RangeSelect":
                        fact = selection(node, {})
                    else:
                        fact = dict(refusal=reason)
                except Unsupported as exc:
                    fact = dict(refusal=str(exc))
                fields[p] = dict(kind=node["kind"], **fact)
            links.append(dict(assignment=assignment, slot=slot, branch=branch, fields=sorted(positions)))
        controls[key] = links
    return dict(controls=controls, fields=fields, linked_sha256=digest(linked),
                baseline_sha256=digest(before["items"]), configuration=report["configuration_id"])
