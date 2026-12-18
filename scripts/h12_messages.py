"""Signal search plus lexical process expansion on the pinned H11 snapshot."""
from collections import defaultdict
import json
from pathlib import Path
import re
from time import perf_counter_ns

from rtlprep.native_ledger import require
from rtlprep.net_context import context
from scripts.h11_search import numbered, search

BASE = Path(__file__).resolve().parents[1]/"benchmarks/h12"
NETS = ("flush_ctrl_if", "set_pc_ctrl_pcgen", "halt_ctrl")
QUERY = """CVA6 RV64 cv64a6_imafdc_sv39. Reconstituer la trace de i_frontend
via flush_ctrl_if, set_pc_ctrl_pcgen, halt_ctrl. Scénario binaire local.
VLEN=64, FETCH_ALIGN_BITS=2, RVH=0, RVS=RVA=DebugEn=1, DmBaseAddress=0,
HaltAddress=2048, DcacheFlushOnFence=DcacheFlushOnFenceI=0.
rst_ni=1, npc_rst_load_q=0, npc_q initial=258, speculative_q initial=0.
Constantes décimales predict_address=514, replay_addr=768, target_address=896,
pc_commit_i=1024, epc_i=1280, trap_vector_base_i=1536.
Chaque chaîne décrit les signaux actifs avant un front, autres événements
à zéro, - signifie aucun. Entrées stables et imposées à chaque étape.
P bp_valid, N if_ready, R replay, B réduction OR de is_branch.
M resolved_branch_i.(valid,is_mispredict)=(1,1), U=(0,1), T=(1,0),
sinon (0,0), mêmes entrées aux deux blocs. C flush_csr_i, F fence_i,
H halt_csr_i, E eret_i, S sfence_vma_i, X ex_valid_i, D set_debug_pc_i.
Répondre uniquement en JSON avec deux clés. trace est une liste de lignes,
une par front dans l'ordre. Chaque ligne contient sept entiers décimaux
[flush_i,set_pc_commit_i,icache_dreq_o.kill_s1,icache_dreq_o.kill_s2,
icache_dreq_o.vaddr,npc_q,speculative_q]. Observer les cinq premiers juste
AVANT le front, les deux derniers APRÈS les mises à jour non bloquantes.
refs est une liste de quatre numéros de ligne physiques entiers dans cet
ordre précis : branchement de la sortie de redirection commit du contrôleur
dans cva6.sv, branchement de l'entrée correspondante du frontend dans
cva6.sv, début de la dernière affectation effective de npc_d au dernier
pas dans frontend.sv, puis écriture de npc_q hors reset dans frontend.sv.
Les sources numérotées peuvent être discontinues. Si impossible, renvoyer {}."""
GUIDE = """Liaisons orientées et écritures candidates. write indique la ligne,
if ligne=yes/no la branche alors/sinon. Gardes partielles. Aucun ordre
de priorité déduit par le moteur."""


def expand(lines, indices):
    """Indentation heuristic, intentionally scoped to the pinned coding style."""
    result = set()
    blocks = []
    for i, line in enumerate(lines, 1):
        m = re.match(r"^(\s*)always_(?:comb|ff)\b.*\bbegin\b", line)
        if m:
            stop = next((j for j in range(i+1, len(lines)+1)
                         if lines[j-1].rstrip() == m[1]+"end"), None)
            require(stop is not None, "unclosed process")
            blocks.append((i, stop))
    for n in indices:
        bounds = [(i, j) for i, j in blocks if i <= n <= j]
        require(len(bounds) <= 1, "overlap")
        start, stop = bounds[0] if bounds else (max(n-2, 1), min(n+2, len(lines)))
        result.update(range(start, stop+1))
    return result


def sources(files, data):
    local = defaultdict(set)
    pattern = re.compile(r"\b(?:npc_q|speculative_q|icache_dreq_o\.(?:vaddr|kill_s[12])|"
                         r"speculative_d|is_mispredict)\s*<?=([^=]|$)")
    for f, lines in files.items():
        if not any(re.search(r"\bnpc_q\b", s) for s in lines):
            continue
        selected = {i for i, line in enumerate(lines, 1) if pattern.search(line.split("//")[0])}
        if selected:
            local[f] = expand(lines, selected)
    require(local, "missing local consumer")
    for mode in "ABCD":
        start = perf_counter_ns()
        keep = defaultdict(set)
        notes = []
        for net in NETS:
            if mode in "AB":
                rows = search(files, net)
            else:
                base, more, note = context(data, "cva6", net, "i_frontend")
                rows = more if mode == "D" else base
                notes.append(note)
            for f, indices in rows.items():
                keep[f].update(expand(files[f], indices) if mode == "B" else indices)
        for f, indices in local.items():
            keep[f].update(indices)
        extras = [GUIDE, *notes] if mode == "D" else []
        text = "\n".join([*extras, numbered(files, keep, None if mode == "A" else 0)])
        yield mode, text, perf_counter_ns()-start


def messages(files, data):
    views = {mode: text for mode, text, _ in sources(files, data)}
    for i, (_, seq) in enumerate(json.loads((BASE/"scenarios.json").read_bytes())):
        for mode in "ABCD"[i%4:]+"ABCD"[:i%4]:
            yield i, mode, f"{QUERY}\nÉtapes {json.dumps(seq)}\n{views[mode]}"
