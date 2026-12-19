# Lot 3 après H17 · Complément RTL à périmètre fixe

## Contrat préalable

Le [lot 2](lot2-trace-h16.md) localise la première perte dans la sélection
des faits par ports directs. G doit conserver les tables F et ajouter du
RTL écrit pour les affectations physiques absentes de ces tables et les
refus du corps disposant d'un reçu lexical exact. La sélection dépend
des rapports et du périmètre, sans question, sortie de modèle ni corrigé.
Elle ne cherche pas encore à compléter le temps ou les gardes (lot 4).

Témoins de contrôle avant construction de G.

- Sur les trois fichiers H16, conserver 138 FACT, compléter 236 sites
  physiques et isoler cinq refus du corps sans promotion. Retrouver O544
  sans réémettre O543 et conserver += en S174. En S118, une ligne doit
  desservir huit ordinaux (86 à 156 par pas de dix).
- Distinguer les 46 adaptateurs dont la connexion reste visible et les
  40 hors du parent retenu. Ne pas importer les définitions des 39 faits
  externes. Garder les références et avertir explicitement de ces limites.
- Transfert sur le cœur CV32E40P. Le sondage des archives #547 a révélé
  des écritures déjà présentes dans DECISION hors FACT, dont le reset de
  regfile_we_lsu. Les garder séparées après vérification de la cible entière,
  de l'opérateur non bloquant, du membre droit et des bornes. Exiger une
  clé par occurrence malgré les boucles et les affectations multilignes.
- Contre-épreuves sur les collisions, changements de provenance, omissions,
  mauvais refus, texte altéré et mauvaises références. Un cas ambigu doit
  interrompre la construction. Comparer les coûts locaux avec et sans
  numéros de ligne, légende et identifiants inclus. Aucun modèle sollicité.

## Résultat et décision

**La sélection par ports peut être complétée sans réémettre les écritures
déjà représentées. L'économie d'entrée dépend du témoin.** Conserver G
comme variante de développement pour le lot 4. Aucune raison à ce stade
de l'imposer par défaut ou de relancer les modèles. Les deux configurations
sont connues du développement, hors corpus réservé.

### Réconciliation des sites

| Porteur principal, dans l'ordre de priorité | CVA6 RV64, H16 | CV32E40P, cœur |
|---|---:|---:|
| FACT conservé | 138 | 2 310 |
| Écriture NBA déjà dans DECISION hors FACT | 0 | 15 |
| Complément RTL physique | 236 | 1 475 |
| **Sous-total physique** | **374** | **3 800** |
| Refus du corps, texte lexical seul | 5 | 11 |
| Adaptateur refusé, connexion visible | 46 | 358 |
| Adaptateur refusé, parent externe | 40 | 0 |
| **Nœuds assignment** | **465** | **4 169** |
| Lignes ajoutées, refus du corps compris | 220 | 1 158 |
| Références externes distinctes, hors dénominateur | 39 | 0 |

Les 79 cibles simples manquantes du lot 2 sont incluses dans les 236.
En CV32E40P, prendre uniquement la différence avec FACT aurait répété
15 sites. L'identité de la cible, de l'opérateur, des tokens droits et de
la plage est requise pour accepter le porteur DECISION. Les références
déjà présentes entre tables sont conservées. Chaque clé (instance, slot)
reçoit exactement une catégorie. Aucune nouvelle admission dans #401.

Le [module](../rtlprep/hybrid_source.py) consomme des instantanés de confiance.
Le [constructeur](../scripts/lot3_hybrid.py) vérifie les empreintes des
rapports, la population du recensement et les fichiers dans le périmètre.
La provenance complète inclut la configuration, l'empreinte de population,
les bornes et les ordinaux. Les colonnes de début et de dernier token
restent disponibles dans le complément Python. Le message utilise les
identifiants d'instance et de site ainsi que les numéros de ligne.
Les lignes identiques à deux adresses différentes restent distinctes.
Pour une même plage, le texte est partagé par les occurrences d'un même
propriétaire. Les plages concurrentes sur une ligne, expansions et reçus
lexicaux incomplets provoquent un arrêt explicite.

Exemple de lecture dans le bloc SOURCE du scoreboard. Le préfixe
`118 86,96,106,116,126,136,146,156` précède une unique copie de la ligne.
`174 358!compound` signale un refus maintenu malgré la présence de +=.
Le préfixe `544 834` rétablit l'écriture de validité dans le lecteur.
O543 reste dans FACT. Les connexions hors du parent retenu sont signalées
par un tiret, sans importer leur RTL. Les 39 définitions externes manquent
toujours. Les ajouts sont des extraits discontinus et une instruction
isolée peut rester ambiguë sans contexte procédural.

### Coût local en tokens d'entrée

Même encodeur cl100k_base, mêmes fichiers par colonne. Les corps A et
plain contiennent les chemins et toutes les lignes lues comme dans H15.
Les numéros de ligne sont omis dans plain. Les vues F et G comprennent
leurs légendes. G ajoute identifiants, avertissements et texte à F.

