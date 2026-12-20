"""Local integration tests after source retrieval, elaboration and simulation."""
from pathlib import Path
from collections import Counter
import json
from assemble import ARMS, MODULE, make_trials, cases
from enrich import generate
from oracle import testbench as make_tb

def test_balance():
    rows=make_trials()
    assert len(rows)==len(set((k,a) for k,a,_ in rows))==48
    assert {a for _,a,_ in rows}==set(ARMS)
    for i in range(0,len(rows),8):
        assert Counter(a for _,a,_ in rows[i:i+8])=={a:2 for a in ARMS}
    for i in range(4):
        assert set(Counter(a for _,a,_ in rows[i*2::8]+rows[i*2+1::8]).values())=={3}

def test_blind():
    facts=generate()
    for q in cases:
        m=MODULE[q.key[0]]
        assert facts[m]==Path(m+'.facts').read_text()
        assert q.drive not in facts[m] and q.problem not in facts[m]
        assert q.drive in make_tb()
        arms={a:p for k,a,p in make_trials() if k==q.key}
        for a,p in arms.items():
            raw=Path(m+('.sv' if a.startswith('rtl') else '.txt')).read_text()
            assert p.count(raw)==1 and p.count(q.question())==1
            assert p.count(facts[m])==int(a.endswith('_plus'))
            assert 'TEST '+q.key not in p
            assert 'truth.json' not in p
        for a in ('rtl','effects'):
            assert arms[a+'_plus'].replace('\n'+facts[m],'')==arms[a]
        assert len({p.split('DOCUMENT DU MODULE')[0] for p in arms.values()})==1

def test_oracle_shape():
    answers=json.loads(Path('truth.json').read_text())
    assert {k:len(v) for k,v in answers.items()}=={q.key:q.n for q in cases}
    assert all(type(z) is int for v in answers.values() for z in v)
    assert sum(map(len,answers.values()))==107
