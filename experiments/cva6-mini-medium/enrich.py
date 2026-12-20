"""Static facts from elaborated SystemVerilog. No stimuli, questions or expected results."""
from collections import defaultdict
from pathlib import Path
import re
import pyslang as slang
from pyslang import ast
from harness import bench, MODS, PKGS

def config_only():
    c=ast.Compilation()
    for src in PKGS+MODS:
        c.addSyntaxTree(slang.syntax.SyntaxTree.fromFile(src+'.sv'))
    c.addSyntaxTree(slang.syntax.SyntaxTree.fromText(bench()+'endmodule\n'))
    tb,=c.getRoot().topInstances
    errors=[str(d.code) for d in c.getAllDiagnostics() if d.isError()]
    if errors: raise RuntimeError(errors)
    return c,tb

def analyze(c,instance,file):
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

    fields=defaultdict(set)
    writes=defaultdict(list)
    eliminated=[]
    guards={}
    def guard(x):
        label=simple(x)
        return guards.setdefault(label,'g'+str(len(guards)+1))
    def walk(root,path=(),large=None):
        def accept(n):
            if isinstance(n,ast.ConditionalStatement):
                assert len(n.conditions)==1
                e=n.conditions[0].expr
                val=known(e)
                if val is not None:
                    eliminated.append((line(n),val))
                    arm=n.ifTrue if val else n.ifFalse
                    if arm is not None: walk(arm,path,large)
                else:
                    g=guard(e) if not large else ''
                    walk(n.ifTrue,path+(g,),large)
                    if n.ifFalse is not None:walk(n.ifFalse,path+('!'+g,),large)
                return ast.VisitAction.Skip
            if isinstance(n,ast.CaseStatement):
                sub=large or ((line(n),'&'.join(path+('*',)),'case') if len(n.items)>10 else None)
                for item in n.items:
                    label=raw(n.expr)+'='+','.join(raw(e) for e in item.expressions)
                    walk(item.stmt,path+(label,),sub)
                if n.defaultCase is not None:walk(n.defaultCase,path+(raw(n.expr)+'=default',),sub)
                return ast.VisitAction.Skip
            if isinstance(n,ast.AssignmentExpression):
                if n.isLValueArg:return
                key=raw(n.left)
                if large:
                    w=large
                else:
                    val=simple(n.right)
                    if n.isCompound:val=raw(n)
                    w=(line(n),'&'.join(path) or '-',val)
                if w not in writes[key]:writes[key].append(w)
        root.visit(accept)
    def scan(n):
        if isinstance(n,ast.MemberAccessExpression) and isinstance(n.value,ast.MemberAccessExpression):
            if n.value.type.bitWidth==n.value.value.type.bitWidth and n.type.bitWidth<n.value.type.bitWidth:
                low=n.member.bitOffset+n.value.member.bitOffset
                fields[raw(n.value.value),low+n.type.bitWidth-1,low].add(raw(n))
        if isinstance(n,ast.ProceduralBlockSymbol):walk(n.body)
        if isinstance(n,ast.ContinuousAssignSymbol):walk(n.assignment)
        if isinstance(n,ast.GenerateBlockSymbol) and n.isUninstantiated:return ast.VisitAction.Skip
    instance.body.visit(scan)
    out=['Annexe statique calculée sur la configuration instanciée, noms RTL originaux. Aucune entrée dynamique fixée.',
         'Conditions statiques éliminées par valeur du test (hors branches déjà retirées)']
    for v in (0,1):
        out.append(str(v)+' aux lignes '+','.join(str(a) for a,b in eliminated if b==v))
    if fields:
        out.append('Champs superposés de même position, bits inclusifs')
        for (root,h,l),items in sorted(fields.items()):
            out.append(f'{root}[{h}:{l}]='+','.join(sorted(k.removeprefix(root+'.') for k in items)))
    rows=[]
    for key,ws in writes.items():
        
        row=[]
        for at,cond,val in ws:
            if len(val)>320:val='voir RTL'
            row.append(f'{at}({cond})→{val}')
        rows.append(key+'  '+'  '.join(row))
    used=set(re.findall(r'\bg\d+\b',' '.join(rows)))
    out+=['Conditions simplifiées évaluées au site (g = garde, !g = branche contraire)']
    out+=[g+'='+expr for expr,g in guards.items() if g in used]
    out+=['Écritures candidates par cible textuelle. Ligne(gardes conjointes)→valeur. - sans garde, * grand case regroupé, détails dans le module. Dans un même processus, dernière écriture active par bit prioritaire. Les affectations globales et de champs se recouvrent. Boucles non déroulées. Liste partielle, sans preuve de faisabilité.']
    out+=rows
    return '\n'.join(out)+'\n'

def generate():
    c,tb=config_only()
    return {m:analyze(c,tb.body.find('u_'+m),m+'.sv') for m in MODS}

if __name__=='__main__':
    for m,text in generate().items(): Path(m+'.facts').write_text(text)
