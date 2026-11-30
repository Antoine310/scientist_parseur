"""Binary event-local decision tables for fixed packed word NBAs (PR130).

No global writer completeness, clock latency, X/Z, or historical promotion.
"""
from itertools import product
from .array_dependencies import Unsupported, layout
from .constant_indices import evaluate, scope_constants
from .bit_width_literals import literal_width
from .capture_audit import audit_capture
from .flow import _target_bases
from .symbols import SignalResolver
from .typed_layout import raw_layouts
from .walker_exclusion_audit import ancestors

MAX_PROCESSES = 64
MAX_STATEMENTS = 128
MAX_DEPTH = 16
MAX_GUARDS = 4
MAX_WRITES = 8
MAX_ROWS = 1024


def require(condition, reason):
    if not condition:
        raise Unsupported(reason)


def obj(node):
    return node if isinstance(node, dict) else {}


def named(node, resolve, raw, typ):
    require(node.get('kind') == 'NamedValue' and node.get('type') == typ
            and 'constant' not in node, 'unsupported_named_endpoint')
    sig = resolve(node)
    require(sig is not None and raw.get(sig) == typ, 'unproven_exact_endpoint')
    return sig


def selector(node, constants, upper):
    require((node.get('kind'), node.get('type')) in
            (('IntegerLiteral', 'int'), ('NamedValue', 'integer')),
            'unsupported_fixed_selector')
    if node.get('kind') == 'IntegerLiteral':
        require(literal_width(node)==32, 'unproven_selector_width')
    v = evaluate(node, constants)
    require(type(v) is int and 0 <= v <= upper, 'unproven_fixed_selector')
    return v


def zero_or_one(node, width):
    typ = 'logic' if width == 1 else f'logic[{width-1}:0]'
    leaf = obj(node.get('operand'))
    require(node.get('kind') == 'Conversion' and node.get('type') == typ
            and leaf.get('kind') == 'IntegerLiteral' and leaf.get('type') == f'bit[{width-1}:0]'
            and literal_width(leaf) == width, 'unsupported_binary_literal')
    value = evaluate(node, {})
    require(value in (0, 1), 'unproven_binary_literal')
    return value


