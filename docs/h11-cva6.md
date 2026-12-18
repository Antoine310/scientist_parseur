# H11 · Recherche par signal sur CVA6 RV64

## Préenregistrement du 18 décembre 2026

Extension exploratoire de 7T et H10. Entrée utilisateur structurée, nom exact
de net du sommet et scénario binaire local, sans fichier, ligne, port réponse
ni correction manuelle. Rendre les ports émetteur et récepteur, la valeur
au récepteur et les trois citations (liaisons et dernière écriture décisive).
La question peut distinguer un consommateur par instance. Configuration
cv64a6_imafdc_sv39 et rapports natifs épinglés de #500. Douze cas publics
dans des sous-systèmes différents, de la projection de champ à la priorité
et aux mises à jour successives. Les niveaux 1 à 10 proposés restent des
pistes, aucun diagnostic de blocage global sans oracle. Les cas inspirés de
7T sont du développement, pas une réserve confirmatoire. Même opérateur
pour le protocole et les transcriptions RTL.

- A et B. Recherche lexicale du net dans les sources, puis recherche des
  écritures des sorties nommées trouvées. A livre les fichiers correspondants
  entiers numérotés et B un voisinage de deux lignes de chaque côté.
- C. Liaisons et écritures directes du moteur, extraits physiques exacts.
- D. C plus relations, gardes disponibles et temporalité locale disponible.
  Aucune complétion par oracle. Refus et manques comptés. Comparaison des
  systèmes de consultation, sans isoler causalement le seul encodage.

Geler questions et corrigés avant les extracteurs. Vérifier les ancres avant
appel, conserver les lacunes. Une réponse JSON stricte avec les ports,
les valeurs décimales en liste et les références fichier:ligne. Distinguer
valeur, mécanisme (deux noms), fonctionnel (les deux), citations requises
et score conjoint. Format incorrect, refus, erreur ou troncature sans
crédit. Comptage sur 12 et comparaison sur paires réellement exécutées.
Ne pas assimiler un gain de coût sur réponse fausse à un succès. Rapporter
les tokens, raisonnement inclus, latence, tarifs et coût de préparation
en temps local hors production initiale des rapports, non chronométrée.

Terra standard medium uniquement, 1024 tokens de sortie, 110000 en entrée,
une session sans outils par requête. Ordre ABCD tournant par question.
Saut explicite si plafond dépassé. Pilote sur la première question inclus,
puis solde sans adaptation aux scores. Arrêt si transport incertain,
comptages incohérents ou dérive. Aucune répétition payante prévue.
Budget pilote 0,50 EUR, suite 3,50 EUR, réserve 0,50 EUR inutilisée.
À 1,0704 USD/EUR avec provision 20 %, limiter à 0,44 et 3,10 USD.
Réserver le comptage avant appel plus la sortie maximale, conserver les
reçus hors Git. Aucun transfert des réserves privées 7E et H.

## Corrigés de développement

Transcription directe depuis openhwgroup/cva6 à
742dc82a0c706e0a3bfb98b709fd3ee06d50d12a, sans prendre les réponses du
graphe. Contrôler les 36 positions par scripts.h11_score.keys. Les trois
citations exactes sont demandées sans doublon, ordre libre. FLU exige
les deux disponibilités. Le commit prend le slot zéro. Les champs CSR
sont projetés sous les options de la configuration. L'arrêt lit le registre
courant et les deux options de vidage sont nulles. SFENCE active le TLB
non virtuel. Une mauvaise prédiction seule ne vide pas EX. Le retour
écrase la redirection de commit. La sortie D-cache échantillonne la valeur
interne à chaque front. Ce dernier stimulus de frontière est volontairement
local et ne suppose pas que cette suite soit atteignable dans le cœur.
Cas publics de lecture et calcul, sans preuve CPU ni simulation globale.

## Recherche classique

Le manifeste sert à charger les mêmes 232 sources vérifiées pour toutes
les vues. A et B ignorent les relations. Deux recherches sur ces fichiers,
liaisons explicites .port(net) puis affectations simples aux noms suffixés
_o. Conserver les homonymes, branches inactives et fichiers supplémentaires
trouvés. Ce concurrent adapté aux conventions CVA6 peut manquer les
connexions implicites, écritures multiligne, indices et gardes éloignées.
A mesure la lecture de fichiers découverts, jamais celle du cœur entier.

