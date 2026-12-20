"""Only the harness changes. Reuse the initial static analysis unchanged."""
from pathlib import Path
import re,json
from harness import PKGS
from isolate import isolate
from enrich import analyze
import pyslang as sl
MOD={'B':'branch_unit','T':'controller','R':'raw_checker','L':'lsu_bypass','M':'multiplier','I':'ibex_counter'}
ARGS={'B':'bp_resolve_t branchpredict_sbe_t exception_t fu_data_t','T':'bp_resolve_t','L':'lsu_ctrl_t bp_resolve_t'}
def wrap(letter):
    m=MOD[letter]
    s=Path('cva6.sv').read_text().splitlines()
    out=['module top_'+letter+';','import ariane_pkg::*;']
    out+=["function automatic config_pkg::cva6_cfg_t cfg();",
          "config_pkg::cva6_cfg_t x;","x=build_config_pkg::build_config(cva6_config_pkg::cva6_cfg);"]
    if letter=='T':out.append('x.DcacheFlushOnFenceI=1;')
    out+=["return x; endfunction","localparam config_pkg::cva6_cfg_t CVA6Cfg=cfg();"]
    for a,b in [(37,41),(43,53),(137,144),(157,172),(177,184)]:
        out.append('\n'.join(s[a-1:b]).rstrip().rstrip(',')+';')
    zeros=[]
    for direction,spec,name in re.findall(r'^ *(input|output) +(.+?) +(\w+_(?:ni|i|o)),? *$',Path(m+'.sv').read_text(),re.M):
        out.append(f'{spec} {name};')
        if direction=='input':
            value="fu_op'(0)" if spec=='fu_op' else "'0"
            zeros.append(f'{name}={value};')
    args=','.join('.'+v+'('+v+')' for v in ['CVA6Cfg']+ARGS.get(letter,'').split())
    if letter=='I':args='.CounterWidth(36),.ProvideValUpd(1)'
    out+=[f'{m} #({args}) u_design(.*);','task automatic clear_inputs();',*zeros,'endtask']
    return '\n'.join(out)+'\n'
def annotations():
    c=sl.ast.Compilation()
    for name in PKGS+list(MOD.values()):
        c.addSyntaxTree(sl.syntax.SyntaxTree.fromFile(name+'.sv'))
    for letter in MOD:c.addSyntaxTree(sl.syntax.SyntaxTree.fromText(wrap(letter)+'endmodule\n'))
    tops={x.name:x for x in c.getRoot().topInstances}
    errors=[str(d.code) for d in c.getAllDiagnostics() if d.isError()]
    if errors: raise RuntimeError(errors)
    result={}
    for letter,m in MOD.items():
        inst=tops['top_'+letter].body.find('u_design')
        extras=isolate(c,inst,m+'.sv')
        # Omit an empty two-line table if there is no constant test.
        if not re.search(r'aux lignes \d',extras['branch']):del extras['branch']
        extras['all']=analyze(c,inst,m+'.sv')
        result[m]=extras
    return result
if __name__=='__main__':
    data=annotations()
    print({k:{f:len(v) for f,v in d.items()} for k,d in data.items()})
    Path('additional.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
