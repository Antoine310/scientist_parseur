"""Assignment-local array bit coordinates from elaborated slang type strings.

Explicit fixed dimensions; legacy continuous copies and, when linked
from the bounded bit-access visitor, selected procedural packed rows.
The existing signal and flat bit graphs are deliberately unchanged.
"""
from collections import Counter, defaultdict
import re
from .constant_indices import evaluate, scope_constants, integer_value
from .symbols import SignalResolver
from .complex_constructs import location, reference_summary

MAX_DIMENSIONS=4
MAX_WIDTH=1024
MAX_ROWS=2000
MAX_EDGES=16384
MAX_SCAN=50000
MAX_DEPTH=24
DIM=r"\[(\d{1,5}):(\d{1,5})\]"
TYPE=re.compile(r"(logic|bit)((?:"+DIM+r")*)(?:\$((?:"+DIM+r")+))?")

class Unsupported(ValueError):
    pass

def layout(raw):
    """Slang TypePrinter SystemName spelling: logic[P:Q]$[U:V]."""
    if not isinstance(raw,str) or len(raw)>128:
        return None
    m=TYPE.fullmatch(raw)
    if m is None:
        return None
    packed_text,_,_,unpacked_text,_,_=m.groups()[1:]
    packed=tuple((int(a),int(b)) for a,b in re.findall(DIM,packed_text))
    unpacked=tuple((int(a),int(b)) for a,b in re.findall(DIM,unpacked_text or ""))
    if len(packed)+len(unpacked)>MAX_DIMENSIONS:
        return None
    size=1
    for left,right in packed+unpacked:
        if max(left,right)>65535:
            return None
        size*=abs(left-right)+1
        if size>65536:
            return None
    if packed and abs(packed[-1][0]-packed[-1][1])+1>MAX_WIDTH:
        return None
    return m[1],packed,unpacked

def array_type(raw):
    # Identify even unsupported array spellings; never derive positions
    # from this predicate alone.
    return isinstance(raw,str) and ("$[" in raw or raw.count("[")>1)

def layouts(index):
    candidates=defaultdict(set)
    for instance in index["instances"]:
        for port in instance["ports"]:
            candidates[instance["path"]+"."+port["name"]].add(layout(port.get("type")))
    for signal in index["signals"]:
        name=signal.get("path") or signal["instance_path"]+"."+signal["name"]
        candidates[name].add(layout(signal.get("type")))
    return {name:next(iter(values)) for name,values in candidates.items()
            if len(values)==1 and None not in values}

def decompose(expr):
    """Unwrap bounded selection chains, retaining original selector nodes."""
    selections=[]
    for _ in range(MAX_DIMENSIONS+3):
        if not isinstance(expr,dict):
            break
        kind=expr.get("kind")
        if kind=="NamedValue":
            return expr,list(reversed(selections))
        if kind not in ("ElementSelect","RangeSelect"):
            break
        selections.append(expr)
        expr=expr.get("value")
    raise Unsupported("unsupported_selection_chain")

def contains_array(expr):
    # Only root selections/conversions are in scope, not arbitrary operators.
    for _ in range(MAX_DIMENSIONS+3):
        if not isinstance(expr,dict):
            return False
        if array_type(expr.get("type")):
            return True
        kind=expr.get("kind")
        if kind in ("ElementSelect","RangeSelect"):
            expr=expr.get("value")
        elif kind in ("Conversion","SignedConversion"):
            expr=expr.get("operand")
        else:
            return False
    return False

def selector_refs(expr,resolve):
    refs=set()
    for _ in range(MAX_DIMENSIONS+3):
        if not isinstance(expr,dict):
            break
        kind=expr.get("kind")
        if kind in ("Conversion","SignedConversion"):
            expr=expr.get("operand")
            continue
        if kind not in ("ElementSelect","RangeSelect"):
            break
        fields=("selector",) if kind=="ElementSelect" else ("left","right")
        for field in fields:
            refs.update(reference_summary(expr.get(field),resolve)["signal_references"])
        expr=expr.get("value")
    return sorted(refs)

def inside(index,dim):
    return min(dim)<=index<=max(dim)

def index_value(expr,constants,dim):
    value=evaluate(expr,constants)
    if value is None:
        raise Unsupported("dynamic_or_unproven_index")
    if not inside(value,dim):
        raise Unsupported("index_outside_declared_dimension")
    return value

def lane_order(left,right):
    width=abs(left-right)+1
    if width>MAX_WIDTH:
        raise Unsupported("lane_budget_exceeded")
    return list(range(right,left+(1 if left>=right else -1),1 if left>=right else -1))