## Extraction C et D

rtlprep.net_context croise les symboles élaborés d'une sortie et d'une
entrée de deux enfants directs. Rejeter ambiguïté, symboles incompatibles
et écriture non qualifiée. C présente le RTL numéroté des deux liaisons
sélectionnées et des écritures physiques. D ajoute les relations orientées,
les branches if avec polarité et les débuts de processus disponibles.
La numérotation des écritures indique leur position physique et ne prouve
aucune priorité en général. Pas d'affirmation d'exhaustivité des gardes
ou d'absence de pilotes hors du sous-graphe.

## Contrôle hors ligne

Appeler scripts.h11_search.snapshot(reports, root) avec les rapports
rq-native-ports et rq-nba-decisions de CVA6 et le checkout épinglé, puis
scripts.h11_messages.messages(files, data). Comparer chaque SHA-256 UTF-8
à benchmarks/h11/plan.json. Indices à partir de zéro. Durées ns de sélection
et rendu attribuées à chaque bras comme s'il était seul, hors chargement
commun (302 ms), production des rapports et réseau. Un passage indicatif.

Les 48 messages distincts conservent leurs trois ancres physiques sur 3.
Le contrôle compare chaque ligne livrée aux octets décodés de la source.
C ne conserve pas nécessairement les gardes. Les chiffres cl100k_base
(A 556825, B 7786, C 3887, D 5526) sont des estimations. Plus grand message
73739. À 1 et 5 USD par million de tokens courts d'entrée et de sortie
[tarifs standard](https://developers.openai.com/api/docs/pricing/), 0,820
USD environ si toutes les sorties consomment 1024 tokens. Vérifier chaque
comptage fournisseur et les réservations séparées avant génération.

## Pilote réel sur flu_ready_ex_id

Terra gpt-6.1-terra, API Responses standard sans outils, store=false,
effort medium. Quatre requêtes distinctes sans reprise, quatre scores
conjoints corrects. A 35583+51 tokens, B 371+133, C 265+193, D 351+76.
Total 0,038835 USD selon usage. C demande moins d'entrée mais plus de
sortie que B. Un cas ne suffit pas pour conclure. Les quatre reçus sont
inclus une seule fois dans le bilan. Contrôle hors ligne sans transport
avec python -m scripts.h11_audit RAPPORTS CVA6 REGISTRES pilot.
Un registre SQLite par position et comptage Responses préalable, même
profil que H10 adapté aux plafonds H11. Verrou local, aucun renvoi sur
doute. L'évaluateur relit les reçus privés et reproduit les agrégats.

## Contre-vérification locale du contrôleur

Après gel et lancement, simulation Verilator 5.040 du module officiel
controller avec les vrais packages. Le banc reproduit le type de résolution
de branche. Dans un shell Bash depuis le dépôt, R pointe sur le checkout
et D sur un répertoire temporaire.

```bash
verilator --binary --timing -j 4 -Wno-PINMISSING -Wno-fatal \
  --top-module controller_check --Mdir "$D/obj" \
  "$R"/core/include/{config_pkg,cv64a6_imafdc_sv39_config_pkg,build_config_pkg,riscv_pkg,ariane_pkg}.sv \
  "$R/core/controller.sv" benchmarks/h11/controller_check.sv
"$D/obj/Vcontroller_check"
```

Résultats conformes aux cinq derniers scénarios pour les sorties du
contrôleur. Le témoin sans retour redirige et la mauvaise prédiction
vide IF sans vider EX. Les tests d'arrêt et d'échantillonnage emploient
force sur fence_active_q et flush_dcache. Aucun constat d'atteignabilité
ou de propagation dynamique à l'autre instance. Trois WIDTHTRUNC dans
les packages officiels et un MULTIDRIVEN sur la frontière forcée.
Les sorties non interrogées restent déconnectées. Aucune modification RTL.

## Mesure Terra, pilote compris

Un passage par message. Mécanisme = identification des ports, fonctionnel =
mécanisme et valeurs. Conjoint exige en plus les trois citations. Les
tokens de raisonnement sont inclus dans la sortie. Médiane de génération
en secondes avec réseau, hors comptage préalable et temporisation.

| Vue | Entrée | Sortie | Dont raisonnement | Total | USD | s | Valeurs | Ports | Fonctionnel | Citations | Conjoint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 552887 | 756 | 114 | 553643 | 0.556667 | 2.712 | 12 | 12 | 12 | 12 | 12 |
| B | 7543 | 1998 | 1482 | 9541 | 0.017533 | 3.453 | 9 | 9 | 9 | 9 | 9 |
| C | 3642 | 2559 | 1987 | 6201 | 0.016437 | 4.495 | 10 | 10 | 10 | 10 | 10 |
| D | 5187 | 893 | 237 | 6080 | 0.009652 | 2.453 | 11 | 12 | 11 | 12 | 11 |

Tokens totaux par scénario. Astérisque si échec du critère conjoint.

| Net | A | B | C | D |
|---|---:|---:|---:|---:|
| flu_ready_ex_id | 35634 | 504 | 458 | 427 |
| pc_commit | 47372 | 654 | 378 | 396 |
| lsu_commit_trans_id | 32530 | 518 | 403 | 439 |
| frm_csr_id_issue_ex | 72811 | 629 | 380 | 423 |
| mxr_csr_ex | 72810 | 542 | 399 | 448 |
| debug_mode | 72801 | 961 | 355 | 406 |
| halt_csr_ctrl | 72924 | 645 | 491 | 420∗ |
| halt_ctrl | 29348 | 593 | 391 | 474 |
| flush_tlb_ctrl_ex | 29354 | 819∗ | 569 | 556 |
| flush_ctrl_ex | 29348 | 1778∗ | 1125∗ | 776 |
| set_pc_ctrl_pcgen | 29346 | 1107∗ | 605∗ | 786 |
| dcache_flush_ctrl_cache | 29365 | 791 | 647 | 529 |

### Comparaison et limites

D face à B économise 36,28 % du total des tokens (12/12 paires moins
volumineuses) et 44,95 % du coût d'inférence agrégé (11/12 paires moins
chères). Trois gains sur TLB, mauvaise prédiction et priorité du retour.
B répond {} dans les trois cas. C gagne le TLB et s'abstient sur les deux
autres. Ces cinq abstentions explicites ne satisfont pas le format de
réponse complète. Aucun refus fournisseur ni troncature. D perd sur
halt_csr_ctrl, fournissant deux valeurs [0,1] au lieu de [0] avant le
front malgré les ports et citations conformes. La mention du front peut
induire une autre interprétation. Conserver le score fixé avant émission.
Les huit réussites communes B et D totalisent 5192 contre 3542 tokens,
0,008084 contre 0,005738 USD. Sous-ensemble descriptif choisi après mesure.

