from scenarios import cases,WHEN
from additional import MOD,wrap
from pathlib import Path
import json,re,sys
def lit(x):
    if re.fullmatch(r'-?\d+',x):
        v=int(x)
        if abs(v)>2147483647:return ('-' if v<0 else '')+f"64'd{abs(v)}"
    return x
def testbench():
    modules=[]
    for j,ch in enumerate(MOD):
        lines=[wrap(ch),'initial begin',f'#{10+j*200};']
        for q in cases:
            if q.letter!=ch:continue
            lines+=['clear_inputs(); #1; clk_i=1; #1; clk_i=0; rst_ni=1; #1;',f'$write("TEST {q.key}");']
            for row in q.rows:
                lines+=[' '.join(f'{name}={lit(v)};' for name,v in zip(q.columns.split(),row,strict=True)), '#1;']
                if WHEN[ch]=='after':lines.append("clk_i=1; #1;")
                probes=q.probes.split()
                lines.append('$write("'+' %0d'*len(probes)+'", '+', '.join(probes)+');')
                if WHEN[ch]=='before':lines.append('clk_i=1; #1;')
                lines.append('clk_i=0; #1;')
            lines+=['$display("");']
        lines+=['end','endmodule']
        modules.append('\n'.join(lines))
    return '\n'.join(modules)+'\nmodule full;\n'+'\n'.join(f'top_{c} i_{c}();' for c in MOD)+'\ninitial #1300 $finish;\nendmodule\n'
def parse(s):
    d={a[1]:list(map(int,a[2:])) for a in map(str.split,s.splitlines()) if a and a[0]=='TEST'}
    assert {k:len(v) for k,v in d.items()}=={q.key:len(q.probes.split())*len(q.rows) for q in cases}
    return d
if __name__=='__main__':
    if len(sys.argv)==1:Path('full.sv').write_text(testbench())
    else:Path('targets.json').write_text(json.dumps(parse(Path(sys.argv[1]).read_text()),indent=2))
