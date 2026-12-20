import os,json,io,sys,hashlib
from pathlib import Path
import pytest
import capped, factors
from isolate import derive
from enrich import generate
from assemble import make_trials

def test_freeze():
    annotations=derive()
    assert annotations==json.loads(Path('annexes.json').read_text())
    assert len(annotations['decoder'])==5 and len(annotations['commit_stage'])==4
    for m,views in annotations.items():
        assert generate()[m]==Path(m+'.facts').read_text()
        assert '→' not in views['guard'] and 'aux lignes' not in views['const']
        assert 'Conditions dynamiques' not in views['writes']
    items=factors.build()
    assert len(items)==len(set(tuple(t[:2]) for t in items))==156
    assert hashlib.sha256(json.dumps(items,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()==capped.EXPECTED
    ref={(k,a):s for k,a,s in make_trials()}
    for k,a,s,bound in items:
        m=factors.MODULE[k[0]]
        base,kind=a.split('_')
        if kind in ('base','all'):
            assert s==ref[k,base+('_plus' if kind=='all' else '')]
        else:
            ann=annotations[m][kind]
            assert s.count(ann)==1
            assert s.replace('\n'+ann,'')==ref[k,base]
            assert 'instruction_i=32' not in ann and 'commit_instr_i[0].valid=1;' not in ann
        assert 'truth.json' not in s
    assert all(items[i][0]==items[i+1][0] and items[i][1].split('_')[1]==items[i+1][1].split('_')[1] for i in range(0,len(items),2))

@pytest.mark.parametrize('limited',[True,False])
def test_guard(monkeypatch,tmp_path,capsys,limited):
    rows=factors.build()[:10]
    monkeypatch.chdir(tmp_path)
    src=json.dumps(rows).encode()
    Path('factors.json').write_bytes(src)
    monkeypatch.setattr(capped,'EXPECTED',hashlib.sha256(src).hexdigest())
    monkeypatch.setattr(capped,'N',len(rows))
    monkeypatch.setattr(capped.time,'sleep',lambda n:None)
    cap=capped.price(rows[0][3],0,8192) if limited else 24500000000
    monkeypatch.setattr(capped,'LIMIT',cap)
    calls=[]
    class Mock:
        def open(self,req,timeout):
            p=json.loads(req.data)
            assert p['service_tier']=='flex' and p['max_output_tokens']==8192 and p['reasoning']['effort']=='medium'
            assert req.full_url=='https://api.openai.com/v1/responses' and p['store']==False
            calls.append(p['input'])
            it=rows[0][3] if limited else 1000
            return io.BytesIO(json.dumps(dict(model=p['model'],reasoning=p['reasoning'],service_tier='flex',status='completed',usage=dict(input_tokens=it,output_tokens=8192,total_tokens=it+8192,input_tokens_details={'cached_tokens':0},output_tokens_details={'reasoning_tokens':8100}),output=[dict(type='message',content=[dict(type='output_text',text='[3,4]')])])).encode())
    monkeypatch.setattr(capped.urllib.request,'build_opener',lambda *args:Mock())
    for end in (6,10):
        monkeypatch.setenv('OPENAI_API_KEY','test-credential')
        capped.run(end)
    assert len(calls)==(1 if limited else 10)
    assert 'test-credential' not in capsys.readouterr().out
    assert [json.loads(l)[1:3] for l in Path('usage.jsonl').read_text().splitlines()]==[r[:2] for r in rows[:len(calls)]]
    Path('factors.json').write_bytes(src+b' ')
    with pytest.raises(capped.Stop):capped.run(10)
