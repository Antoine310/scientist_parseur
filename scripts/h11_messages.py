"""Generate one isolated question at a time without importing the answer key."""
import json
from time import perf_counter_ns

from rtlprep.net_context import context
from scripts.h11_search import QUESTIONS, numbered, search

INSTRUCTION = """CVA6 RV64 cv64a6_imafdc_sv39. Visibilité locale, binaire, sans supposer
l'atteignabilité CPU. Les scénarios fixent des valeurs aux frontières internes.
Quel port de sortie pilote ce net du sommet et par quel port d'entrée
l'instance demandée le reçoit-elle ? Calculer la valeur au récepteur.
Répondre uniquement par un objet JSON de trois clés. ports est la liste
des deux noms de ports simples [sortie,entrée], values une liste d'entiers
décimaux (un résultat combinatoire ou un par front), citations une liste de
trois chaînes chemin:ligne sans doublon (les deux connexions et l'écriture
décisive de la sortie, dernière affectation effective). Les fichiers sont
numérotés et peuvent avoir des coupures. Si impossible, renvoyer {}."""
GUIDE = """Relations locales. write = ligne physique d'écriture. if ligne=yes/no
indique branche alors/sinon. Gardes partielles, aucune exécution garantie."""


def messages(files, data):
    for i, (net, sink, scenario) in enumerate(json.loads(QUESTIONS.read_bytes())):
        header = f"{INSTRUCTION}\nNet {net}, instance {sink}. {scenario}\n"
        start = perf_counter_ns()
        lexical = search(files, net)
        split = perf_counter_ns()
        base, expanded, notes = context(data, "cva6", net, sink)
        end = perf_counter_ns()
        for arm in "ABCD"[i%4:]+"ABCD"[:i%4]:
            start_render = perf_counter_ns()
            keep = dict(A=lexical, B=lexical, C=base, D=expanded)[arm]
            value = numbered(files, keep, dict(A=None, B=2, C=0, D=0)[arm])
            prefix = GUIDE+"\n"+notes+"\n" if arm == "D" else ""
            elapsed = perf_counter_ns()-start_render
            yield i, arm, header+prefix+value, elapsed+(split-start if arm in "AB" else end-split)
