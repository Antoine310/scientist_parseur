"""Packed layouts and alias edges reachable from native package declarations."""
from collections import deque

from .native_packages import packages
from .native_positions import Refusal


def layouts(design, root, reference, previous):
    from pyslang import ast
    records = {}
    budget = 100000

    def inspect(catalog, known, anchor):
        pending = deque(s for s in known.values() if isinstance(s, ast.TypeAliasType))
        seen = {}

        def shape(t, depth=0):
            nonlocal budget
            budget -= 1
            if budget < 0 or depth > 64:
                raise ValueError("type traversal budget")
            if not t.isIntegral or not t.bitWidth:
                raise Refusal("non_integral")
            data = dict(kind=t.kind.name, width=t.bitWidth, signed=t.isSigned, four_state=t.isFourState)
            if isinstance(t, ast.TypeAliasType):
                if t not in catalog:
                    raise Refusal("foreign_alias")
                data["target"] = t.hierarchicalPath
                targets.append(t)
            elif isinstance(t, ast.PackedArrayType):
                data.update(left=t.fixedRange.left, right=t.fixedRange.right,
                            element=shape(t.arrayElementType, depth+1))
            elif isinstance(t, (ast.PackedStructType, ast.PackedUnionType)):
                if t.isTaggedUnion:
                    raise Refusal("tagged_union")
                data["fields"] = [dict(name=f.name, offset=f.bitOffset, source=anchor(f),
                                       layout=shape(f.type, depth+1))
                                  for f in t if isinstance(f, ast.FieldSymbol)]
            elif isinstance(t, ast.EnumType):
                data["base"] = shape(t.baseType, depth+1)
            elif not t.isSimpleBitVector:
                raise Refusal("unsupported_leaf")
            return data

        while pending:
            symbol = pending.popleft()
            name = symbol.hierarchicalPath
            if seen.setdefault(name, symbol) != symbol:
                raise ValueError("duplicate type identity")
            if name in records:
                continue
            row = dict(package=catalog[symbol], source=anchor(symbol))
            targets = []
            try:
                row["layout"] = shape(symbol.targetType.type)
                pending.extend(targets)
            except Refusal as exc:
                row["refusal"] = str(exc)
            records[name] = row

    if packages(design, root, reference, inspect_types=inspect) != previous:
        raise ValueError("changed package reference")
    return dict(schema="native_type_paths_v1", configuration_id=reference["configuration_id"],
                population_sha256=reference["population_sha256"], types=records)
