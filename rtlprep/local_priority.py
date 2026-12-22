"""Binary priority on isolated, fully covered always_comb blocks with pure expressions."""
from collections import defaultdict

from .control_text import headers, view
from .native_census import census
from .native_ledger import keyed, require
from .native_spans import bounds
from .temporal_contracts import NAME

OPS = {"Equality": "==", "Inequality": "!=", "BinaryAnd": "&", "BinaryOr": "|",
       "LogicalAnd": "&&", "LogicalOr": "||", "BinaryXor": "^"}
UNARY = {"LogicalNot": "!", "BitwiseNot": "~"}


def lane(events: list[dict], index: int) -> list[dict]:
    """Applicable alternatives in precedence order, with the default last."""
    require(type(index) is int and 0 <= index < 256 and len(events) <= 4096, "lane budget")
    terms = []
    for event in events:
        address = event["index"]
        tests = list(event["tests"])
        if type(address) is int:
            if address != index:
                continue
        else:
            require(type(address) is str and address, "selector")
            tests.append(f"({address} == {index})")
        terms.append(dict(slot=event["slot"], iteration=event["iteration"],
                          when=" && ".join(tests), value=event["value"]))
    require(terms and not terms[0]["when"], "no unconditional default")
    return terms[::-1]


def equation(terms: list[dict]) -> str:
    require(terms and not terms[-1]["when"], "missing default")
    result = terms[-1]["value"]
    for row in reversed(terms[:-1]):
        test, value = row["when"], row["value"]
        result = f"({test} ? {value} : {result})" if test else value
        require(len(result) <= 65536, "equation budget")
    return result


def explain(rule: dict, target: str, index: int) -> str:
    """Text for one result, backed by the structured paths, conditions and source spans."""
    item = rule["targets"][target]
    require(type(index) is int and 0 <= index < item["cells"], "target cell")
    lines = [f'{rule["instance"]} · {rule["file"]} · processus #{rule["process"]}',
             f'{target}, cellule {index}, {item["width"]} bits. Bloc combinatoire binaire isolé.',
             "Première condition vraie par ordre de priorité. Aucun front requis."]
    for row in lane(item["events"], index):
        site = rule["writes"][str(row["slot"])]
        pos = site["span"][0]
        i = "" if row["iteration"] is None else f' (indice {row["iteration"]})'
        condition = row["when"] or "défaut"
        lines.append(f'#{row["slot"]} L{pos[1]}:{pos[2]}{i}   {condition}  →  {row["value"]}')
        if not row["when"]:
            break
    return "\n".join(lines)


