# Lot 6 après H17 · Isoler l'apport de chaque étape

## Préenregistrement avant les mesures

Le [plan versionné](../benchmarks/lot6/protocol.json) part de la
[#550](https://github.com/Antoine310/scientist_parseur/pull/550#issuecomment-7859051265).
Le développement reste sur les 64 ports CVA6 et les 44 ports CV32E40P du
[lot 5](lot5-recherche.md). Les huit instances et les sept fichiers
parents et enfants sont sélectionnés avant toute requête. Chaque configuration
utilise tous ses fichiers à chaque question. Conserver les broches ouvertes,
les exclusions, les cas vides, les sites répétés et les refus. Le point
de départ fourni est le port de l'instance enfant. Les 108 cas, tous hors
CSR, sont connus et impropres à une conclusion sur des données réservées.

### Expériences distinctes

1. **Contenu.** A livre les fichiers entiers numérotés et leurs identités.
   I conserve A et ajoute un index global des symboles et sites actifs.
   G conserve I et ajoute les liaisons et lectures/écritures structurelles
   pour toutes les instances du plan. Aucune sélection de chemin par question.
   Mesurer I contre A puis G contre I. Les ajouts ont un coût de lecture.
2. **Encodage.** À faits G identiques, comparer les relations JSON R2 aux
   colonnes R3 et au tableau R4, légendes comprises. Le lecteur indépendant
   doit restituer exactement les mêmes faits. Le RTL et l'index sont communs.
3. **Propriété et preuve.** Ajouter à G une proposition locale par profil.
   Comparer ensuite la même proposition avec ou sans certificat. La table
   CVXIF est celle du lot 5. Pour OBI, contrôler seulement le cas stable.
   Exiger une preuve SAT binaire locale et la réfutation d'un mutant par
   profil. Ne jamais présenter la proposition seule comme prouvée.
4. **Recherche.** À requête fixe, demander les candidats puis leurs lignes
   RTL, sans voisinage choisi par le corrigé. Comparer les quatre méthodes
   du lot 5 avec le même lecteur. Une liste vide conserve son statut.
   Vérifier les listes exactes et les excédents par rapport aux oracles
   manuels. Les positions actives constituent un témoin à part entière.
5. **Interface.** Rejouer chaque échange Python via le SDK MCP en stdio.
   Isoler le coût du transport du contenu logique livré une seule fois.
   Contrôler la parité, les erreurs, les références étrangères et les
   plafonds. Le scénario de consultation est imposé. L'autonomie d'un agent
   dans le choix des outils reste à mesurer.

### Comptage et arrêt

Compter avec cl100k_base les entrées complètes, question comprise. Conserver
les messages identiques. Mesurer les plafonds statiques de 8 192, 32 768
et 65 536 tokens, et ceux de recherche de 512, 2 048 et 8 192. Une unité
hors budget est refusée entière et reste au dénominateur. Interdire coupe,
changement de méthode et reprise discrète. Compter une requête et ses
résultats une seule fois dans la transcription logique hors ligne.
Le budget de sortie futur est distinct. Aucune sortie de modèle, aucun
appel fournisseur et aucune dépense autorisés ici. Une grandeur non
observée reste inconnue.

Publier les coûts de préparation, de rendu et de lecture séparément.
Pour N questions, imputer à chacune construction/N plus son coût propre.
Conserver les frais de cache, mises à jour et reprises si présents.
Le temps local dépend de la machine. Ne pas assimiler temps de transport,
tokens livrés et latence d'inférence. Arrêt obligatoire si dérive d'empreinte,
doublon de clé, fuite du corrigé, changement de portée, perte au décodage,
divergence des interfaces, oracle incohérent, preuve ou contrôle négatif
manquant. Garder la première erreur. Aucun résultat de performance ne
justifie de modifier les seuils sur ce jeu.

### Réserve future du lot 7

Prévoir deux familles distinctes dans chacune des six cellules formées par
les tâches documentation, diagnostic et modification et les strates CSR et
hors CSR. Une famille regroupe toutes les variantes d'une même lignée RTL.
Deux configurations par famille. Trois questions par configuration, dont
un contrôle ambigu ou insoluble nécessitant une abstention motivée. Les
deux autres couvrent respectivement les niveaux 1 et 2 pour la documentation
(affectation locale, gardes/priorités), 3 et 4 pour le diagnostic (au-delà
du récepteur, plusieurs cycles), 5 et 6 pour la modification (interactions
pipeline/mémoire/registres, validation sur processeur). Prévoir traversées
multiples, renommages, homonymes et contrôle local monofichier. Seules
des copies autorisées pourront être modifiées. L'oracle de modification
exige les tests fonctionnels, de sécurité et de non-régression convenus.

Ces 12 familles et 72 questions sont un **plan**, aucune réserve nouvelle
n'est déclarée constituée. Exclure anciennes familles de développement,
pilotes, jeux publics, variantes, solutions et données du lot 6. Sceller
hors messages les lignées, sources, configurations, tâches, témoins
acceptables et barèmes avant adaptation. Contrôler les collisions exactes
et examiner la parenté des variantes. Si une cellule manque, suspendre
la comparaison confirmatoire. Aucune substitution selon les résultats.
Les seuls noms de modèles ou budgets passés ne valent pas autorisation.

Par modèle, garder les mêmes questions, consignes, sessions vierges,
budgets et oracles. Deux passages, ordre tournant puis inverse, sans
historique partagé. Même règle pour les trois classes de la
[directive #304](https://github.com/Antoine310/scientist_parseur/pull/304#issuecomment-7625632274).
Geler identités, prix, limites effectives et cumul autorisé avant tout
appel. Un seul essai par passage. Consigner tentatives et rejets, entrées,
sorties, total, cache, raisonnement observable inclus une seule fois,
outils, temps et coûts réels. Publier à la fois tous les essais et les
paires valides. Une absence de réponse ne vaut pas abstention justifiée.

Succès strict si réponse et justification exactes avec citations vérifiables,
sans omission requise, causalité injustifiée ni erreur d'intégration.
Sur les cas indéterminés, exiger la justification prévue par l'oracle.
Publier les quatre issues appariées, les types d'erreurs et les coûts
par famille. Pondérer également les familles, séparer CSR et hors CSR.
Pour signaler une piste d'économie, exiger un gain de coût complet d'au
moins 5 % à qualité non dégradée dans chaque strate et chaque passage,
sans régression de sécurité. Ce seuil est une décision exploratoire,
aucune garantie statistique. Rapporter les variations en retirant une
famille à la fois. Si les coûts sont inconnus ou les résultats fragiles,
ne pas décider. L'objectif 9 reste soumis à des inversions de classement
répliquées face à la meilleure stratégie fixe, frais inclus.

## Résultats de développement sur les deux profils

Le [préenregistrement](https://github.com/Antoine310/scientist_parseur/commit/af7551e3fd89159c8425aba713d7cd9caa99a718)
précède les mesures. SHA-256 du plan
`74b852b68ad076a062b67774a23ccc13616e146ba964c1afff8030351fb96daf`.
Aucune réponse de modèle. Les chiffres ci-dessous décrivent le coût
d'entrée local et la restitution des faits, sur ces deux périmètres.

### Fichiers entiers et contexte global

Sommes en tokens de toutes les entrées, y compris celles trop longues
pour certains plafonds. Une entrée par port et par condition. Les mêmes
fichiers sont relus à chaque fois. Aucun crédit de cache. Les profils
ont des poids différents, le total sert à la comptabilité du rejeu.

| Contenu | CVA6 × 64 | CV32E40P × 44 | Total | Admis à 32 768 |
|---|---:|---:|---:|---:|
| A · RTL numéroté | 1 146 154 | 521 982 | 1 668 136 | 108 |
| I · A avec index | 1 753 642 | 741 014 | 2 494 656 | 108 |
| G · I avec relations JSON | 3 139 562 | 1 000 482 | 4 140 044 | 44 |
| G en colonnes | 2 532 010 | 908 258 | 3 440 268 | 44 |
| G en tableau | 3 077 674 | 988 206 | 4 065 880 | 44 |
| G avec proposition | 3 146 346 | 1 004 662 | 4 151 008 | 44 |
| G avec proposition et certificat | 3 159 786 | 1 014 430 | 4 174 216 | 44 |

À 8 192, aucune des 756 entrées statiques ne tient. À 65 536 elles
tiennent toutes. À 32 768 les 44 entrées qui passent avec relations
proviennent exclusivement du CV32E40P. Comparer les moyennes des seuls
cas admis confondrait architecture et représentation.

À faits constants, les colonnes réduisent le coût de G face au JSON
de 19,35 % sur CVA6 et de 9,22 % sur CV32E40P. Elles restent respectivement
120,91 % et 74,00 % plus coûteuses que A. L'index et les relations
s'ajoutent aux sources complètes. Ce test n'évalue pas leur remplacement
par une représentation plus courte. Le code G désigne ici le bras avec
relations du plan local, distinct de la vue hybride du lot 3.

Le [constructeur](../scripts/lot6_build.py) reprend la collecte native
du lot 5 et contrôle les cinq entrées par profil. L'index donne noms,
broches, sens et sites actifs sans table de flux. Les relations ajoutent
les connexions, lecteurs et cibles par identité de symbole. Sur 108 ports
et 164 affectations du corps, les 31 exclusions et le refus OBI 201 sont
conservés. Ni expansion des champs en bits ni ajout de garde ou d'ordre
temporel. Les sites appartiennent aux huit enfants retenus. Les fichiers
parents sont entiers, leurs autres instances n'ont pas d'index dédié ici.
L'élaboration utilise les projets complets. Le [lecteur](../rtlprep/port_reader.py)
inverse R2, R3 et R4. Le [contre-calcul](../scripts/lot6_audit.py) reconstruit
l'index et les relations depuis les rapports gelés de la #550, vérifie les
sources, les échanges, les reçus de tokens et recalcule chaque contraste.

### Recherche imposée et accès aux lignes

| Méthode | Entrée CVA6 | Entrée CV32E40P | Total | Appels par interface | Ensembles exacts / 108 |
|---|---:|---:|---:|---:|---:|
| Lexicale | 24 585 | 18 662 | 43 247 | 204 | 68 |
| Syntaxe | 23 262 | 17 518 | 40 780 | 194 | 81 |
| Syntaxe active | 23 412 | 16 863 | 40 275 | 193 | 108 |
| Relations | 23 278 | 16 718 | 39 996 | 193 | 108 |

Seule la recherche lexicale de issue_req_o sur CVA6 dépasse 512 tokens
(521). Elle avait aussi des lignes en trop. À 2 048 et 8 192, les 432
transcriptions tiennent. Les ensembles exacts incluent 23 réponses
attendues vides. Les 27 requêtes gagnées en passant de la syntaxe à la
syntaxe active sont toutes sur CV32E40P. Aucune perte dans ce contraste.
Les 279 tokens de moins des relations face à la syntaxe active proviennent
des identifiants de méthode et des empreintes de continuation. Contrôle
complémentaire après observation, supprimer ces identifiants laisse
108 contenus identiques. Les relations coûtent moins dans 73 requêtes,
plus dans 24 et autant dans 11. Aucun avantage de contenu détecté ici.

Le [moteur de consultation](../rtlprep/ablation.py) rend les coordonnées
puis les lignes originales sur présentation de la référence liée à la
requête et à l'instantané. Le [rejeu](../scripts/lot6_replay.py) utilise
l'interface Python et un [outil MCP expérimental](../scripts/lot6_mcp.py)
en lecture seule. La première sonde de démarrage MCP ne trouvait pas
pyslang dans le sous-processus. Le constructeur sérialise maintenant
les mots et les positions syntaxiques. Le serveur lit l'instantané épinglé
sans exécuter d'outil EDA. L'import du corrigé manuel du lot 5 est limité
au calcul de la référence. Les tests vérifient son absence du chemin de
génération. Aucun changement de l'interface MCP de production.

784 appels appariés par interface, avec égalité des contenus Python,
structurés MCP et texte JSON décodé. Huit requêtes invalides supplémentaires
refusées par chaque interface (instance, port, méthode, référence sur deux
profils). 211 322 octets de réponses JSON utiles et 637 212 pour les
résultats du SDK resérialisés incluant les deux formes. Les tailles ne
mesurent pas les octets du tuyau stdio. Le modèle hypothétique ne reçoit
qu'une forme. La transcription logique compte la question puis les paires
d'arguments et réponses. Elle exclut découverte, schémas, encadrement du
fournisseur et renvois d'historique. Elle ne modélise pas les sorties d'un
agent, ses erreurs de localisation ou ses reprises. Les ratios avec le RTL
intégral ne sont donc pas des gains de consommation LLM.

### Preuves et limites

Le [banc Yosys SAT](../scripts/lot6_sat.py) prouve les deux propositions
binaires locales du plan. Sur CVA6 il extrait trois équations aux lignes
43, 48 et 61 du pilote. Le mutant substitue register_valid_o à commit_valid_o.
Le contre-exemple est valid_i=1, flush_i=0, issue_ready_i=0.
Avec l'adaptateur OBI officiel instancié en mode stable, les relations
de requête, adresse et disponibilité sont vérifiées sans contrainte de
protocole. La permutation des bits 0 et 1 de l'adresse observée est réfutée
pour addr=1. Les mutants touchent uniquement le banc. Les preuves ne
traitent ni X/Z, ni atteignabilité CPU, ni protocole mémoire complet.
Le certificat ajoute 210 tokens par question CVA6 et 222 par question
CV32E40P, proposition inchangée. Aucun jugement d'utilité LLM.

### Temps de préparation et de consultation

Premier rejeu complet local, en millisecondes arrondies. Une session
par profil. Les mesures de temps sont séparées des empreintes stables.

| Étape | CVA6 | CV32E40P |
|---|---:|---:|
| Lecture et contrôle des rapports | 1 251,00 | 67,45 |
| Lecture des sources du périmètre | 1,54 | 0,44 |
| Réélaboration et index commun | 2 786,50 | 217,36 |
| Projection | 6,97 | 1,28 |
| SAT avec contrôle négatif | 77,91 | 93,50 |
| Rendu des sept corps et décodage | 9,60 | 4,43 |
| Ouverture Python / MCP | 1,99 / 712,56 | 1,35 / 524,91 |
| Total des lectures Python / MCP | 16,88 / 748,76 | 12,91 / 598,54 |

Les 446 et 338 lectures par interface s'entendent toutes méthodes
confondues. Par exemple, la seule réélaboration avec index revient à
43,54 ms par requête CVA6 sur 64, et à 4,94 ms sur 44 pour CV32E40P.
Ce poste est mutualisé pour l'expérience. La recherche lexicale autonome
pourrait se passer de l'élaboration. Le coût initial de production des
archives, les caches système, les mises à jour et l'inférence restent
hors chronométrage. Aucun classement de latences de production.

### Reproduire sans modèle

Même environnement que le [lot 5](lot5-recherche.md) avec les dépendances
épinglées MCP 2.3.0, pyslang 12.1.0, tiktoken 0.12.0, Yosys 0.71+50.
P contient les cinq archives extraites, R et C les deux racines RTL,
K l'archive js-tiktoken 1.0.21 vérifiée par le chargeur hors ligne.
Utiliser un dossier temporaire vide. Le jeu de référence peut être repris
du lot 5 ou régénéré. Le rejeu écrit les dossiers une seule fois.
Les huit diagnostics MCP de refus sont attendus.

```bash
set -eu
OUT=$(mktemp -d)
for stem in cva6-rv64 cv32e40p; do
  root="$R"
  if [ "$stem" = cv32e40p ]; then root="$C"; fi
  timeout 75 python -m scripts.lot5_search "$P" "$root" "$stem" "$OUT/$stem.ref"
  timeout 140 python -m scripts.lot6_replay "$P" "$root" "$K" "$stem" "$OUT/$stem"
  timeout 110 python -m scripts.lot6_audit "$OUT/$stem" "$root" "$K" "$stem" "$OUT/$stem.ref" >"$OUT/$stem.json"
  sha256sum "$OUT/$stem/replay.json" "$OUT/$stem.json"
done
python -m pytest -q tests/test_lot6_protocol.py
```

| Profil | Sortie | SHA-256 |
|---|---|---|
| CVA6 | Rejeu | `5d7c7bb1fc86ae68fae32951bad615f0f3fba4d54592fa3cbb146e7021fcbb4b` |
| CVA6 | Audit | `5405c6532d7e4d3d6b366f8d15279542b677840b5b02fa279e2e767d692dd156` |
| CV32E40P | Rejeu | `df0d3978415f9852fdeabc37b9b90ead3416c18d75712bde2616e58173d52dbc` |
| CV32E40P | Audit | `a15228e9e0aee00a8334ec3c91f6dbea53127ddcf21f2526706377c92c5528b5` |

Deux exécutions locales ont donné les mêmes corps, instantanés, certificats,
transcriptions et bilans. Le [calcul apparié](../scripts/lot6_pairs.py)
produit également les 144 positions par contraste de deux conditions
(72 questions, deux passages, deux bras par position) pour vérifier
l'alternance. Aucune question réservée produite ou consommée.

**Suite au lot 7.** Constituer les familles indépendantes et les témoins
scellés, vérifier les droits et l'isolation, puis chiffrer avant toute
dépense. Garder la syntaxe active et les résultats défavorables aux gros
contextes. La décision sur l'aiguillage reste ouverte.
