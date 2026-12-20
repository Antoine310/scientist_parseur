from pathlib import Path
import json
from scenarios import cases
from cases import COMMON
MOD={'B':'branch_unit','T':'controller','R':'raw_checker','L':'lsu_bypass','M':'multiplier','I':'ibex_counter'}
def build():
    extra=json.loads(Path('additional.json').read_text())
    out=[]
    for group in ('controls','isolated'):
        for slot in range(4):
            for j,ch in enumerate(MOD):
                m=MOD[ch]
                fs=['base','all'] if group=='controls' else [k for k in ('const','branch','guard','writes') if k in extra[m]]
                if slot>=len(fs):continue
                for i,q in enumerate(c for c in cases if c.letter==ch):
                    k=fs[(i+j+slot)%len(fs)]
                    ds='' if k=='base' else '\n'+extra[m][k]
                    sources=['rtl','effects']
                    if (i+j+slot)%2:sources.reverse()
                    for a in sources:
                        body=Path(m+('.sv' if a=='rtl' else '.txt')).read_text()+ds
                        msg='\n\n'.join((COMMON,'DOCUMENT DU MODULE\n'+body,'QUESTION\n'+q.question()))
                        out.append([q.key,a+'_'+k,msg,len(msg.encode())+128])
    return out
if __name__=='__main__':
    Path('factors.json').write_text(json.dumps(build(),ensure_ascii=False,separators=(',',':')))
