"""Ordered physical alternatives, without reachability claims."""
from .native_spans import bounds, require

FAMILIES = ("conditional", "conditional_operator", "case")


def region(syntax, node, locate):
    span = bounds(syntax, locate)
    origin = locate(node.sourceRange.start)
    require(origin and span[0] <= origin <= span[1], "branch_origin")
    return span


def qualifier(node, syntax):
    word = syntax.uniqueOrPriority.rawText
    require({"": "None_", "unique": "Unique", "unique0": "Unique0",
             "priority": "Priority"}.get(word) == node.check.name, "qualifier")
    return word


def case_items(node, syntax, locate):
    from pyslang.parsing import Token
    mode = syntax.caseKeyword.rawText
    modifier = syntax.matchesOrInside.rawText
    compare = {("case", ""): "Normal", ("casez", ""): "WildcardJustZ",
               ("casex", ""): "WildcardXOrZ", ("case", "inside"): "Inside"}
    require(compare.get((mode, modifier)) == node.condition.name, "case_mode")
    items, index, default = [], 0, False
    selector = region(syntax.expr, node.expr, locate)
    last = selector[1]
    for part in syntax.items:
        labels = []
        if part.kind.name == "DefaultCaseItem":
            require(not default and node.defaultCase is not None, "default")
            default = True
            stmt = node.defaultCase
        else:
            require(part.kind.name == "StandardCaseItem" and index < len(node.items), "case_item")
            group = node.items[index]
            index += 1
            expressions = [e for e in part.expressions if not isinstance(e, Token)]
            require(expressions and len(expressions) == len(group.expressions), "labels")
            labels = [region(s, e, locate) for s, e in zip(expressions, group.expressions)]
            stmt = group.stmt
        action = region(part.clause, stmt, locate)
        for start, end in [*labels, action]:
            require(start[0] == last[0] and start > last, "item_order")
            last = end
        items.append(dict(labels=labels, action=action))
    require(index == len(node.items) and default == (node.defaultCase is not None), "case_partition")
    return dict(selector=selector, items=items, mode=mode, modifier=modifier, qualifier=qualifier(node, syntax))


def branch(family, node, syntax, locate):
    if family == "case":
        return case_items(node, syntax, locate)
    require(len(node.conditions) == 1 and node.conditions[0].pattern is None, "pattern_or_multiple")
    predicate = region(syntax.predicate, node.conditions[0].expr, locate)
    if family == "conditional":
        flag = qualifier(node, syntax)
        yes = region(syntax.statement, node.ifTrue, locate)
        require((syntax.elseClause is None) == (node.ifFalse is None), "else_disagreement")
        no = region(syntax.elseClause.clause, node.ifFalse, locate) if node.ifFalse is not None else None
    else:
        flag = ""
        yes = region(syntax.left, node.left, locate)
        no = region(syntax.right, node.right, locate)
    require(predicate[1] < yes[0] and (no is None or yes[1] < no[0]), "branch_order")
    return dict(predicate=predicate, yes=yes, no=no, qualifier=flag)