def coordinates(expr,resolve,declared,constants,*,allow_conversion=False):
    """Return signal, unpacked indices, outer packed indices, LSB-first bits."""
    if not isinstance(expr,dict):
        raise Unsupported("malformed_expression")
    if allow_conversion and expr.get("kind") in ("Conversion","SignedConversion"):
        inner=expr.get("operand")
        outer_type=layout(expr.get("type"))
        inner_type=layout(inner.get("type")) if isinstance(inner,dict) else None
        # One explicit width-preserving integral conversion only.
        if (outer_type is None or inner_type is None or outer_type[0]!=inner_type[0]
                or outer_type[2] or inner_type[2] or len(outer_type[1])>1 or len(inner_type[1])>1):
            raise Unsupported("unproven_conversion")
        width=lambda t: abs(t[1][0][0]-t[1][0][1])+1 if t[1] else 1
        if width(outer_type)!=width(inner_type):
            raise Unsupported("width_changing_conversion")
        result=coordinates(inner,resolve,declared,constants)
        if len(result[3])!=width(outer_type):
            raise Unsupported("conversion_width_mismatch")
        return result
    base,selectors=decompose(expr)
    signal=resolve(base)
    typ=declared.get(signal)
    if signal is None or typ is None or layout(base.get("type"))!=typ:
        raise Unsupported("unproven_declared_layout")
    _,packed,unpacked=typ
    outer=unpacked+packed[:-1]
    if len(selectors)<len(outer):
        raise Unsupported("aggregate_selection_not_supported")
    indices=[]
    for dim,sel in zip(outer,selectors):
        if sel.get("kind")!="ElementSelect":
            raise Unsupported("outer_dimension_requires_element")
        indices.append(index_value(sel.get("selector"),constants,dim))
    remaining=selectors[len(outer):]
    if not packed:
        if remaining:
            raise Unsupported("extra_scalar_selection")
        bits=[0]
    elif not remaining:
        bits=lane_order(*packed[-1])
    elif len(remaining)!=1:
        raise Unsupported("extra_packed_selection")
    else:
        sel=remaining[0]
        if sel.get("kind")=="ElementSelect":
            bits=[index_value(sel.get("selector"),constants,packed[-1])]
        elif sel.get("selectionKind")=="Simple":
            left=index_value(sel.get("left"),constants,packed[-1])
            right=index_value(sel.get("right"),constants,packed[-1])
            if left!=right and (left>right)!=(packed[-1][0]>packed[-1][1]):
                raise Unsupported("range_direction_mismatch")
            bits=lane_order(left,right)
        else:
            raise Unsupported("indexed_part_select_not_supported")
    return signal,indices[:len(unpacked)],indices[len(unpacked):],bits

def unsigned_width(raw):
    if raw in ("int unsigned","integer unsigned"):
        return 32
    typ=layout(raw)
    if typ is None or typ[2] or len(typ[1])>1:
        return None
    return abs(typ[1][0][0]-typ[1][0][1])+1 if typ[1] else 1

def constant_unsigned_conversion(expr,constants):
    """Bounded nonnegative constant conversion; never trust folded tags alone."""
    if not isinstance(expr,dict) or expr.get("kind")!="Conversion":
        return None
    width=unsigned_width(expr.get("type"))
    operand=expr.get("operand")
    if width is None or not isinstance(operand,dict):
        return None
    input_width=unsigned_width(operand.get("type"))
    if input_width is None:
        return None
    if operand.get("kind")=="Call" and operand.get("subroutine")=="$unsigned":
        args=operand.get("arguments")
        if (not isinstance(args,list) or len(args)!=1 or not isinstance(args[0],dict)
                or "thisClass" in operand or "iterExpr" in operand
                or "iterVar" in operand or "inlineConstraints" in operand):
            return None
        arg=args[0]
        arg_width=32 if arg.get("type") in ("int","integer","int signed","integer signed") else unsigned_width(arg.get("type"))
        if arg_width!=input_width:
            return None
        value=evaluate(arg,constants)
        if value is None or ("constant" in operand and integer_value(operand["constant"])!=value):
            return None
    else:
        value=evaluate(operand,constants)
        if value is None:
            return None
    value &= (1<<width)-1
    if "constant" in expr and integer_value(expr["constant"])!=value:
        return None
    return width,value

