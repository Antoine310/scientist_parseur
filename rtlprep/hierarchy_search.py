"""Bounded local navigation from an elaborated port. No inference of influence."""
from collections import defaultdict, deque
from dataclasses import dataclass

from .native_ledger import require
from .raw_anchors import lex

MODES = ("lexical", "syntax", "active_syntax", "relations")
Point = tuple[int, int]


@dataclass(frozen=True)
class Statement:
    target: str
    reads: frozenset[str]


@dataclass(frozen=True)
class Source:
    words: dict[str, set[int]]
    statements: dict[Point, Statement]

    @classmethod
    def parse(cls, raw: bytes) -> "Source":
        """One module, single-line assignments. No symbol resolution here."""
        from pyslang.syntax import SyntaxTree
        require(len(raw) <= 16*1024*1024, "source budget")
        tokens, errors = lex(raw)
        tree = SyntaxTree.fromText(raw.decode())
        require(not errors and not len(tree.diagnostics), "syntax diagnostics")
        manager = tree.sourceManager
        headers, statements = [], {}

        def location(token):
            loc = token.location
            require(manager.isFileLoc(loc), "nonphysical syntax")
            point = manager.getLineNumber(loc), manager.getColumnNumber(loc)
            require(point in tokens and tokens[point][2] == token.rawText, "token drift")
            return point

        def collect(node):
            kind = node.kind.name
            if kind == "ModuleDeclaration":
                headers.append(location(node.header.getLastToken()))
            if kind not in {"AssignmentExpression", "NonblockingAssignmentExpression"}:
                return
            at = location(node.getFirstToken())
            lhs = node.left.getFirstToken()
            require(at not in statements and lhs.kind.name == "Identifier"
                    and location(node.getLastToken())[0] == at[0], "unsupported statement")
            reads = set()

            def identifier(token):
                if token.kind.name == "Identifier":
                    reads.add(token.rawText)

            node.right.visit(identifier)
            statements[at] = Statement(lhs.rawText, frozenset(reads))

        tree.root.visit(collect)
        require(len(headers) == 1, "one module required")
        words = defaultdict(set)
        for at, (_, kind, spelling) in tokens.items():
            if kind == "Identifier" and at > headers[0]:
                words[spelling].add(at[0])
        return cls(dict(words), statements)


@dataclass(frozen=True)
class Edge:
    slot: int
    at: Point
    target: str
    reads: tuple[str, ...]
    nba: bool


def walk(edges: list[Edge], seed: str, forward: bool, depth: int) -> dict:
    """Shortest distance to each assignment, retaining back and alternative edges."""
    require(1 <= depth <= 32 and len(edges) <= 10000, "walk budget")
    adjacent = defaultdict(list)
    require(len({edge.slot for edge in edges}) == len(edges), "duplicate edge")
    for e in edges:
        for name in e.reads if forward else (e.target,):
            adjacent[name].append(e)
    queue = deque([(seed, 0)])
    seen, visited, frontier = {seed}, {}, set()
    while queue:
        name, distance = queue.popleft()
        for edge in adjacent[name]:
            if edge.slot in visited:
                continue
            if distance == depth:
                frontier.add(edge.slot)
                continue
            visited[edge.slot] = distance + 1
            for other in (edge.target,) if forward else edge.reads:
                if other not in seen:
                    seen.add(other)
                    queue.append((other, distance + 1))
    return {"distance": sorted(visited.items()), "frontier": sorted(frontier)}


class InstanceIndex:
    """Never mix identities across compilations or instances."""

    def __init__(self, instance, source: Source, locate):
        self.owner = instance.hierarchicalPath
        self.source = source
        self.edges: list[Edge] = []
        self._symbols = {}
        self.ports = {}
        self.pins = {}
        for conn in instance.syntax.connections:
            if conn.kind.name == "Comma":
                continue
            require(conn.kind.name == "NamedPortConnection", "named connections required")
            name = conn.name.rawText
            at = locate(conn.name.location)
            require(at and name not in self.pins, "ambiguous pin")
            self.pins[name] = dict(pin=at, actual=None)
        for link in instance.portConnections:
            p = link.port
            require(p.name and p.name not in self.ports and p.direction.name in ("In", "Out")
                    and p.internalSymbol is not None, "unsupported formal")
            self.ports[p.name] = (p.direction.name, self._identity(p.internalSymbol))

            require(p.name in self.pins, "missing pin")
            value = link.expression
            if value is not None and value.kind.name == "Assignment":
                value = value.left
            if value is not None and value.kind.name == "NamedValue" and not value.hasHierarchicalReference:
                self.pins[p.name]["actual"] = value.symbol.hierarchicalPath
        require(self.ports.keys() == self.pins.keys(), "pin population")

    def from_actual(self, path: str, depth: int = 4) -> list:
        """All simple-name bindings. No guessing through an expression or open pin."""
        require(bool(path), "missing signal")
        return [self.search(name, depth) for name, pin in self.pins.items() if pin["actual"] == path]

    def _identity(self, symbol) -> str:
        key = symbol.hierarchicalPath
        require(key and self._symbols.setdefault(key, symbol) == symbol, "symbol collision")
        return key

    def add(self, slot: int, node, at: Point):
        """One body assignment from an active traversal, never a port adapter."""
        require(at in self.source.statements and not node.isCompound, "unsupported assignment")
        target = node.left
        while target.kind.name in ("ElementSelect", "RangeSelect", "MemberAccess"):
            target = target.value
        require(target.kind.name == "NamedValue" and not target.hasHierarchicalReference,
                "unsupported assignment target")
        reads = set()

        def value(expr):
            kind = expr.kind.name
            require(kind not in ("HierarchicalValue", "Call", "Assignment"), "nonlocal RHS")
            if kind == "NamedValue":
                require(not expr.hasHierarchicalReference, "nonlocal reference")
                reads.add(self._identity(expr.symbol))

        node.right.visit(value)
        self.edges.append(Edge(slot, at, self._identity(target.symbol),
                               tuple(sorted(reads)), node.isNonBlocking))

    def search(self, port: str, depth: int = 4) -> dict:
        require(port in self.ports, "unknown port")
        direction, symbol = self.ports[port]
        forward = direction == "In"
        syntax = {at for at, stmt in self.source.statements.items()
                  if (port in stmt.reads if forward else port == stmt.target)}
        active = {e.at for e in self.edges}
        path = walk(self.edges, symbol, forward, depth)
        direct = {s for s, d in path["distance"] if d == 1}
        sites = sorted((e.slot, *e.at) for e in self.edges if e.slot in direct)
        lines = dict(lexical=sorted(self.source.words.get(port, ())),
                     syntax=sorted({p[0] for p in syntax}),
                     active_syntax=sorted({p[0] for p in syntax & active}),
                     relations=sorted({line for _, line, _ in sites}))
        return dict(owner=self.owner, port=port, direction=direction, symbol=symbol, **self.pins[port],
                    lines=lines, sites=sites, walk=path)
