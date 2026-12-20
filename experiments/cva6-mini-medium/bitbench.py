from bitcases import PROBES
from harness import bench
from pathlib import Path
import sys,json
def generate():
    lines=[bench(),'initial begin']
    for k,(_,words,probe) in PROBES.items():
        lines.append(f'$write("TEST {k}");')
        expr=probe.replace('O.','instruction_o.').replace('X.','instruction_o.ex.').replace('flow','is_control_flow_instr_o').split()
        for word in words.split():
            lines.append(f"init(); instruction_i=32'h{word}; #1;")
            lines.append('$write("'+' %0d'*len(expr)+'", '+', '.join(expr)+');')
        lines.append('$display("");')
    return '\n'.join(lines+['$finish; end','endmodule',''])
if __name__=='__main__':
    if len(sys.argv)==1:Path('bit_tb.sv').write_text(generate())
    else:
        ans={v[1]:list(map(int,v[2:])) for v in (l.split() for l in Path(sys.argv[1]).read_text().splitlines()) if v and v[0]=='TEST'}
        assert {k:len(v) for k,v in ans.items()}=={k:2*len(p.split()) for k,(_,_,p) in PROBES.items()}
        Path('bittruth.json').write_text(json.dumps(ans,indent=2))
