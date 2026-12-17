"""Generate isolated public CVA6 questions and offline resource estimates."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes
from scripts.check_local_writers import load
from scripts.check_rq_native_cost import tokenizer, RANK_SHA
from scripts.rq3_standard import RATES

CONFIG = "24fbbcee0d7cf4e1d7d60bf227fdbef5c2b79a54a914e5942cafdeced381420d"
FILES = dict(T="core/cva6.sv", S="core/csr_regfile.sv", C="core/controller.sv",
             F="core/frontend/frontend.sv")
PIN = {
    "T": "87d864b5b2095c6803b910f87b0d1b9537d0e2cac4dde9f7fa2f6d048791fc1d",
    "S": "3152a501f6eed8a3dd90fc425cfb3fb599311f7208616fd770a07e572d5aa764",
    "C": "ab22c8b7dae0c31e9c55cd524b5a804929d63a2c3b496b14d38aef4fa51373e3",
    "F": "8515ea2001726ffff2a23baa19ca5c1da02a85064027847e5ae836c309c45c19",
}
COMMON = """CVA6 RV64. Valeurs binaires aux interfaces, sans hypothèse d'atteignabilité CPU.
Répondre uniquement par un objet JSON avec trois listes : answer (résultats dans
l'ordre demandé), mechanism (témoins intermédiaires dans l'ordre demandé),
citations (lignes utiles sans doublon sous forme de chaînes identifiant:numéro).
Nombres décimaux, noms exacts sous forme de chaînes, null pour chaque résultat
indéterminé. Les extraits peuvent avoir des coupures. Citer les liaisons et
affectations décisives, avec leurs gardes si pertinentes."""
CONTROL = """Les deux options DcacheFlushOnFence et DcacheFlushOnFenceI valent 0.
DebugEn=1, set_debug_pc_i=0, halt_acc_i=0."""
PC = """Le contrôleur reçoit flush_csr_i=1, autres sources de flush à 0.
pc_commit_i=256, epc_i=512, trap_vector_base_i=768. Sauf indication contraire
eret_i=ex_valid_i=0. On lit le dernier résultat combinatoire du frontend."""
CLOCK = """rst_ni=1. Côté CSR, debug_mode_q=dcsr_q.step=debug_req_i=ex_i.valid=0,
mip_q & mie_q=0. Seul irq_i[1] peut être actif. Chaque couple (WFI,IRQ)
donne le test csr_op_i==WFI et irq_i[1] avant un front montant commun.
Entrées stables. Donner answer=[wfi_q,npc_q] après les mises à jour de
chaque front, en concaténant les couples. Donner dans mechanism les
valeurs successives de halt_i immédiatement avant chaque front."""


def question(level, variant):
    b = int(variant)
    if level == 1:
        return ("Dans T, suivre controller_i.halt_o jusqu'à i_frontend. Donner [fil, port d'entrée] "
                "et dans mechanism le nom de l'autre instance de commit raccordée à ce fil.",
                "Dans T, remonter controller_i.halt_csr_i jusqu'au bloc CSR. Donner [fil, port de sortie] "
                "et dans mechanism le nom de l'instance productrice.")[b]
    if level == 2:
        return (f"{CONTROL} halt_csr_i={b}, fence_active_q=fence_i_active_q={1-b}. "
                "Donner [halt_o,halt_frontend_o] et dans mechanism le nom de l'état "
                "directement lu par la seconde affectation.")
    prefix = CONTROL+" "+PC
    if level == 3:
        return (f"{prefix} wfi_q={b}. Donner [halt_i,npc_d] du frontend et dans mechanism "
                "les deux fils de T reliant la sortie d'arrêt CSR au frontend via le contrôleur.")
    if level == 4:
        return (f"{prefix} wfi_q=1, eret_i=1, ex_valid_i={b}. Donner [set_pc_commit_o,npc_d] "
                "et dans mechanism le nom du port d'adresse qui détermine npc_d.")
    if level == 5:
        return prefix+" "+CLOCK+" wfi_q initial=0. "+("Séquence (1,0),(0,1).", "Séquence (1,1),(0,0).")[b]
    require(level == 6, "level")
    return (f"{prefix} {CLOCK} Un seul front (0,1), eret_i={b}. "
            "wfi_q initial est inconnu, 0 ou 1. Ne rendre une valeur que si elle est unique.")


def sources(root, delivery):
    require(delivery["configuration_id"] == CONFIG, "wrong configuration")
    require(all(delivery["checksums"][path] == PIN[k] for k, path in FILES.items()), "pin drift")
    return {k: source_bytes(root, path, delivery["checksums"][path]).decode().splitlines()
            for k, path in FILES.items()}


def anchors(report, delivery):
    for k in ("configuration_id", "population_sha256", "files"):
        require(report[k] == delivery[k], "snapshot drift")
    names = {path: k for k, path in FILES.items()}
    active = set()
    for signal in ("cva6.halt_csr_ctrl", "cva6.halt_ctrl"):
        rows = [r for r in report["samples"] if r["signal"] == signal and
                r["address"][1][0] in ("cva6.controller_i", "cva6.i_frontend")]
        require(len(rows) == 1, "ambiguous halt link")
        active.update((names[report["files"][i]], n) for i, n in rows[0]["required"])
    require(len(active) == 7, "halt link coverage")
    return active


def select(level, links):
    def sites(k, *lines):
        return {(k, n) for n in lines}
    if level == 1:
        return sites("T", 712, 719, 720, 1158, 1161, 1222, 1227, 1389, 1407, 1409, 1410)
    halt = sites("C", 255, 257, 259, 260)
    if level == 2:
        return halt
    base = (links | halt | select(1, links) | sites("T", 721, 722, 723, 725, 726, 727, 728,
            1395, 1408, 1412, 1413, 1414, 1416) | sites("C", 95, 98, 218, 219, 224, 225,
            230, 236, 239, 249, 250) | sites("F", 389, 390, 391, 393, 394, 395, 405, 407, 410, 411))
    if level >= 5:
        base |= (sites("S", 2678, 2680, 2683, 2684, 2687, 2688, 2689, 2690, 2846, 2847, 2935,
                       2946, 3033) | sites("F", 419, 420, 422, 433, 435))
    return base


def packet(files, selected, q, arm):
    require(arm in ("F", "V", "R"), "unknown arm")
    require(all(1 <= n <= len(files[k]) for k, n in selected), "anchor range")
    parts = [COMMON, q]
    for k in sorted({k for k, _ in selected}):
        parts.append(k+" "+FILES[k])
        for n, line in enumerate(files[k], 1):
            if arm == "F" or (k, n) in selected or (arm == "V" and
                    any((k, n+i) in selected for i in (-2, -1, 1, 2))):
                parts.append(f"{k}:{n} {line}")
    return "\n".join(parts)


def build(files, links, enc, export=None):
    rows = []
    if export:
        export.mkdir()
    for level in range(1, 7):
        for variant in (0, 1):
            key = str(level)+"ab"[variant]
            q = question(level, variant)
            for arm in "FVR":
                text = packet(files, select(level, links), q, arm)
                size = len(enc.encode_ordinary(text))
                rows.append(dict(case=key, arm=arm, sha256=sha256(text.encode()).hexdigest(),
                                 input_estimate=size))
                if export:
                    (export/f"{key}-{arm}.txt").write_text(text)
    require(len({r["sha256"] for r in rows}) == len(rows) == 36, "duplicate message")
    return rows


def estimate(rows, output):
    require(type(output) is int and 0 <= output <= 2048, "output scenario")
    result = {}
    for arm in "FVR":
        counts = [r["input_estimate"] for r in rows if r["arm"] == arm]
        require(len(counts) == 12, "arm count")
        n, m = sum(counts), output*len(counts)
        result[arm] = dict(input_per_model=n, output_per_model=m, total_per_model=n+m,
                           largest_input=max(counts), nusd={model: n*t.input_rate + m*t.output_rate
                                                           for model, t in RATES.items()})
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "delivery", "report", "ranks"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--export", type=Path)
    args = cli.parse_args()
    data = load(args.delivery)
    rows = build(sources(args.root, data), anchors(load(args.report), data), tokenizer(args.ranks), args.export)
    print(json.dumps(dict(config=CONFIG, rank=RANK_SHA, rows=rows,
                          scenarios={n: estimate(rows, n) for n in (256, 2048)}), sort_keys=True))
