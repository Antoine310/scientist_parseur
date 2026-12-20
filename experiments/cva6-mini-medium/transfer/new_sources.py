from fetch_sources import FILES,URL
from pathlib import Path
import urllib.request,hashlib
IBEX='https://raw.githubusercontent.com/lowRISC/ibex/b7dbf47a631d6b6485e3a06a8183d33dfc26c5d7/rtl/'
PUBLIC={'branch_unit.sv': '75bc1a0d86380835e3b6a8ceed3bdd95dd8d17458ea503839fe3e67364c38569',
        'controller.sv': 'ab22c8b7dae0c31e9c55cd524b5a804929d63a2c3b496b14d38aef4fa51373e3',
        'raw_checker.sv': '758273502e408f962340ca7a8ec1c35f1a9285ae88946f38300166b2756fa59c',
        'lsu_bypass.sv': 'e5405f82d34ff052e6d17846f88600258a2c13a6668196d8f6c6230a18ec8316',
        'multiplier.sv': 'eb546d486c0515fc2057d694e924c3575a649cc0beb9362a31498a22134eccf9',
        'ibex_counter.sv': '0e953e2e05b5070833029d0f6fed6d3a48fbd3c02dc05785962fb0d451425d8e'}
def sources():
    for path,sha in FILES.items():
        if path not in ('core/decoder.sv','core/commit_stage.sv'):
            yield URL+path,Path(path).name,sha
    for name,sha in PUBLIC.items():
        yield (IBEX if name.startswith('ibex') else URL+'core/')+name,name,sha
if __name__=='__main__':
    for url,name,sha in sources():
        with urllib.request.urlopen(url,timeout=45) as r:data=r.read()
        if hashlib.sha256(data).hexdigest()!=sha:raise ValueError(name)
        Path(name).write_bytes(data)
