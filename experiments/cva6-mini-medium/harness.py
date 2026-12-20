from pathlib import Path
import re
PKGS = ['config_pkg','cv64a6_imafdc_sv39_config_pkg','build_config_pkg','riscv_pkg','ariane_pkg']
MODS = ['decoder','commit_stage']

def bench():
    src=Path('cva6.sv').read_text().splitlines()
    out=['module tb;','import ariane_pkg::*;',
         'localparam config_pkg::cva6_cfg_t CVA6Cfg=build_config_pkg::build_config(cva6_config_pkg::cva6_cfg);']
    for start,end in [(37,41),(43,53),(99,125),(148,155),(351,375)]:
        block='\n'.join(src[start-1:end])
        out.append(block.rstrip().rstrip(',')+(';' if start!=351 else ''))
    inputs=[]
    for mod,params in [('decoder','branchpredict_sbe_t exception_t irq_ctrl_t scoreboard_entry_t interrupts_t INTERRUPTS'), ('commit_stage','exception_t scoreboard_entry_t')]:
        for typ,spec,name in re.findall(r'^ +(?:((?:input|output)) +)(.+?) +(\w+_(?:ni|i|o)),? *$',Path(mod+'.sv').read_text(),re.M):
            out.append(f'{spec} {name};')
            if typ=='input':
                val=spec+"'(0)" if 'riscv::' in spec else "'0"
                inputs.append(f'{name}={val};')
        args=', '.join(f'.{p}({p})' for p in ['CVA6Cfg']+params.split())
        out.append(f'{mod} #({args}) u_{mod}(.*);')
    out+=['task automatic init();',*inputs,"rst_ni=1;","endtask"]
    return '\n'.join(out)+'\n'

if __name__=='__main__':
    Path('tb.sv').write_text(bench()+'initial begin init(); #1; $display("ok %d",CVA6Cfg.XLEN); $finish; end\nendmodule\n')
