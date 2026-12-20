from pathlib import Path
import json
from bitcases import *
from bitbench import generate

def test_extra_decoder():
    prompts=build()
    assert len(prompts)==24
    gold=json.loads(Path('bittruth.json').read_text())
    assert len(gold)==6
    assert Path('bit_tb.sv').read_text()==generate()
    for k in PROBES:
        items={a:s for case,a,s,bound in prompts if case==k}
        assert len(items)==4
        for a in ('rtl','effects'):
            assert items[a+'_bits'].replace('\n'+json.loads(Path('annexes.json').read_text())['decoder']['bits'],'')==items[a+'_base']
            assert problem(k) in items[a+'_base']
            assert str(gold[k]) not in items[a+'_base']
        assert len(gold[k])==2*len(PROBES[k][2].split())