def process_model(proc, resolve, raw, target, constants, site_map):
    """Compile the entire supported process, not just matched writes."""
    require(proc.get('kind') == 'ProceduralBlock' and proc.get('procedureKind') == 'AlwaysFF',
            'not_always_ff')
    shape = layout(raw.get(target))
    require(shape is not None and shape[0] == 'logic' and not shape[2]
            and len(shape[1]) == 2 and shape[1][0][1] == shape[1][1][1] == 0
            and 0 <= shape[1][0][0] < 32 and shape[1][1][0] == 31,
            'unsupported_packed_word_layout')
    upper = shape[1][0][0]
    body = obj(proc.get('body')); timing = obj(body.get('timing'))
    events = timing.get('events')
    require(body.get('kind') == 'Timed' and timing.get('kind') == 'EventList'
            and isinstance(events, list) and len(events) == 2, 'unsupported_event_scope')
    event_records = []
    for ev in events:
        require(isinstance(ev,dict) and ev.get('kind') == 'SignalEvent'
                and ev.get('edge') in ('PosEdge','NegEdge')
                and {k for k in ev if not k.startswith('source_')}=={'kind','expr','edge'},
                'unsupported_event')
        event_records.append({'edge': ev['edge'], 'signal': named(obj(ev.get('expr')),resolve,raw,'logic')})
    require({e['edge'] for e in event_records} == {'PosEdge','NegEdge'}
            and len({e['signal'] for e in event_records}) == 2, 'unsupported_event_scope')
    guards = set(); writes = {}; lanes = set(); budget = [MAX_STATEMENTS]

    def guard(node):
        require(node.get('type') == 'logic' and 'constant' not in node, 'unsupported_guard_type')
        k = node.get('kind')
        if k == 'UnaryOp' and node.get('op') in ('BitwiseNot','LogicalNot'):
            expr = obj(node.get('operand')); level = 0
        elif k == 'BinaryOp' and node.get('op') == 'Equality':
            expr = obj(node.get('left')); level = zero_or_one(obj(node.get('right')),1)
        else:
            expr = node; level = 1
        if expr.get('kind') == 'NamedValue':
            coord = (named(expr,resolve,raw,'logic'),0)
        else:
            base = obj(expr.get('value'))
            require(expr.get('kind') == 'ElementSelect' and expr.get('type') == 'logic'
                    and 'constant' not in expr and base.get('type') == f'logic[{upper}:0]',
                    'unsupported_guard_selection')
            coord = (named(base,resolve,raw,base['type']),selector(obj(expr.get('selector')),constants,upper))
        require(coord[0] != target, 'target_guard_alias')
        guards.add(coord)
        require(len(guards) <= MAX_GUARDS,'guard_budget')
        return coord,level

    def compile_stmt(node, depth=0):
        budget[0] -= 1
        require(budget[0] >= 0 and depth <= MAX_DEPTH,'statement_budget')
        if node is None:
            return ('seq',[])
        require(isinstance(node,dict),'malformed_statement')
        k = node.get('kind')
        if k in ('Empty','EmptyStatement'):
            return ('seq',[])
        if k in ('Block','List','StatementList'):
            require(k != 'Block' or node.get('blockKind') == 'Sequential','unsupported_block')
            children = node.get({'Block':'body','List':'list','StatementList':'statements'}[k])
            if isinstance(children,dict): children = [children]
            require(isinstance(children,list),'malformed_statement_list')
            return ('seq',[compile_stmt(child,depth+1) for child in children])
        if k == 'Conditional':
            cond = node.get('conditions')
            require(node.get('check') in (None,'None') and isinstance(cond,list) and len(cond)==1
                    and isinstance(cond[0],dict) and set(cond[0])=={'expr'}
                    and isinstance(node.get('ifTrue'),dict),'unsupported_conditional')
            return ('if',guard(obj(cond[0]['expr'])),compile_stmt(node['ifTrue'],depth+1),
                    compile_stmt(node.get('ifFalse'),depth+1))
        require(k == 'ExpressionStatement','unsupported_statement')
        a = obj(node.get('expr')); lhs=obj(a.get('left')); rhs=obj(a.get('right'))
        require(a.get('kind')=='Assignment' and a.get('isNonBlocking') is True
                and a.get('op') is None and a.get('timingControl') is None
                and a.get('type')==lhs.get('type')==rhs.get('type')=='logic[31:0]',
                'unsupported_nba')
        require(id(a) in site_map and id(a) not in writes,'unreconciled_assignment_occurrence')
        require(lhs.get('kind')=='ElementSelect' and 'constant' not in lhs
                and named(obj(lhs.get('value')),resolve,raw,raw[target])==target,'unsupported_target')
        lane = selector(obj(lhs.get('selector')),constants,upper); lanes.add(lane)
        if rhs.get('kind')=='NamedValue':
            src=named(rhs,resolve,raw,'logic[31:0]')
            require(src!=target,'target_data_alias')
            action={'kind':'sampled_word','source':src,'bits_lsb_first':list(range(32))}
        else:
            require(zero_or_one(rhs,32)==0,'nonzero_word_literal')
            action={'kind':'local_zero','value':0}
        row=site_map[id(a)]
        action.update(ast_path=row['ast_path'],flat_assignment_id=row['flat_assignment_id'],source_location=row['source'])
        writes[id(a)] = action
        require(len(writes)<=MAX_WRITES,'write_budget')
        return ('write',id(a))

    tree = compile_stmt(body.get('stmt'))
    require(len(lanes)==1 and set(writes)==set(site_map),'incomplete_or_multilane_process')
    lane = next(iter(lanes)); coordinates=sorted(guards)

    def execute(tree, values):
        if tree[0]=='write': return [tree[1]]
        if tree[0]=='seq': return [w for child in tree[1] for w in execute(child,values)]
        coord,level=tree[1]
        return execute(tree[2] if values[coord]==level else tree[3],values)
    rows=[]
    for levels in product((0,1),repeat=len(coordinates)):
        active=execute(tree,dict(zip(coordinates,levels)))
        action=writes[active[-1]] if active else {'kind':'local_hold'}
        rows.append({'levels':list(levels),'action':action,
                     'ordered_writes':[writes[i]['ast_path'] for i in active],
                     'overwritten_writes':[writes[i]['ast_path'] for i in active[:-1]]})
    return {'target':target,'outer_index':lane,'bits_lsb_first':list(range(32)),
            'events':event_records,'guard_coordinates':[{'signal':s,'bit':b} for s,b in coordinates],
            'truth_table':rows,'write_sites':list(writes.values()),'event_steps':1,'guaranteed_cycles':None}