class _Block:
    """Read statements in semantic execution order and check each against the lexical receipt."""

    def __init__(self, owner, slot, selected, report, locate):
        self.owner, self.slot, self.locate = owner, slot, locate
        self.rows = {tuple(w["span"][0]): w for w in selected}
        require(0 < len(self.rows) == len(selected) <= 1024, "ambiguous writes")
        page = view(report, owner, [w["slot"] for w in selected])
        require(all(p[1] == "path" for p in page["paths"]), "partial text")
        self.frames = {tuple(f["header"]["span"][0]): f for f in page["frames"]}
        require(len(self.frames) == len(page["frames"]), "ambiguous header")
        self.writes, self.targets, self.symbols, self.iterators = {}, {}, {}, set()
        self.reads, self.visits, self.binding = set(), 0, None

    def visit(self, depth):
        self.visits += 1
        require(depth < 100 and self.visits <= 100000, "priority budget")

    def symbol(self, node):
        sym = node.symbol
        require(not node.hasHierarchicalReference and NAME.fullmatch(sym.name)
                and self.symbols.setdefault(sym.name, sym) == sym, "symbol identity")
        return sym.name

    def address(self, expr, depth):
        parent = expr.value.type
        require(parent.isIntegral and parent.kind.name == "PackedArrayType", "indexed shape")
        r = parent.fixedRange
        require(r.right == 0 and 0 <= r.left < 256, "index range")
        n, selector = r.left + 1, expr.selector
        if (self.binding and selector.kind.name == "NamedValue"
                and selector.symbol == self.binding[0]):
            index = self.binding[1]
            require(0 <= index < n, "iteration exceeds array")
            return n, index
        require(selector.type.isIntegral and not selector.type.isSigned
                and selector.type.bitWidth <= 8 and 2 ** selector.type.bitWidth == n,
                "dynamic index domain")
        return n, self.expr(selector, depth+1)

    def expr(self, node, depth=0):
        self.visit(depth)
        kind, t = node.kind.name, node.type
        require(t.isIntegral and not t.isSigned and 0 < t.bitWidth <= 65536, "unsigned expression")
        if kind == "NamedValue":
            require(node.symbol not in self.iterators, "iterator outside select")
            name = self.symbol(node)
            if node.symbol.kind.name == "Parameter":
                return self.literal(node.symbol.value.value, t.bitWidth)
            self.reads.add(name)
            return name
        if kind == "Conversion":
            require(node.isImplicit and t.bitWidth == node.operand.type.bitWidth, "conversion")
            return self.expr(node.operand, depth+1)
        if kind == "MemberAccess":
            require(NAME.fullmatch(node.member.name), "member")
            return self.expr(node.value, depth+1) + "." + node.member.name
        if kind == "ElementSelect":
            _, index = self.address(node, depth)
            return f"{self.expr(node.value, depth+1)}[{index}]"
        if kind == "BinaryOp" and node.op.name in OPS:
            left, right = self.expr(node.left, depth+1), self.expr(node.right, depth+1)
            return f"({left} {OPS[node.op.name]} {right})"
        if kind == "UnaryOp" and node.op.name in UNARY:
            return f"({UNARY[node.op.name]}{self.expr(node.operand, depth+1)})"
        if kind in {"IntegerLiteral", "UnbasedUnsizedIntegerLiteral"}:
            return self.literal(node.value, t.bitWidth)
        raise ValueError(f"unsupported expression {kind}")

    @staticmethod
    def literal(value, width):
        from pyslang import SVInt
        require(isinstance(value, SVInt) and not value.hasUnknown and width <= 1024
                and value.bitWidth == width and 0 <= int(value) < (1 << width), "literal")
        return f"{width}'d{int(value)}"

    def write(self, node, path, tests):
        require(node.kind.name == "Assignment" and not node.isCompound and not node.isNonBlocking
                and node.timingControl is None, "direct blocking write")
        span = bounds(node.syntax, self.locate)
        w = self.rows.get(tuple(span[0]))
        require(w and w["span"] == span and [(p["slot"], p["arm"]) for p in w["path"]] == path,
                "write path drift")
        lhs = node.left
        indexed = lhs.kind.name == "ElementSelect"
        cells, address = self.address(lhs, 0) if indexed else (1, 0)
        base = lhs.value if indexed else lhs
        require(base.kind.name == "NamedValue" and base.symbol.kind.name == "Variable"
                and base.symbol not in self.iterators, "target")
        name, width = self.symbol(base), lhs.type.bitWidth
        require(lhs.type.isIntegral and not lhs.type.isSigned and 0 < width <= 1024
                and width == node.right.type.bitWidth and cells*width == base.type.bitWidth, "write width")
        group = self.targets.setdefault(name, dict(cells=cells, width=width, indexed=indexed, events=[]))
        require((cells, width, indexed) == (group["cells"], group["width"], group["indexed"])
                and len(group["events"]) < 4096, "mixed or excessive writes")
        self.writes[str(w["slot"])] = dict(span=span, path=w["path"])
        group["events"].append(dict(slot=w["slot"], index=address, tests=tests,
                                    iteration=self.binding[1] if self.binding else None,
                                    value=self.expr(node.right)))

    def statement(self, node, path, tests, depth=0):
        self.visit(depth)
        kind = node.kind.name
        if kind == "Block":
            require(node.blockKind.name == "Sequential", "parallel statements")
            self.statement(node.body, path, tests, depth+1)
        elif kind == "List":
            for child in node.list:
                self.statement(child, path, tests, depth+1)
        elif kind == "VariableDeclaration":
            require(node.symbol in self.iterators, "local variable")
        elif kind == "ExpressionStatement":
            self.write(node.expr, path, tests)
        elif kind in {"ForLoop", "Conditional"}:
            at = self.locate(node.syntax.getFirstToken().location)
            require(at and tuple(at) in self.frames, "unaccounted control")
            frame = self.frames[tuple(at)]
            slot = frame["slot"]
            if kind == "ForLoop":
                d = frame["domain"]
                require(not self.binding and d, "unqualified loop")
                def constant_part(x):
                    require(x.kind.name in {"IntegerLiteral", "Conversion", "MemberAccess"}
                            or (x.kind.name == "NamedValue" and x.symbol.kind.name == "Parameter"),
                            "unsupported bound expression")

                node.loopVars[0].initializer.visit(constant_part)
                node.stopExpr.right.visit(constant_part)
                domain = range(d["start"], d["stop_exclusive"], d["step"])
                require(0 < len(domain) <= 256, "empty or excessive loop")
                for i in domain:
                    self.binding = node.loopVars[0], i
                    self.statement(node.body, path+[(slot, "for")], tests, depth+1)
                self.binding = None
            else:
                require(node.check.name == "None_" and len(node.conditions) == 1
                        and node.conditions[0].pattern is None, "qualified condition")
                test = self.expr(node.conditions[0].expr)
                self.statement(node.ifTrue, path+[(slot, "then")], tests+[f"({test})"], depth+1)
                if node.ifFalse is not None:
                    self.statement(node.ifFalse, path+[(slot, "else")], tests+[f"!({test})"], depth+1)
        else:
            raise ValueError(f"unsupported statement {kind}")

    def compile(self, node, files):
        require(node.procedureKind.name == "AlwaysComb", "combinational block required")

        def collect(x):
            if x.kind.name == "ForLoop":
                self.iterators.update(x.loopVars)

        node.body.visit(collect)
        self.statement(node.body, [], [])
        require(not self.reads.intersection(self.targets), "read of a local destination")
        require(set(self.writes) == {str(w["slot"]) for w in self.rows.values()}, "unvisited writes")
        span = bounds(node.syntax, self.locate)
        for group in self.targets.values():
            for i in range(group["cells"]):
                lane(group["events"], i)
        return dict(instance=self.owner, process=self.slot, span=span, file=files[span[0][0]],
                    writes=self.writes, targets=self.targets)


def compile_rules(design, root, ref: dict, delivery: dict, owners: set[str], requested: set) -> list:
    """Callers select entire processes. No question, reference equation or output list is used."""
    report = headers(design, root, ref, delivery, owners)
    groups = defaultdict(list)
    for row in report["items"]:
        groups[row["instance"], row["process"]].append(row)
    require(requested and all(type(s) is int for _, s in requested)
            and requested <= keyed(report["processes"]).keys(), "unknown process")
    results = {}
    for key in requested:
        require(groups[key] and all(w["status"] == "path" for w in groups[key]), "incomplete process")

    def observe(o, s, family, node, locate):
        if family == "process" and (o, s) in requested:
            block = _Block(o, s, groups[o, s], report, locate)
            rule = block.compile(node, ref["files"])
            rule.update(schema="local_priority_v1", configuration_id=ref["configuration_id"],
                        population_sha256=ref["population_sha256"])
            results[o, s] = rule

    require(census(design, root, observe_location=observe) == ref and results.keys() == requested,
            "priority population")
    return [results[k] for k in sorted(requested)]