C face à B économise 35,01 % de tokens mais seulement 6,25 % de coût.
D livre plus d'entrée que C et observe moins de sortie. On ne peut
attribuer l'effet aux seules gardes ou à une diminution du raisonnement
interne. Face à A, D économise 98,90 % des tokens et 98,27 % du coût
avec une perte de score. A répète des fichiers volumineux sans cache.
Aucun cas ne départage en faveur de RTLPrep face aux fichiers entiers
sur la qualité. Les 12 problèmes ne constituent pas 12 familles
indépendantes. Le concurrent B n'optimise ni la recherche des gardes
lointaines ni la résolution des homonymes. La recherche par nom exact,
la sélection du récepteur et les stimuli fournis facilitent la tâche.
Ce protocole n'est pas une reproduction à l'identique de 7T.

Coût API total estimé 0,600289 USD dont 0,038835 de pilote et 0,561454
pour le solde. Environ 0,68 EUR arrondi par excès à 1,0704 USD/EUR avec
provision de 20 %. Aucun nouvel essai. Facture et solde non consultés.
Les sorties ont été contrôlées par relecture du registre et par second
calcul des usages, des scores et des identités sur les reçus bruts,
avec les mêmes corrigés. Un seul opérateur. Les rapports publics ne
remplacent pas les registres privés et la CI ne rejoue pas l'API.
Pour reproduire la notation, reprendre la commande pilote avec all.
