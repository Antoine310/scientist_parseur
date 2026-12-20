"""Static facts from elaborated SystemVerilog. No stimuli, questions or expected results."""
from collections import defaultdict
from pathlib import Path
import re
import pyslang as slang
from pyslang import ast
from harness import MODS
from enrich import config_only, analyze

def isolate(c,instance,file):
    code=Path(file).read_bytes()
    def raw(n):
        r=n.sourceRange
        assert r.start.buffer==r.end.buffer
        data=code[r.start.offset:r.end.offset].decode()
        return re.sub(r'\s+','',re.sub(r'//[^\n]*|/\*.*?\*/','',data,flags=re.S)).replace('inside{',' inside {')
    def line(n):return c.sourceManager.getLineNumber(n.sourceRange.start)
    def known(x):
        if x.constant is not None and x.type.bitWidth==1 and not x.constant.value.hasUnknown:
            return int(x.constant.value)
        return None
    def simple(x):
        bit=known(x)
        if bit is not None:return str(bit)
        if isinstance(x,ast.ConditionalExpression) and len(x.conditions)==1:
            cond=x.conditions[0].expr
            if known(cond)!=None:return simple(x.left if known(cond) else x.right)
            return '('+simple(cond)+'?'+simple(x.left)+':'+simple(x.right)+')'
        if isinstance(x,ast.BinaryExpression) and x.op.name in ('LogicalAnd','LogicalOr'):
            op='&&' if x.op.name=='LogicalAnd' else '||'
            a,b=simple(x.left),simple(x.right)
            neutral='1' if op=='&&' else '0'
            opposite='0' if neutral=='1' else '1'
            if opposite in (a,b):return opposite
            if a==neutral:return b
            if b==neutral:return a
            return '('+a+op+b+')'
        if isinstance(x,ast.UnaryExpression) and x.op.name=='LogicalNot':
            v=simple(x.operand)
            if v in ('1','0'):return str(1-int(v))
            return '!('+v+')'
        return '('+raw(x)+')' if isinstance(x,ast.BinaryExpression) else raw(x)

    # Resolve parameter reads. The table contains no predicates or line decisions.
    constants=defaultdict(set)
    reduced=defaultdict(set)
    seen=set()
    def collect(n):
        if isinstance(n,ast.MemberAccessExpression) and isinstance(n.value,ast.NamedValueExpression) and n.value.symbol.kind.name=='Parameter':
            cv=n.constant
            if cv is None:cv=n.eval(ast.EvalContext(instance.body))
            if cv.value is not None and not cv.value.hasUnknown:
                value=int(cv.value)
                constants[n.value.symbol.name,value].add(n.member.name)
        if isinstance(n,ast.ConditionalStatement):
            expr=n.conditions[0].expr
            if known(expr) is None:
                seen.add((line(n),raw(expr),simple(expr)))
    instance.body.visit(collect)
    # Copy the old branch and layout strings verbatim. Keep only the dynamic
    # tests previously exposed, with locations instead of standalone g labels.
    ref=analyze(c,instance,file).splitlines()
    result={}
    p=['Champs de paramètres résolus à l’élaboration, groupés par valeur.']
    for (root,v),names in sorted(constants.items()):
        p.append(root+' = '+(hex(v) if v>65535 else str(v))+' pour '+', '.join(sorted(names)))
    if constants:result['const']='\n'.join(p)
    result['branch']='\n'.join(ref[1:4])
    start=next(i for i,s in enumerate(ref) if s.startswith('Conditions simplifiées'))
    if start>4:result['bits']='\n'.join(ref[4:start])
    used={l.split('=',1)[1] for l in ref[start+1:] if re.match(r'^g[0-9]+=',l)}
    for at,old,new in sorted(seen):
        if new in used:reduced[new].add(at)
    assert set(reduced)==used
    g=['Conditions dynamiques après simplification. Lignes des tests if, noms du RTL.']
    for label,lines in reduced.items():
        g.append(','.join(map(str,sorted(lines)))+'  '+label)
    if reduced:result['guard']='\n'.join(g)
    # Independent traversal for write priorities. Do not select branches by
    # parameter value or simplify any right-hand sides or dynamic guards.
    w=['Écritures par cible, en ordre source dans chaque processus. Dernière écriture active par bit prioritaire. @ligne→source. Les gardes restent dans le module. * regroupe les grands case. Les écritures de structures et de champs peuvent se recouvrir.']
    def block(proc):
        if isinstance(proc,ast.GenerateBlockSymbol) and proc.isUninstantiated:return ast.VisitAction.Skip
        if not isinstance(proc,ast.ProceduralBlockSymbol):return
        writes=defaultdict(list)
        def walk(root,group=None):
            def accept(n):
                if isinstance(n,ast.CaseStatement) and len(n.items)>10 and not group:
                    for part in n.items:walk(part.stmt,line(n))
                    if n.defaultCase is not None:walk(n.defaultCase,line(n))
                    return ast.VisitAction.Skip
                if isinstance(n,ast.AssignmentExpression) and not n.isLValueArg:
                    key=raw(n.left)
                    value=raw(n) if n.isCompound else raw(n.right)
                    if len(value)>180:value='voir RTL'
                    site=f'@{group}→*' if group else f'@{line(n)}→{value}'
                    if site not in writes[key]:writes[key].append(site)
            root.visit(accept)
        walk(proc.body)
        rows=[key+'  '+'  '.join(v) for key,v in writes.items() if len(v)>1]
        if rows:w.extend(['Processus @'+str(line(proc.body))]+rows)
        return ast.VisitAction.Skip
    instance.body.visit(block)
    if len(w)>1:result['writes']='\n'.join(w)
    return {k:ref[0]+'\n'+v+'\n' for k,v in result.items()}

def derive():
    c,tb=config_only()
    return {m:isolate(c,tb.body.find('u_'+m),m+'.sv') for m in MODS}
if __name__=='__main__':
    import json
    Path('annexes.json').write_text(json.dumps(derive(),ensure_ascii=False,indent=2)+'\n')
