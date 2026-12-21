"""Experimental per-instance projection. Requires the optional hierarchy extra."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any

import pyslang
from pyslang import ast, syntax as syn

from . import _effects_context, _effects_rules, _effects_moves, _effects_fold, _effects_state, _effects_words, _effects_format, _effects_guards
from ._effects_sv import (
    FRAME, IDENT, MAX_BYTES, VERSION, abbreviate, decode, facts, join, layout,
    packed_field, process_tree, reparse, require, specialize, tokens, value_string,
)
from .manifest import load_design
from .native_census import active_instances
from .native_hierarchy import elaborate


def open_design(path: Path):
    frontend, c, _ = elaborate(load_design(path))
    instances, _ = active_instances(c.getRoot().topInstances[0])
    return frontend, c, instances


def port_shape(t, *, nested: bool = False) -> str:
    """Packed fields count up from the LSB, dimensions follow declaration order."""
    t = t.canonicalType
    sign = " signed" if t.isSigned else ""
    if isinstance(t, ast.PackedArrayType):
        r = t.fixedRange
        inner = t.elementType.canonicalType
        if not nested and inner.isScalar and r.left == t.bitWidth - 1 and r.right == 0:
            return (f"[{t.bitWidth}]" if t.bitWidth > 1 else "") + sign
        element = port_shape(inner, nested=True) if not inner.isScalar else ""
        return f"[{r.left}:{r.right}]" + element + sign
    if isinstance(t, (ast.PackedStructType, ast.PackedUnionType)):
        parts = []
        for field in t:
            if not isinstance(field, ast.FieldSymbol):
                continue
            lo = field.bitOffset
            hi = lo + field.type.bitWidth - 1
            span = f"{hi}:{lo}" if hi != lo else str(lo)
            inner = field.type.canonicalType
            shape = port_shape(inner, nested=True)
            if isinstance(inner, ast.PackedArrayType) and inner.elementType.isScalar and (
                    inner.fixedRange.left == inner.bitWidth - 1 and inner.fixedRange.right == 0):
                shape = " signed" if inner.isSigned else ""
            parts.append(f"{field.name}[{span}]" + shape)
        return "{" + ",".join(parts) + "}" + sign
    if isinstance(t, ast.FixedSizeUnpackedArrayType):
        r = t.fixedRange
        return f"unpacked[{r.left}:{r.right}]" + port_shape(t.elementType, nested=True)
    if t.isIntegral:
        return ("" if t.bitWidth == 1 or nested else f"[{t.bitWidth}]") + sign
    return ":" + str(t)


def interface(inst, words, fields, children, *, shapes=True, state=False, context=True):
    lines = [VERSION + " " + inst.hierarchicalPath + " (" + inst.definition.name + ")"]
    by_direction = defaultdict(list)
    ports, values, unresolved = [], {}, []
    seen_shapes = {}
    for p in inst.body.portList:
        require(isinstance(p, ast.PortSymbol) and p.name and IDENT.fullmatch(p.name)
                and p.type.isFixedSize and p.type.bitstreamWidth, "unsupported port or interface")
        width = p.type.bitstreamWidth
        shape = port_shape(p.type) if shapes else (f"[{width}]" if width != 1 else "")
        exposed = shape
        if state and len(shape) > 40 and shape in seen_shapes:
            exposed = "(like:" + seen_shapes[shape] + ")"
        else:
            seen_shapes[shape] = p.name
        by_direction[p.direction.name.upper()].append(p.name + exposed)
        ports.append({"name": p.name, "direction": p.direction.name, "bits": width,
                      "signed": p.type.isSigned, "type": str(p.type), "shape": shape,
                      "four_state": p.type.isFourState})
        t = p.type.canonicalType
        if shapes and isinstance(t, ast.PackedArrayType) and t.elementType.bitWidth > 1:
            r, step = t.fixedRange, t.elementType.bitWidth
            if min(r.left, r.right) <= 0 <= max(r.left, r.right):
                lo = abs(r.right) * step
                by_direction[p.direction.name.upper()][-1] += f" (index 0=bits {lo+step-1}:{lo})"
    for direction, labels in by_direction.items():
        lines.append(direction + " " + " ".join(labels))

    visible = {w.text for w in words}
    for p in inst.body.parameters:
        if not isinstance(p, ast.ParameterSymbol) or not (p.isPortParam or (shapes and p.isBodyParam and not p.isLocalParam)):
            continue
        v = value_string(p.value)
        if (v is not None and not p.isOverridden and p.syntax is not None
                and tokens(p.syntax) and tokens(p.syntax)[-1].kind == "StringLiteral"):
            literal = tokens(p.syntax)[-1].text
            if literal.isascii() and literal[1:-1].isalnum() and int.from_bytes(
                    literal[1:-1].encode(), "big") == int(p.value.value):
                v = literal
        if v is not None:
            values[p.name] = v
        elif p.name in visible:
            unresolved.append(p.name)
    paths = {join(words[i:i+3]) for i in range(len(words)-2) if words[i+1].text == "."}
    # Generate predicates and type dimensions may disappear from the semantic walk.
    # Only use the declared packed layout of the parameter for such fields.
    for p in inst.body.parameters:
        if isinstance(p, ast.ParameterSymbol) and p.type.canonicalType.kind.name == "PackedStructType":
            for member in p.type.canonicalType:
                if isinstance(member, ast.FieldSymbol):
                    name = p.name + "." + member.name
                    if name in paths and name not in fields:
                        fields[name].add(packed_field(p, member))
    for name, candidates in sorted(fields.items()):
        if name in paths and len(candidates) == 1 and None not in candidates:
            values[name] = next(iter(candidates))
    if context and unresolved:
        unresolved = _effects_context.external(inst, words, values, unresolved)
    # Fully materialized port parameters have no remaining dependency in the body.
    active = {k: v for k, v in values.items() if not state or k in visible or "." in k
              or any(p.name == k and p.isBodyParam for p in inst.body.parameters
                     if isinstance(p, ast.ParameterSymbol))}
    if active:
        lines.append("CFG " + " ".join(k + "=" + v for k, v in active.items()))
    if shapes and any(isinstance(p, ast.ParameterSymbol) and p.isBodyParam and p.isOverridden
                      for p in inst.body.parameters):
        local = [f"{p.name}={value_string(p.value)}" for p in inst.body.parameters
                 if isinstance(p, ast.ParameterSymbol) and p.isLocalParam and value_string(p.value) is not None]
        lines.append(("CFG overrides defaults. " + " ".join(local)).rstrip())
    for imp in inst.definition.syntax.header.imports:
        lines.append(join(tokens(imp)))
    if unresolved:
        lines.append("EXTERNAL " + " ".join(unresolved) + " (selected fields above)")
    if children:
        lines.append("CHILDREN external " + " ".join(children))
    return lines, ports, values, unresolved


@dataclass
class Projection:
    view: str
    report: dict[str, Any]
    prefix: bytes
    suffix: bytes

    def rebuild(self, text: str | None = None) -> bytes:
        body = decode(self.view if text is None else text)
        return self.prefix + b"\n" + body.encode() + self.suffix


def project(c, inst, *, specialize_if=True, aliases=True, shapes=True, propagate=True,
            state=True, transfers=True, guards=True, dependencies=True, transitions=True, rules=True, sampling=True, context=True) -> Projection:
    """Each call owns its traversal budget. The decoder receives only the resulting string."""
    options = dict(specialize_if=specialize_if, aliases=aliases, shapes=shapes, propagate=propagate,
                   state=state, transfers=transfers, guards=guards, transitions=transitions, rules=rules, sampling=sampling, context=context)
    remaining = 128

    def descend(symbol, depth):
        nonlocal remaining
        remaining -= 1
        require(remaining >= 0 and depth <= 16, "dependency hierarchy too large")
        result = _local(c, symbol, **options)
        if not dependencies or not result.report["children"]:
            return result
        evidence = {}
        result.view = re.sub(r"^CHILDREN external .*\n", "", result.view, flags=re.MULTILINE)
        for child in _effects_guards.direct_children(symbol):
            path = child.hierarchicalPath
            bindings = _effects_guards.bindings(child)
            matched = all(formal == actual for formal, actual in bindings)
            wiring = "same port names" if matched else " ".join(
                f"{key}={value or '?'}" for key, value in bindings)
            try:
                sub = descend(child, depth + 1)
            except (ValueError, RuntimeError, OverflowError) as err:
                evidence[path] = dict(status="partial", reason=str(err))
                result.view += _effects_guards.CONTEXT + path + " external SV required\n"
                continue
            evidence[path] = dict(status="projected", bindings=bindings, report=sub.report)
            section = sub.view
            if matched and rules and shapes and not depth and result.view.startswith("SV2 "):
                section = _effects_rules.shared_inputs(result.report, sub.report, section)
                if section != sub.view and decode(section) != decode(sub.view):
                    section = sub.view
                if section != sub.view:
                    evidence[path]["inherited_inputs"] = True
                    evidence[path]["section_sha256"] = sha256(section.encode()).hexdigest()
            result.view += (_effects_guards.CONTEXT + path.removeprefix(symbol.hierarchicalPath + ".")
                            + " " + wiring + "\n" + section)
            require(len(result.view.encode()) <= MAX_BYTES, "dependency text too large")
        result.report["dependencies"] = evidence
        result.report["view_sha256"] = sha256(result.view.encode()).hexdigest()
        return result

    return descend(inst, 0)


def _local(c, inst, *, specialize_if, aliases, shapes, propagate, state, transfers, guards, transitions, rules, sampling, context) -> Projection:
    manager = c.sourceManager
    n = inst.definition.syntax
    require(isinstance(n, syn.ModuleDeclarationSyntax) and inst.isModule, "not a module")
    buf = n.header.sourceRange.start.buffer
    source = manager.getSourceText(buf).removesuffix("\0").encode()
    require(len(source) <= MAX_BYTES, "source too large")
    lo, hi = n.header.sourceRange.end.offset, n.endmodule.location.offset
    require(0 < lo <= hi < len(source) and source[hi:].startswith(b"endmodule"), "invalid byte offsets")
    raw = [w for w in tokens(n, manager, buf) if lo <= w.pos < hi]
    require(all(source[w.pos:w.pos+len(w.text.encode())] == w.text.encode() for w in raw),
            "source token mismatch")
    require(not re.search(rb"(?m)^\s*[\x60](default_nettype|timescale|resetall|celldefine|unconnected_drive|begin_keywords|include)\b",
                          source[lo:hi]), "directive inside module body changes compilation context")
    branches, generates, fields, processes, children = facts(inst, manager, buf)
    cut, decisions = specialize(n, raw, branches, generates, manager, transfers) if specialize_if else (raw, [])
    if guards and specialize_if:
        cut = _effects_guards.conditions(inst, buf, cut, decisions)
    selected = cut
    cut, typed = _effects_fold.apply(inst, buf, cut, manager, decisions, propagate)
    if transfers:
        cut, protected = _effects_words.local_constants(c, inst, buf, cut, decisions)
    tree, node, words = reparse(join(cut))
    require([w.text for w in words] == [w.text for w in cut], "whitespace changed token stream")
    structure = process_tree(node, words, cut, manager, buf)
    if transfers:
        edits = _effects_words.unused_constants(node, words, protected, decisions)
        if edits:
            tree, node, words = _effects_words.rewrite(words, edits)
    lanes = _effects_fold.lanes(words, inst) if propagate else None
    if lanes:
        decisions.append(dict(reason="affine copies", source=[w.pos for w in cut if w.text == "assign"]))
        tree, node, words = reparse(lanes[0])
    lines, ports, values, unresolved = interface(inst, words, fields, children, shapes=shapes, state=state, context=context)
    if lanes and lanes[1]:
        lines.append(lanes[1])
    updates = _effects_state.equations(structure)
    mapping = {}
    if state:
        mapping = _effects_state.locals_map(c, inst, buf, selected, words) if aliases else {}
        words = _effects_state.rename(words, mapping)
        lines[0] = VERSION + " " + inst.definition.name
        lines.extend(_effects_state.delay_paths(structure, updates, ports, mapping))
    if transfers and mapping:
        tree, node, words = reparse(join(words))
        changed, node, words = _effects_words.combine(node, words, set(mapping.values()), ports, decisions)
        if changed is not None:
            tree = changed
    reserved = {p["name"] for p in ports} | {p.name for p in inst.body.parameters}
    pretty = transfers and not any(w.text in ("comb", "ff", "out", "in", "ports") for w in words)
    keys = {}
    display = words
    plain = lines.copy()
    if pretty and aliases:
        keys, display = _effects_format.port_keys(lines, words, ports, groups=sampling)
        if lanes and lanes[1] and rules:
            inverse = {v:k for k,v in keys.items()}
            for i, line in enumerate(lines):
                if line.startswith("unused "):
                    lines[i] = re.sub(r"[a-zA-Z_][\w$]*(?=\[)", lambda m: inverse.get(m[0], m[0]), line)
    constants = {}
    if pretty and aliases and context:
        constants, display = _effects_context.configuration(lines, display, values, reserved | set(keys))
    names, short = abbreviate(display, reserved | set(keys) | set(constants), 64 if aliases else 0)
    if keys or constants:
        keys_for_paths = {**keys, **constants}
        names = {name: re.sub(r"[a-zA-Z_][\w$]*", lambda m: keys_for_paths.get(m[0], m[0]), path)
                 for name, path in names.items()}
    names.update(constants)
    if names:
        lines.append("LET " + " ".join(k + "=" + v for k, v in names.items()))
    if pretty:
        lines[0] = "SV2 [bits] indent" + (" →assign" if any(w.text == "assign" for w in words) else "")
    elif state:
        lines.append("SV indent, [bits], <= scheduled" if updates else "SV indent, [bits]")
    else:
        lines.append("SV order per process. <= scheduled. Indent=block/case. [width] defaults to 1.")
    rendered = layout(node, short)
    if pretty:
        rendered = _effects_format.compact(rendered)
        rendered = _effects_format.outputs(lines, rendered, ports, keys, inline=sampling)
        if rules and lanes:
            rendered = _effects_rules.driven_lanes(lines, rendered, ports)
        rendered = _effects_format.inline_inputs(lines, rendered, ports, display)
        rendered = _effects_format.port_declarations(lines, rendered, ports, keys)
        lines = [line for line in lines if line not in ("IN", "OUT")]
        if "→" not in rendered:
            lines[0] = lines[0].removesuffix(" →assign")
        rendered = _effects_format.output_groups(_effects_format.squeeze(rendered))
    if pretty and transitions:
        rendered = _effects_moves.moves(rendered, set(mapping.values()), decisions)
        lines = _effects_format.interfaces(lines)
        if '"' not in rendered:
            rendered = _effects_format.parallel_zeros(rendered)
            rendered = _effects_format.initial_state(rendered)
        if "⇒" in rendered:
            lines[0] += " ⇒request"
        if "→" in rendered:
            lines[0] = lines[0].replace(" →assign", "")
            rendered = re.sub(r"(^ *|: )→", r"\1assign ", rendered, flags=re.M)
    if pretty and sampling and '"' not in rendered:
        rendered = _effects_format.column_copies(rendered)
    if pretty and rules:
        rendered = _effects_rules.compact(rendered, decisions)
    if pretty and context:
        rendered = _effects_context.compact(rendered, ports, keys, decisions)
    if guards:
        rendered = _effects_guards.factor(rendered, lines, decisions)
    view = "\n".join(lines) + FRAME + (rendered + "\n" if rendered else "")

    def check(text: str) -> None:
        restored = reparse(decode(text))[2]
        require([(w.kind, w.text) for w in restored] == [(w.kind, w.text) for w in words],
                "reconstruction changed tokens")

    try:
        check(view)
    except (ValueError, KeyError) as err:
        # A legal SV spelling may also look like notation. Keep all tokens.
        decisions.append(dict(reason="plain SV fallback", detail=str(err)))
        keys, names = {}, {}
        view = "\n".join(plain) + FRAME + join(words) + "\n"
        check(view)
    report = {
        "schema": VERSION, "frontend": pyslang.__version__, "instance": inst.hierarchicalPath,
        "module": inst.definition.name, "scope": "local instance body, active preprocessing",
        "source": Path(manager.getFullPath(buf)).name, "source_sha256": sha256(source).hexdigest(),
        "body_byte_range": [lo, hi], "body_tokens_before": len(raw), "body_tokens_after": len(words),
        "view_sha256": sha256(view.encode()).hexdigest(), "reconstruction": "tokens matched",
        "decisions": decisions, "aliases": {**keys, **names}, "ports": ports, "parameters": values,
        "external_parameters": unresolved, "children": children, "processes_before_folding": processes,
        "equivalence": "not established", "control": structure, "writes": typed,
        "state_updates": updates, "private_names": mapping,
    }
    return Projection(view, report, source[:lo], source[hi:])


def run(design: Path, instance: str | None = None, **kwargs) -> Projection:
    frontend, c, instances = open_design(design)
    key = instance or c.getRoot().topInstances[0].name
    require(key in instances, "unknown active instance " + key)
    return project(c, instances[key], **kwargs)


def save(result: Projection, directory: Path) -> None:
    directory.mkdir(exist_ok=False, parents=True)
    (directory / "effects.txt").write_text(result.view, encoding="utf-8")
    (directory / "audit.json").write_text(json.dumps(result.report, indent=2) + "\n", encoding="utf-8")
    (directory / "replay.sv").write_bytes(result.rebuild())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("design", type=Path)
    p.add_argument("--instance")
    p.add_argument("--out", type=Path, help="new directory for view, report and replay source")
    p.add_argument("--no-fold", action="store_true", help="keep every procedural and generate arm")
    p.add_argument("--no-alias", action="store_true", help="retain original identifiers")
    args = p.parse_args(argv)
    try:
        options = dict(specialize_if=not args.no_fold, aliases=not args.no_alias)
        result = run(args.design, args.instance, **options)
        if args.out:
            save(result, args.out)
        else:
            sys.stdout.write(result.view)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, RecursionError, OverflowError) as err:
        p.error(str(err))
    return 0


if __name__ == "__main__":
    sys.exit(main())