def constant_assignment(assignment,resolve,declared,constants):
    """Return explicit constant destination coordinates, or None if unproven."""
    if (not isinstance(assignment,dict) or assignment.get("kind")!="Assignment"
            or assignment.get("isNonBlocking") is not False
            or "op" in assignment or "timingControl" in assignment):
        return None
    result=constant_unsigned_conversion(assignment.get("right"),constants)
    if result is None:
        return None
    width,value=result
    dest=coordinates(assignment.get("left"),resolve,declared,constants)
    if width!=len(dest[3]):
        raise Unsupported("constant_conversion_width_mismatch")
    return [{"target":dest[0],"target_unpacked_indices":dest[1],
             "target_packed_indices":dest[2],"target_bit":bit,"value":(value>>i)&1}
            for i,bit in enumerate(dest[3])]

def expand_assignment(assignment,resolve,declared,constants):
    if (not isinstance(assignment,dict) or assignment.get("kind")!="Assignment"
            or assignment.get("isNonBlocking") is not False
            or "op" in assignment or "timingControl" in assignment):
        raise Unsupported("not_plain_continuous_assignment")
    dest=coordinates(assignment.get("left"),resolve,declared,constants)
    src=coordinates(assignment.get("right"),resolve,declared,constants,allow_conversion=True)
    if len(src[3])!=len(dest[3]):
        raise Unsupported("assignment_width_mismatch")
    return [{"source":src[0],"source_unpacked_indices":src[1],"source_packed_indices":src[2],
             "source_bit":sb,"target":dest[0],"target_unpacked_indices":dest[1],
             "target_packed_indices":dest[2],"target_bit":db}
            for sb,db in zip(src[3],dest[3])]

