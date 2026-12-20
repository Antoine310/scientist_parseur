"""One type of static information at a time, plus fresh controls."""
from pathlib import Path
import json
from cases import COMMON,CONTEXT,cases
from assemble import MODULE

CATEGORIES=('base','const','branch','bits','guard','writes','all')
REP=('rtl','effects')
# Input counters measured in the reference experiment. No predictions or scores.
INPUT={'rtl':{'D':26356,'C':6341},'effects':{'D':13110,'C':2786}}

def build():
    extra=json.loads(Path('annexes.json').read_text())
    out=[]
    by={q.key:q for q in cases}
    for stage in range(len(CATEGORIES)):
        for j,letter in enumerate(('D','C')):
            m=MODULE[letter]
            factors=[f for f in CATEGORIES if f in ('base','all') or f in extra[m]]
            if stage>=len(factors):continue
            for i,n in enumerate([1,4,2,6,3,5]):
                k=letter+str(n)
                f=factors[(stage+i+j*2)%len(factors)]
                annotation=(Path(m+'.facts').read_text() if f=='all' else '' if f=='base' else extra[m][f])
                delta='\n'+annotation if annotation else ''
                for source in (REP if (stage+i+j)%2==0 else REP[::-1]):
                    body=Path(m+('.sv' if source=='rtl' else '.txt')).read_text()+delta
                    msg='\n\n'.join((COMMON,CONTEXT[letter],'DOCUMENT DU MODULE\n'+body,'QUESTION\n'+by[k].question()))
                    bound=INPUT[source][letter]+len(delta.encode())+128
                    out.append([k,source+'_'+f,msg,bound])
    return out

if __name__=='__main__':
    Path('factors.json').write_text(json.dumps(build(),ensure_ascii=False,separators=(',',':')))