| Vue | Corps CVA6 | 12 messages CVA6 | Corps CV32E40P |
|---|---:|---:|---:|
| A · RTL numéroté | 23 828 | 289 440 | 197 206 |
| plain · RTL sans numéros | 21 788 | 264 960 | 174 408 |
| F · tables des ports | 17 488 | 213 360 | 207 179 |
| G · hybride sourcé | 22 018 | 267 720 | 231 828 |

- CVA6, mêmes questions et consigne H13. G coûte 7,50 % de moins que A,
  1,04 % de plus que plain et 25,48 % de plus que F. Sans numéros, la
  tâche de citation change. Le [complément exploratoire #545](apres-h17-affectations.md)
  coûtait 252 756 tokens. G ajoute 14 964 tokens à cette estimation, avec
  traçabilité, refus et légendes supplémentaires. Les douze empreintes
  de chaque contrôle A et F sont reproduites. Les intersections avec le
  barème passent de 26 à 36 sur 36. Les réponses et citations restent
  à mesurer. Le résultat négatif [H16](h16-cva6.md) reste acquis.
- CV32E40P, 24 instances et 28 fichiers du recensement. G coûte 17,56 %
  de plus que A et 32,92 % de plus que plain. F dépasse déjà le RTL
  numéroté. Mesure des corps uniquement, sans test de fenêtre de contexte.
  Les tailles et tâches ne sont pas appariées entre processeurs.

Construction seule à partir des rapports locaux, démarrage Python, lectures
et écriture compris, trois exécutions par vue G. CVA6 1,728 / 1,579 / 1,117 s,
CV32E40P 0,368 / 0,365 / 0,416 s. Cache non contrôlé. Ces observations
excluent construction des index, élaboration, audit et inférence. Aucun
token de sortie mesuré, aucune estimation de facture ou de gain global.

### Contre-audit et rejeu

Le [lecteur indépendant du complément](../scripts/lot3_audit.py) repart
du texte émis. Il confronte les identités au recensement, relit les tokens
dans les sources épinglées et vérifie les marqueurs de refus et les
connexions. Il réutilise le décodeur H15, Slang et les rapports natifs.
Les deux recensements ont aussi été reproduits localement par réélaboration.
Le barème est lu après la construction et le comptage. Le contrôle
n'établit aucune fidélité fonctionnelle générale.

Reprendre les [entrées du lot 2](lot2-trace-h16.md#reproduction) issues de
la [CI #547](https://github.com/Antoine310/scientist_parseur/actions/runs/50417279153).
Seuls les répertoires rq-native-census, rq-native-delivery, rq-native-adapters,
rq-native-written et rq-nba-decisions sont requis dans P, chacun contenant
les deux configurations. R désigne CVA6 742dc82a0c706e0a3bfb98b709fd3ee06d50d12a,
C le [CV32E40P épinglé](https://github.com/openhwfoundation/cv32e40p/tree/b353438ff469c030c89f6804f3b24a2852880e8b).
K désigne js-tiktoken-1.0.21.tgz de H14, avec tiktoken 0.12.0 et
pyslang 12.1.0. Les sorties sont locales et créées exclusivement.

```bash
OUT=$(mktemp -d)
python -m scripts.lot3_hybrid "$P" "$R" cva6-rv64 "$OUT/cva"
python -m scripts.lot3_hybrid "$P" "$C" cv32e40p "$OUT/cv32"
python -m scripts.lot3_audit "$P" "$R" cva6-rv64 "$OUT/cva" "$K" > "$OUT/cva.json"
python -m scripts.lot3_audit "$P" "$C" cv32e40p "$OUT/cv32" "$K" > "$OUT/cv32.json"
sha256sum "$OUT"/*
python -m pytest -q tests/test_lot3_hybrid.py tests/test_lot2_trace.py tests/test_h{14,15,16}.py
```

| Fichier | SHA-256 |
|---|---|
| cva | `4b1834f9c4a6336ccaa58bc17cd28307ac40d5aa87c261d6f506a92e74d3a1cf` |
| cva.json | `7afd9b9a2ab912627e91f999c95114f318a12a238de26ba253e0b9725ce50032` |
| cv32 | `204d1e9338205c20206482c70bf86791f53d3cacf461abc3641241434d147f2d` |
| cv32.json | `087676d12bbdf23e64c231c9034866e8584dd229f0b350fb8c0190e2025077dc` |

Écarts de développement résolus. Une empreinte CVA6 recopiée dans la
nouvelle liste CV32E40P a bloqué le chargement du reçu lexical. Correction
après contrôle du ZIP #547. L'audit initial oubliait le groupe vide
DECISIONS de issue_stage ajouté par H14. Le contrôle exige désormais la
forme exacte de chaque projection. L'ordre des clés du bilan variait,
sans différence de compte. Après tri, sorties et bilans identiques pour
PYTHONHASHSEED 12 et 34. Cinq mutations locales du texte réel ont été
refusées (statut O544, ordinal S118, parent externe, décompte externe,
motif S174). Aucun oracle historique modifié.

**Suite au lot 4.** Qualifier les gardes et l'ordre des écritures avant
de conclure sur leur utilisation. Suivre d'abord la paire donnée/validité
O543–544, puis les 15 sites de décision CV32E40P. Mesurer séparément le
coût des prémisses temporelles. Garder la variante coûteuse comme témoin.
