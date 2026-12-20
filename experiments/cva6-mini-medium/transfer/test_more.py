from pathlib import Path
import json,hashlib
from scenarios import cases
from additional import annotations,MOD
from panels import build
from simulate import parse,testbench as make_tb

def test_independent():
    data=json.loads(Path('additional.json').read_text())
    assert annotations()==data
    assert len(MOD)==6
    assert all('bits' not in views for views in data.values())
    assert len(cases)==24
    assert len({q.key for q in cases})==24
    assert Path('full.sv').read_text()==make_tb()
    assert parse(Path('sim.out').read_text())==json.loads(Path('targets.json').read_text())
    assert sum(len(v) for v in parse(Path('sim.out').read_text()).values())==321
def test_prompts():
    extras=annotations()
    rows=build()
    assert len(rows)==len(set(tuple(t[:2]) for t in rows))==240
    assert all(r[1].split('_')[1] in ('base','all') for r in rows[:96])
    assert all(r[1].split('_')[1] not in ('base','all') for r in rows[96:])
    lookup={(k,a):s for k,a,s,_ in rows}
    for q in cases:
        m=MOD[q.letter]
        for a in ('rtl','effects'):
            base=lookup[q.key,a+'_base']
            assert q.question() in base and 'targets.json' not in base
            assert Path(m+('.sv' if a=='rtl' else '.txt')).read_text() in base
            for k,ann in extras[m].items():
                s=lookup[q.key,a+'_'+k]
                assert s.count(ann)==1 and s.replace('\n'+ann,'')==base
        assert all(q.question() not in txt for txt in extras[m].values())
