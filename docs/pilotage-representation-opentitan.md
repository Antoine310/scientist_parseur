# Lot de représentation et de transfert après la #269

La [section 0.1 de la feuille de route v1.1](roadmap-pilotage-2026-12-08.md#01-finalité-scientifique--clarification-du-9-décembre-2026)
guide la comparaison des représentations destinées aux LLM.
Le lot part de la #269 certifiée à
`5e5e8306e710c099a95d18d1c503b5c89a73117a`. Les preuves historiques,
les reçus et les dettes des axes A–K restent au registre.

| Contrat envisagé | Axe et dette | Oracle et critère |
| --- | --- | --- |
| Corpus apparié | I1/C1, `PR16-BENCH-01`, `FUT-AGENT-01` | Geler huit questions et le corrigé évaluateur avant la préparation. Vérifier 24 paquets, mêmes instructions et mêmes faits pour chaque question. Aucun corrigé ni classe de notation dans les paquets. |
| Notation | I1/K1, `FUT-AGENT-01` | Vérifier types, citations, abstentions, identités des entrées, modèle et budget avant calcul des scores. Garder les sorties incomplètes. |
| Coût de contexte | I1, `PR16-BENCH-01` | Compter les tokens avec un tokenizer épinglé, sur le contexte et sur le paquet complet, avec dénominateurs et surcoûts. |
| Sélection documentée | C1/I1, `FUT-EVIDENCE-BRIDGE-01` | Comparer un sélecteur explicite à des identifiants attendus et à un budget, distinguer omission et inconnue. |
| Parité de consultation | H1/I1, `FUT-MCP-01` | Mêmes faits en accès direct et MCP stdio, avec ordre, pagination, identités et refus contrôlés. |
| Premier transfert OpenTitan | A1/G4, `FUT-OT-01`, `PR50-PIN-01` | Sources officielles, bloc autonome, paramètres et ancres de provenance. Contrôler les entrées réelles et les refus. |
| Priorité fixe | B1/G4, `FUT-OT-01` | Comparer validité, sélection, grant et payload à un oracle indépendant. |
| Priorité tournante | D1/G4, `FUT-OT-01` | Vérifier les transitions et la rétention sous contre-pression. |
| Propriété symbolique | F1/J1, `FUT-OT-01` | Preuve locale avec prémisses et contrôle négatif, aucun énoncé système. |
| Exploitation et clôture de lot | C1/H1/I1/K1 | Selon les artefacts et outils disponibles, exposer les acquis typés ou exécuter un pilote calibré. Consigner ce qui reste à mesurer. |

## Corpus d'entraînement du protocole I1

Les huit tâches sont publiques et proviennent des deux populations de
la #269. Deux portent sur des faits accessibles, trois sur une
composition et trois sur des affirmations insuffisamment étayées.
Le corrigé indépendant rapproche le contrat #204 et les certificats
des deux séries de reçus. Le différentiel 98 et la somme 2 sont des
compositions de l'évaluateur. Les questions de retrait, de délai
interne et de payload nul exigent une abstention. Le jeu sert au
développement. Il n'entre pas dans un corpus final tenu à l'écart.

## Mesure du coût tokenisé

Le Cloud a chargé les deux fichiers de vocabulaire par SHA-256
et utilisé `tokenizers 0.22.1`, sans ajout de tokens spéciaux.
Le rapport conserve les comptes du contexte et des contenus
système et utilisateur pour les 24 paquets. Le template de
conversation du modèle et son coût d'exécution restent à mesurer.

| Tokenizer | Cas | JSON plat | JSON factorisé | Texte factorisé |
| --- | --- | ---: | ---: | ---: |
| Qwen2.5 Coder | 10 reçus mémoire | 4 811 | 2 437 | 2 661 |
| Qwen2.5 Coder | 1 reçu IP | 394 | 419 | 458 |
| TinyLlama | 10 reçus mémoire | 5 539 | 2 959 | 3 223 |
| TinyLlama | 1 reçu IP | 443 | 469 | 513 |

Les deux tokenizers confirment l'ordre des tailles des trois
vues dans les cas étudiés. Le surcoût du reçu unique reste
visible. Les nombres mesurent les entrées de ce pilote.

## Provenance du transfert OpenTitan

Le premier périmètre autonome contient `prim_arbiter_fixed` et
`prim_arbiter_ppc` au commit OpenTitan
`fc1fb41c808f8d22a992c6e6240264126e4af788`. Les sources
sont reliées au CAPI officiel et la licence Apache-2.0 est
contrôlée avec les blobs Git. Les profils chargent uniquement
les unités déclarées pour les tops étudiés. Les deux autres
arbitres du CAPI restent en dehors de ce lot.

Sous Slang 12.1.0, les configurations par défaut donnent
une instance et neuf ports pour l'arbitre fixe, deux
instances et 14 ports pour le PPC. Les 19 ancres manuelles
portent sur les ports des tops. Les quatre headers ouverts
par profil sont rapportés avec leur site et leur blob. Le
retrait de `prim_leading_one_ppc` est refusé avec diagnostic
et sans projection. La portée est structurelle. Le protocole
de grant et les relations temporelles sont à confronter aux
oracles dynamiques et formels des prochains jalons.

## Relations temporelles de l'arbitre OpenTitan

Le modèle de référence conserve une position de recherche.
Un grant la fait avancer après le candidat, modulo N. Une
sélection bloquée conserve la position du candidat. Une
absence de requêtes conserve la position précédente.
L'expérimentation confronte ces règles à l'interface et
décrit leurs limites pour une future représentation temporelle.

La preuve de la #278 utilise SBY, Yosys/Slang et Bitwuzla.
Elle fixe N à 3, 5 ou 8 et DW à 8. La seule prémisse de
trajectoire est le reset au premier front échantillonné.
L'induction lie la position de recherche au masque interne.
Elle vérifie validité, grant, index et payload sur sélection,
ainsi que la rétention conditionnelle quand le candidat
précédemment bloqué maintient sa requête. Le témoin de chaque
profil fait apparaître une requête d'indice 0 pendant le
blocage et montre l'acceptation du candidat retenu. Un modèle
muté qui n'avance plus après le grant échoue en BMC. Les
entrées sont binaires. La preuve reste locale à l'arbitre.
L'équité du système, le traitement des X/Z et les autres
paramétrages restent ouverts.

## Pilote de consommation des vues par un modèle calibré

Le seuil et les huit contrôles reprennent la #250. Il faut
au moins 7/8 et aucune affirmation sur une information
indisponible. Qwen2.5 Coder 1,5B Q4_K_M obtient 6/8 avec
une affirmation insuffisamment étayée. Le modèle 3B Q4_K_M
obtient 8/8, avec les réponses des deux calibrations conservées.
Les deux exécutions utilisent llama.cpp b13072 sur CPU, trois
threads, un slot et un contexte de 8 192 tokens.

Le seul modèle qualifié prend les 24 paquets publics de la
#270. Le runner mélange l'ordre des couples format-question
avec la graine 279. Les paramètres sont fixes et la réutilisation
du cache de prompt est désactivée. Le plafond de score est
de 6 000 tokens d'entrée et 128 tokens de sortie par essai.
La notation de la #271 utilise les réponses et citations
structurées. Chaque requête porte un seul paquet et l'oracle
est réservé au score. La sortie brute, les tokens du serveur
et le temps écoulé sont conservés par essai.