def build_array_dependencies(ast,*,index,captured_assignments=None):
    from .packed_coordinates import expand as expand_packed, multidimensional
    resolver=SignalResolver(ast,index)
    declared=layouts(index)
    items=[]
    edges=[]
    constant_positions=0
    visited=0
    truncated=False
    links={}
    procedural=[]
    for link in captured_assignments or ():
        ordinal,flat,node,owner,constants,context_partial=link
        if not (multidimensional(node.get("left")) or multidimensional(node.get("right"))):
            continue
        if flat.get("assignment_kind")=="procedural":
            procedural.append(link)
        elif id(node) in links:
            links[id(node)]=None
        else:
            links[id(node)]=link
    def packed_retry(row,link):
        nonlocal constant_positions,truncated
        ordinal,flat,node,owner,constants,context_partial=link
        row.update(coordinate_evidence="pr71_fixed_packed",flat_assignment_id=ordinal)
        if context_partial:
            row["reason"]="unsupported_procedural_context"
            return
        if flat["target"]!=row["target"]:
            row["reason"]="assignment_target_identity_mismatch"
            return
        try:
            local,fixed=expand_packed(node,lambda n:resolver.resolve(owner,n),declared,constants)
            if len(edges)+constant_positions+len(local)+len(fixed)>MAX_EDGES:
                truncated=True
                raise Unsupported("edge_budget_exceeded")
            if not local and not fixed:
                raise Unsupported("empty_coordinate_assignment")
            if local:
                if any(e["target"]!=row["target"] for e in local):
                    raise Unsupported("assignment_target_identity_mismatch")
                row["source"]=local[0]["source"]
            if fixed and any(e["target"]!=row["target"] for e in fixed):
                raise Unsupported("assignment_target_identity_mismatch")
            edges.extend({**e,"assignment_id":len(items)-1} for e in local)
            constant_positions+=len(fixed)
            row.pop("reason",None)
            row.update(coverage="array_position_candidates",edge_count=len(local))
            if fixed:
                row["constant_target_positions"]=fixed
        except Unsupported as exc:
            row["reason"]=str(exc)
    pending=[(ast.get("design",{}).get("members",[]),None,{},0,False)]
    while pending:
        members,owner,inherited,depth,instance_parameters=pending.pop()
        if not isinstance(members,list):
            continue
        if depth>MAX_DEPTH or visited+len(members)>MAX_SCAN:
            truncated=True
            continue
        visited+=len(members)
        constants=scope_constants(members,inherited,instance_parameters=instance_parameters)
        for node in members:
            if not isinstance(node,dict) or node.get("isUninstantiated") is True:
                continue
            kind=node.get("kind")
            if kind=="Instance" and isinstance(node.get("body"),dict) and isinstance(node.get("name"),str):
                child=resolver.instance_path(node,owner)
                pending.append((node["body"].get("members",[]),child,{},depth+1,True))
            elif kind in ("GenerateBlock","GenerateBlockArray","Scope") and node.get("isUninstantiated") is not True:
                pending.append((node.get("members",[]),owner,constants,depth+1,False))
            elif kind=="ContinuousAssign" and owner is not None:
                assignment=node.get("assignment")
                if not isinstance(assignment,dict):
                    continue
                lhs,rhs=assignment.get("left"),assignment.get("right")
                if not (contains_array(lhs) or contains_array(rhs)):
                    continue
                if len(items)>=MAX_ROWS:
                    truncated=True
                    break
                resolve=lambda n:resolver.resolve(owner,n)
                row={"instance":owner,"source_location":location(assignment),
                     "coverage":"partial","edge_count":0,
                     "source_selector_references":selector_refs(rhs,resolve),
                     "target_selector_references":selector_refs(lhs,resolve)}
                # Base references remain available for partial rows.
                for side,expr in (("source",rhs),("target",lhs)):
                    try:
                        if side=="source" and isinstance(expr,dict) and expr.get("kind") in ("Conversion","SignedConversion"):
                            expr=expr.get("operand")
                        base,_=decompose(expr)
                        row[side]=resolve(base)
                    except Unsupported:
                        row[side]=None
                items.append(row)
                try:
                    fixed=constant_assignment(assignment,resolve,declared,constants)
                    if fixed is not None:
                        if len(edges)+constant_positions+len(fixed)>MAX_EDGES:
                            truncated=True
                            raise Unsupported("edge_budget_exceeded")
                        row.update(coverage="array_position_candidates",constant_target_coordinates=fixed)
                        constant_positions+=len(fixed)
                        continue
                    local=expand_assignment(assignment,resolve,declared,constants)
                    if len(edges)+constant_positions+len(local)>MAX_EDGES:
                        truncated=True
                        raise Unsupported("edge_budget_exceeded")
                    edges.extend({**e,"assignment_id":len(items)-1} for e in local)
                    row.update(coverage="array_position_candidates",edge_count=len(local))
                except Unsupported as exc:
                    row["reason"]=str(exc)
                    # Retain the legacy supported rows exactly. Retry only
                    # a linked continuous row that was already partial.
                    link=links.get(id(assignment))
                    if link is not None and not truncated:
                        row["legacy_reason"]=row["reason"]
                        packed_retry(row,link)
        if len(items)>=MAX_ROWS:
            truncated=True
            break
    # Reuse the bounded procedural visitor and its exact lexical
    # constants, guards, event metadata and artifact-local assignment ID.
    # No procedural expansion outside the original captured population.
    for link in procedural:
        ordinal,flat,node,owner,constants,context_partial=link
        if len(items)>=MAX_ROWS:
            truncated=True
            break
        resolve=lambda n:resolver.resolve(owner,n)
        lhs,rhs=node.get("left"),node.get("right")
        row={"instance":owner,"target":flat["target"],"source":None,
             "source_location":flat.get("source"),"coverage":"partial","edge_count":0,
             "assignment_kind":"procedural","procedure_kind":flat.get("procedure_kind"),
             "guards":flat.get("guards",[]),"events":flat.get("events",[]),
             "nonblocking":flat.get("nonblocking"),"timing_scope":flat.get("timing_scope"),
             "source_selector_references":selector_refs(rhs,resolve),
             "target_selector_references":selector_refs(lhs,resolve)}
        items.append(row)
        packed_retry(row,link)
    extension=[r for r in items if r.get("coordinate_evidence")=="pr71_fixed_packed"]
    counts=Counter(r["coverage"] for r in items)
    result={"schema_version":1,"scope":("fixed_array_copy_and_captured_procedural_packed_candidates"
            if extension else "direct_continuous_fixed_array_copy_candidates"),
            "items":items,"edges":edges,"counts":{"captured":len(items),
            "supported":counts["array_position_candidates"],"partial":counts["partial"],
            "edges":len(edges),"truncated":truncated},
            "caveat":"Separate unpacked and outer packed coordinates, not flattened offsets. " +
                     ("No arbitrary expressions, procedural priority, global writers, functional influence or proof."
                      if extension else "No arbitrary expressions, procedural arrays, global writers, functional influence or proof.")}
    if extension:
        result["packed_coordinate_extension"]={
            "captured":len(extension),
            "supported":sum(r["coverage"]!="partial" for r in extension),
            "partial":sum(r["coverage"]=="partial" for r in extension),
            "dynamic_edges":sum(r["edge_count"] for r in extension),
            "constant_positions":sum(len(r.get("constant_target_positions",[])) for r in extension),
            "scope":"artifact_local_flat_assignment_links_not_flat_bit_edges"}
    return result
