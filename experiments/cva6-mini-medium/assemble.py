"""Form a balanced series, keeping contexts identical except for module text and static facts."""
from pathlib import Path
import json
from cases import COMMON, CONTEXT, cases

ARMS = ('rtl','rtl_plus','effects','effects_plus')
MODULE = {'D':'decoder','C':'commit_stage'}

def make_trials():
    out=[]
    for level in range(6):
        for slot in range(4):
            for j in (0,1):
                q=cases[2*level+j]
                letter=q.key[0]
                m=MODULE[letter]
                arm=ARMS[(slot+level+2*j)%4]
                name=m+('.sv' if arm.startswith('rtl') else '.txt')
                body=Path(name).read_text()
                if arm.endswith('_plus'):
                    body+='\n'+Path(m+'.facts').read_text()
                prompt='\n\n'.join((COMMON,CONTEXT[letter], 'DOCUMENT DU MODULE\n'+body, 'QUESTION\n'+q.question()))
                out.append([q.key,arm,prompt])
    return out

if __name__=='__main__':
    Path('trials.json').write_text(json.dumps(make_trials(),ensure_ascii=False,separators=(',',':')))