def local_constants(chain):
    # Accept one direct elaborated generate-array iteration only. Its parameter
    # is a declaration, never an ordinal guessed from traversal or a folded tag.
    last_instance=max(i for i,(_,n) in enumerate(chain) if n.get('kind')=='Instance')
    scope=[n for _,n in chain[last_instance+1:] if n.get('kind') in ('GenerateBlock','GenerateBlockArray','Scope')]
    if not scope: return {}
    require(len(scope)==2 and scope[0].get('kind')=='GenerateBlockArray'
            and scope[1].get('kind')=='GenerateBlock' and scope[1].get('isUninstantiated') is not True,
            'unsupported_lexical_generate_scope')
    token=scope[0].get('loopVariable'); parts=token.split(maxsplit=1) if isinstance(token,str) else []
    require(len(parts)==2 and parts[0].isdecimal(),'unproven_generate_loop_identity')
    params=[n for n in scope[1].get('members',[]) if n.get('kind')=='Parameter']
    require(len(params)==1 and params[0].get('name')==parts[1] and params[0].get('type')=='integer'
            and params[0].get('isLocal') is True and params[0].get('isPort') is False
            and params[0].get('isBody') is True,'unproven_generate_parameter')
    constants=scope_constants(params)
    require(len(constants)==1,'unproven_generate_parameter_value')
    return constants


def audit_packed_nba(ast,index,graph,owner,target):
    """Explicit target query; all observed direct assignment sites reconciled.

    Reject unproven or overlapping processes atomically for this target.
    """
    census=audit_capture(ast,index,graph)
    raw=raw_layouts(index); resolver=SignalResolver(ast,index)
    resolve=lambda node:resolver.resolve_exact(owner,node)
    require(target in raw and target.startswith(owner+'.'),'unproven_target_query')
    groups={}
    for row in census['items']:
        if row['instance']!=owner: continue
        chain=ancestors(ast,row['ast_path']); assignment=chain[-1][1]
        bases,known,bounded=_target_bases(assignment.get('left'),owner,resolver.resolve_exact,[128])
        require(known and not bounded,'unresolved_observed_target')
        if target not in bases: continue
        require(bases=={target} and row['context']=='AlwaysFF','unsupported_observed_writer')
        procs=[(p,n) for p,n in chain if n.get('kind')=='ProceduralBlock']
        require(len(procs)==1,'unproven_process_identity')
        path,proc=procs[0]; const=local_constants(chain)
        entry=groups.setdefault(path,{'proc':proc,'constants':const,'sites':{}})
        require(entry['proc'] is proc and entry['constants']==const and id(assignment) not in entry['sites'],
                'process_occurrence_disagreement')
        entry['sites'][id(assignment)]=row
        require(len(groups)<=MAX_PROCESSES,'process_budget')
    require(bool(groups),'no_observed_target_writes')
    results=[]; lanes=set(); count=0
    for path,entry in sorted(groups.items()):
        item=process_model(entry['proc'],resolve,raw,target,entry['constants'],entry['sites'])
        require(item['outer_index'] not in lanes,'overlapping_observed_process_lanes')
        lanes.add(item['outer_index']); count+=len(item['truth_table'])
        require(count<=MAX_ROWS,'truth_table_budget')
        item['process_ast_path']=path;results.append(item)
    results.sort(key=lambda r:r['outer_index'])
    return {'schema_version':1,'scope':'explicit_packed_word_binary_event_local','target':target,
            'items':results,'counts':{'processes':len(results),'write_sites':sum(len(r['write_sites']) for r in results),'truth_rows':count},
            'observed_lanes':sorted(lanes),'unobserved_lanes':sorted(set(range(layout(raw[target])[1][0][0]+1))-lanes),
            'historical_replay_exact':True,'historical_graph_promoted':False,'new_historical_edges':0,
            'model_domain':'defined_binary_inputs_only','global_writer_completeness':'not_proven',
            'guard_feasibility':'not_proven','functional_influence':'not_proven','guaranteed_cycles':None,
            'design_coverage':'not_measured'}
