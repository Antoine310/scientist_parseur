# Après H17 · Quelles connaissances atteignent le modèle ?

[Feuille de route et intensités des huit lots](roadmap-objectifs-8-9.md#huit-lots-après-h17)

Point de départ de la [#544](https://github.com/Antoine310/scientist_parseur/pull/544)
au commit `05a7ca0df96c203f2ac8cebb03f8dd2fb2a57b72`. Cette note conserve
une analyse exploratoire hors ligne du corpus de développement CVA6.
Elle ne change aucun résultat publié et ne constitue pas un nouveau test LLM.

## Acquis à réutiliser

| Période indicative | Réutilisation pour la thèse |
|---|---|
| #1–15 | [Socle CLI et EDA](https://github.com/Antoine310/scientist_parseur/pull/1), manifestes, élaboration, simulation, formel, équivalence et consultation MCP. |
| #16–95 | Index, dépendances, expressions, sélections et premiers oracles sur des modules réels. Distinguer une arête de la fonction calculée. |
| #96–167 | Identités et inventaires des résidus. Conserver les refus et les populations historiques. |
| #168–244 | Temporalité et comportement CPU. La [#220](register-file-port-priority-pr220.md) rapporte 6 912 comparaisons et une preuve locale sur trois configurations. La [#236](lsu-overlapped-load-formal-pr236.md) qualifie un chevauchement précis de transactions LSU. |
| #245–304 | Exposition des preuves et observations, transfert à d'autres corpus et [mesure indépendante de complétude](https://github.com/Antoine310/scientist_parseur/pull/299). |
| #305–417 | [Anomalie de pointeurs #335–336](rq1-333-340.md), [inventaire natif #379](rq1-lot5-379.md), [livraison #401](rq1-lot6l-399.md). Recontrôler les anciennes preuves dépendantes de pointeurs avant réutilisation. |
| #418–484 | Consultation, contexte temporel, [amortissement des index](objectif-8-index-comparaisons.md) et [comparaisons externes](objectif-8-graphes.md). |
| #485–524 | Formats, limites de restitution, [transitions de relay](objectif-8-semantique.md) et préparation des évaluations avec oracles séparés. |
| #525–544 | Expériences appariées, comparaisons hors ligne et contre-exemples ci-dessous. |

## Ce qu'indiquent les expériences

- [H10](objectif-8-reserve.md) · Sur ce corpus monofichier, toutes les vues
  enrichies coûtent davantage au total. Les erreurs de format sont conservées.
- [H11](h11-cva6.md) · Sur les questions intermodules, D réussit 11 cas sur
  12 contre 9 pour B et réduit le total de tokens de 36,28 %. Le choix des
  extraits et leur présentation varient ensemble.
- [H12](h12-cva6.md) · Sur six paires de scénarios multicycles, B et D
  réussissent 12/12. D réduit les tokens de 28,73 % face à B.
- [H13](h13-cva6.md) · La vue hybride ciblée D économise 6,62 % de tokens
  face au RTL ciblé B et perd une réponse complète.
- [H14](h14-cva6.md) et [H15](h15-cva6.md) · La conservation réversible
  s'applique aux données du rapport sélectionné.
- [H16](h16-cva6.md) · La vue F consomme 24,77 % de tokens totaux en moins
  que le RTL brut, avec 2 réponses complètes et citées sur 12 contre 12/12.
- [H17](h17-cva6.md) · Avec les fichiers récepteurs, quatre cas CSR portent
  96,60 % de l'économie d'entrée locale. Hors CSR, le gain tombe à 1,61 %
  face au RTL numéroté. Sur les corps sans numéros, F est 10,21 % plus coûteux.

## Écart entre la #401 et H16

Configuration CVA6 RV64 `cv64a6_imafdc_sv39`, révision
`742dc82a0c706e0a3bfb98b709fd3ee06d50d12a`. La [vue de signal](../rtlprep/signal_context.py)
constitue ses faits à partir des lectures et écritures reliées aux ports.
[H14](../scripts/h14_unfiltered.py) conserve tous les faits de ce rapport
pour les trois instances retenues. Une affectation peut donc exister en
amont tout en manquant à F. La comparaison vérifie configuration, population,
fichiers et empreintes, puis l'identité par instance et ordinal ainsi que les
champs communs. Les lignes seules ne servent jamais de clé de jointure.

| Fichier | Occurrences #401 | Refus #401 | Physiquement localisées | Présentes dans F | Différence |
|---|---:|---:|---:|---:|---:|
| issue_stage.sv | 42 | 40 | 2 | 2 | 0 |
| scoreboard.sv | 108 | 11 | 97 | 39 | 58 |
| issue_read_operands.sv | 315 | 40 | 275 | 97 | 178 |
| **Total** | **465** | **91** | **374** | **138** | **236** |

Les 91 refus restent à examiner selon leur rôle, notamment les
[adaptateurs de sortie](rq1-lot6v-409.md). Les 236 affectations
supplémentaires couvrent 215 lignes distinctes. L'écriture du bit de validité
[O544](https://github.com/openhwgroup/cva6/blob/742dc82a0c706e0a3bfb98b709fd3ee06d50d12a/core/issue_read_operands.sv#L544)
est disponible dans la #401, à l'ordinal 834 de l'instance du lecteur.
F livre l'écriture de la donnée O543 et omet celle de la validité O544.
Dans le scoreboard, S207, S245, S257 et S313 offrent d'autres cas à vérifier.

## Estimation exploratoire à questions constantes

Entrées cumulées des douze messages H13 avec `cl100k_base`, légendes
comprises. La différence d'ensembles détermine les ajouts sans sélection
par sujet. Le barème intervient après construction.

| Variante | Tokens d'entrée | Écart face à A | Repères du barème |
|---|---:|---:|---:|
| RTL complet numéroté A | 289 440 | référence | 36/36 |
| Tables F de H15, livrées en H16 | 213 360 | −26,29 % | 26/36 |
| F avec les 236 enregistrements physiques supplémentaires | 313 224 | +8,22 % | 36/36 |
| F avec les 215 lignes RTL complémentaires | 252 756 | −12,67 % | 36/36 |

**Un repère est une intersection avec une plage de lignes admise.** Il ne
garantit ni une réponse correcte ni la présence de toutes ses prémisses.
Une condition englobante, la priorité ou la phase d'une écriture peuvent
encore manquer. Le coût des sorties et le score des deux variantes ajoutées
sont inconnus. H16 reste inchangé. Le lot 3 devra contrôler le transfert
sur d'autres sources avant de conclure à un avantage du complément RTL.

## Reproduire le calcul hors ligne

Depuis la racine de la #544, reprendre P, R et RANKS de [H14](h14-cva6.md).
DELIVERY désigne le fichier `cva6-rv64.json` de l'archive
`rtlprep-rq-native-delivery` de la #401. Enregistrer le bloc ci-dessous dans
un fichier de travail et exécuter sans optimisation Python afin de conserver
les assertions.

```sh
PYTHONPATH=. python controle.py "$P" "$R" "$RANKS" "$DELIVERY"
```

```python
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h11_search import numbered, snapshot
from scripts.h13_messages import BASE, INTRO
from scripts.h14_unfiltered import KEY, contexts, project
from scripts.h15_compare import GUIDE, render, restore
from scripts.h16_audit import anchors

reports, root, ranks, delivery = map(Path, sys.argv[1:])
files, data = snapshot(reports, root)
raw = delivery.read_bytes()
assert sha256(raw).hexdigest() == "7ddd209a8ba4ed6cbdbd1bef727757002f71b3a12966be49cd095f589ba76ce0"
source = json.loads(raw)
assert all(source[k] == data[k] for k in ("configuration_id", "population_sha256", "files", "checksums"))
base = project(data)
extra = deepcopy(base)
lines = defaultdict(set)
for owner, facts in base["facts"].items():
    rows = [r for r in source["items"] if r["instance"] == owner and r["family"] == "assignment"]
    physical = {str(r["slot"]): r for r in rows if r["status"] == "physical"}
    assert len({r["slot"] for r in rows}) == len(rows)
    assert len(rows) == len(physical) + sum(r["status"] == "refused" for r in rows)
    for k, fact in facts.items():
        assert encode({name: fact[name] for name in physical[k]}) == encode(physical[k])
    print(owner, len(rows), len(physical), len(facts), len(physical)-len(facts))
    for k in physical.keys() - facts.keys():
        r = physical[k]
        extra["facts"][owner][k] = r
        (i, start, _), (j, end, _) = r["span"]
        assert i == j and 1 <= start <= end <= len(files[data["files"][i]])
        lines[data["files"][i]].update(range(start, end+1))
assert encode(restore(render(extra))) == encode(extra)
print("lines", sum(map(len, lines.values())))
views = {"A": contexts(files, data)["A"], "F": "\n".join((KEY, GUIDE, render(base)))}
views["structures"] = "\n".join((KEY, GUIDE, "Pour les faits sans champ guards ou timing, ces informations sont inconnues.", render(extra)))
views["hybride"] = views["F"]+"\nExtraits RTL complémentaires discontinus, gardes et ordre potentiellement incomplets.\n"+numbered(files, lines, 0)
enc = tokenizer(ranks)
questions = json.loads((BASE/"questions.json").read_bytes())
plan = json.loads((BASE.parent/"h15/plan.json").read_bytes())
for label, text in views.items():
    prompts = [f"{INTRO}\n{q}\n{text}" for _, q in questions]
    if label in ("A", "F"):
        assert [sha256(t.encode()).hexdigest() for t in prompts] == [
            r["sha"] for r in plan["prompts"] if r["a"] == label]
    print(label, sum(len(enc.encode_ordinary(t)) for t in prompts))

# Barème lu après construction et comptage des quatre vues.
from scripts.h13_score import rubric
direct = anchors(base)
union = direct | {f"{base['files'][str(data['files'].index(f))]}:{n}" for f in lines for n in lines[f]}
for seen in (direct, union):
    print(sum(bool(seen & part) for row in rubric() for part in row), "/ 36")
```
