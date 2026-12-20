# RTLPrep — Objectifs 8 et 9

## H29 à H31 · Fichiers et recherche

**Comparaison principale · RTL-Fichiers contre RTLPrep-Fichiers.** Un ingénieur
fournit un ou plusieurs fichiers SystemVerilog et pose une question. Dans les
deux cas, le modèle doit localiser la logique utile et reconstruire ses liens.
Le choix initial des fichiers est donné. Trouver ces fichiers dans un dépôt
entier constitue une autre tâche.

### Deux questions à mesurer séparément

1. **Représentation** — À sources constantes, transformer le fichier entier
   améliore-t-il l’exactitude des réponses ou réduit-il le coût à qualité
   comparable ? Le générateur ignore la question et le corrigé.
   Sa sortie est identique pour toutes les questions portant sur
   le même ensemble de fichiers et la même configuration.
2. **Exploration** — Avec la question et le même corpus de départ, RTLPrep
   retrouve-t-il mieux les informations utiles qu’une recherche dans le RTL ?
   Inclure le coût de localisation des deux côtés. Mesurer séparément
   la découverte des bons sites et la réponse finale.

| Expérience | SystemVerilog original | Vue RTLPrep | Ce que reçoit le système |
|---|---|---|---|
| Fichiers, référence principale | RTL-Fichiers | RTLPrep-Fichiers | Mêmes fichiers entiers fournis par l’ingénieur, sans lignes présélectionnées |
| Blocs, diagnostic secondaire | RTL-Blocs | RTLPrep-Blocs | Mêmes extraits délimités à l’avance, aide à la localisation déclarée |
| Architecture, échelle distincte | RTL-Architecture | RTLPrep-Architecture | Même conception complète et configuration figée |
| Recherche automatique | RTL-Dynamique | RTLPrep-Dynamique | Même corpus déclaré, fichiers ou architecture, et même budget de recherche |

« Dynamique » précise le mode d’accès. Toujours indiquer aussi le corpus.
Une sélection automatique en fonction de la question relève de cette expérience,
même si elle commence par les fichiers entiers. Des extraits choisis à la
main peuvent omettre un pilote et ne garantissent pas un plafond de qualité.

Pour `core/multiplier.sv`, comparer le fichier entier à la transformation de
tout le fichier. Partir seulement des lignes 95 à 111 des deux côtés teste
les blocs. Si un outil choisit ce processus après avoir lu la question,
classer l’essai en recherche dynamique.

Préciser la variante après le périmètre, par exemple `RTLPrep-Fichiers-F`
si F est étendue au fichier entier. La vue F de H28a reste
`RTLPrep-Blocs-F`. Les lettres sont propres à chaque protocole.

### Ce que les mesures existantes permettent de conclure

| Travaux | Résultat conservé | Limite pour la thèse |
|---|---|---|
| [H11 à H17](h17-cva6.md) et [H18](h18-cva6.md) | Comparaisons de chaînes, effets du périmètre, coûts et erreurs sur CVA6. En [H16](h16-cva6.md), les tables donnent 2/12 succès complets contre 12/12 pour les fichiers de H13. | Les conditions varient selon le lot. Des fichiers communs ont déjà été étudiés. Ni le volume ni la réversibilité d’un rapport ne suffisent à établir le bénéfice. |
| [H20](h20-processus.md), [H23](h23-systemverilog.md) à [H27](h27-factorisation.md) | Vérifications locales, couverture, lecture et transmission. [H26](h26-regles.md) compile 130 des 428 occurrences de `always_comb` étudiées. | Les 298 refus restent visibles. Ces contrôles ne mesurent pas la résolution autonome d’une tâche par un agent. |
| [H28a · coûts et qualité](h28a-terra.md#comparaison-par-groupe) | 136 réponses réelles sur 17 questions publiques. A et B obtiennent chacun 34/34 pour valeurs et lignes. | A = RTL-Fichiers, B = RTL-Blocs, R/F et P/Q = RTLPrep-Blocs. A contre F ou Q mélange sélection et représentation. La localisation humaine manque au coût. |
| [H29 · index](h29-fichiers.md) | Sources entières sans présélection. A et N sont deux présentations de RTL-Fichiers. I conserve N et ajoute un index syntaxique. | I est un témoin hybride. Le plan A/I change aussi la numérotation. N/I isole l’ajout de l’index et de sa légende. Aucune réponse de modèle dans ce plan. |

### Prochaine vérification avant H30

La grille de 68 générations de H29 reste **en attente**. Conserver son
manifeste. Le prochain travail porte sur la représentation autonome du
fichier entier, hors ligne, avec les cas publics de développement.

1. Réutiliser les règles H20/H26 et la factorisation H27. Comparer à faits
   constants une vue par signal et un graphe avec opérations, conditions,
   priorités et transitions. Déclarer types, tranches, conversions, instances,
   provenance, hypothèses binaires ou à quatre états et limites temporelles.
2. Tester le **message effectivement livré** avec un [lecteur indépendant](h24-autonomie.md)
   privé du RTL et des données internes du générateur. L’oracle externe
   garde le RTL. Compter sites, instances, champs manquants, refus et erreurs.
   Une vue partielle reste partielle. Identifier séparément tout hybride et
   mesurer le RTL recopié ou consulté. Le fichier intégral suivi d’un index
   reste le témoin H29.
3. Vérifier les quatre paires publiques sur leurs 256 entrées binaires par
   circuit, valeur et dernière écriture. Pour `order0` et `order1`, à
   `0x0B`, la ligne 7 donne respectivement 0 et 1 malgré le même index.
   Vérifier ensuite sur le multiplicateur la provenance de `sign_b` (97 sur
   MULHSU, 109 hors MULH et MULHSU) et le passage au registre, puis la
   distinction requête/acceptation dans la chaîne LSU–OBI. Signaler toute
   règle indisponible. Publier les contre-exemples avant de choisir une vue.

Pour revendiquer une transformation intégrale sur un périmètre, vérifier
tous les faits attendus et leur provenance contre un inventaire indépendant,
sans lacune ni retour au RTL.
Si les deux vues échouent, corriger la première divergence reproductible
avant de multiplier les formats. Une validation binaire locale ne s’étend
ni aux états X/Z ni au processeur complet.

**H30** compare la sélection automatique en une étape à une recherche
lexicale et syntaxique solide sur le RTL. **H31** compare les consultations
itératives, notamment via MCP, avec les mêmes possibilités de recherche,
de lecture et d’arrêt côté RTL. Consigner les sites utiles manqués, le bruit,
les tours, les échecs et les reprises. Ces mesures alimentent [O9](objectif-9-aiguillage.md).
Le choix adaptatif entre méthodes reste conditionné aux résultats O8-J face
à la meilleure stratégie fixe.

### Fiche à remplir pour chaque futur benchmark

- **Départ et livraison** — Noms symétriques et variante, auteur de la sélection,
  fichiers et empreintes, configuration, paramètres, macros, inclusions et
  dépendances. Rendre les prémisses externes accessibles aux deux méthodes
  ou classer la comparaison à part. Conserver les messages exacts et les
  fragments bruts. Distinguer encodage, enrichissement et sélection.
- **Équité** — Même question naturelle sans indication des lignes utiles,
  modèle, réglages, barème, accès aux citations et budgets. Isoler les sessions,
  alterner l’ordre et figer les références avant envoi. Réserver les tâches
  inédites et discriminantes à une évaluation indépendante. Regrouper les
  variantes et répétitions par question et famille.
- **Décision** — Fixer la marge de qualité avant mesure. Comparer par paire
  exactitude, justification, citations, abstentions et échecs, dépassements
  compris. Rapporter séparément entrées, sorties, coût API, préparation,
  recherche, outils, temps humain, latence et amortissement. Ne conclure
  à une économie à qualité comparable que si la marge est tenue et le coût
  complet baisse. Publier les pertes et les résultats non concluants.

La [campagne comparative](#prochaine-campagne-de-comparaison) conserve ses
exigences de validation indépendante. H28a est close. La réserve reste
scellée et aucune dépense supplémentaire n’est autorisée par ce plan.

## H21 à H28 · Conservation avant enrichissement

**Objectif de recherche.** Conserver 100 % de l'information matérielle
pertinente d'une configuration élaborée. L'objectif reste à démontrer.
Une copie du dépôt, un lien, une empreinte et une réponse structurée
offrent quatre garanties différentes. Distinguer à chaque étape ce que
la représentation contient seule et ce que le système peut retrouver
avec le RTL épinglé. Pour une question temporelle, conserver au minimum
les prémisses nécessaires et leur provenance, même si aucune transition
n'est encore calculée.

Cette séquence reprend RQ1 avant O8-J et RQ4. Elle conserve les huit
lots après H17, les axes A–K, les contre-exemples et les contrats
historiques. Les intensités proposées concernent le travail Codex.

| Lot | Livrable et critère de passage | Départ |
|---|---|---|
| [H21](h21-conservation.md) | Auditer le RTL physique, l'élaboration et les vues existantes par famille. Réconcilier aussi les 428 occurrences always_comb en séparant texte, écritures et règles. | Élevé |
| [H22](h22-h23.md) | Localiser les pertes par identifiant et champ. Distinguer contenu direct, fragment partiel, retour au RTL nécessaire, absence dans une vue, refus, inconnue et exclusion motivée. Examiner aussi ce qui échappe à la taxonomie. | Élevé |
| [H23](h22-h23.md) | Récupérer les informations manquantes par famille sur les deux cœurs. Publier les différences d'ensembles et les refus restants avec oracles indépendants. | Élevé |
| [H24](h24-autonomie.md) | Reconstruire les informations revendiquées avec un lecteur indépendant. Interdire l'accès au RTL pour le test autonome, puis mesurer le retour au RTL séparément. Tester corruptions et ambiguïtés. | Maximum |
| [H25](h25-livraison.md) | Vérifier les informations effectivement remises à l'agent, y compris via MCP. Contrôler pagination, troncature, recherche, contexte requis et fidélité jusqu'au message. | Élevé |
| [H26](h26-regles.md) | Poursuivre les règles H, les priorités et les dépendances temporelles. Reprendre les 71 premiers refus de conditionnelle et les 66 de domaine d'indice de H20. Maintenir les preuves locales séparées. | Maximum |
| [H27](h27-factorisation.md) | Factoriser conditions et citations à contenu constant. Mesurer réversibilité, temps, construction, accès, tokens et contre-performances face au RTL ciblé. | Élevé |
| [H28](h28-preparation.md) | Reprendre les benchmarks LLM avec mêmes prémisses, contrôles brut et ciblé, réserve indépendante et budget autorisé. Conserver les gains nuls ou négatifs. Réexaminer O9 selon les résultats. | Élevé |

**[H28a · Résultats sur Terra](h28a-terra.md).** 136 réponses, 0,624015 USD. Sur ces questions connues, fichiers entiers et extraits ciblés donnent chacun 34/34 pour les valeurs et citations. Q économise des sorties sur le LSU et reste plus cher face au ciblage. Conserver les désaccords d’explication, les deux replis textuels et les cinq écarts aux valeurs attendues. Étudier la portée des fragments et des pilotes externes et des tâches intermodules discriminantes avant tout choix O9. Le coût d’accès et l’évaluation indépendante restent ouverts.

**Seuil de publication.** Déclarer avant mesure les configurations,
champs attendus, exclusions et modes d'accès. Exiger une vérification
par clé et champ dans les deux sens. Aucun inconnu, refus, champ
manquant ou retour implicite au RTL ne valide une conservation autonome
à 100 %. Conserver les dénominateurs et publier les limites lorsque
cette cible n'est pas atteinte. Aucun lancement payant par ce plan.

## Huit lots après H17

> Dans quelles conditions une représentation structurée, relationnelle et sémantique du RTL améliore-t-elle les capacités de compréhension, de raisonnement et d'exploration des architectures matérielles par les LLM ?

**[H20 · Processus, extension et comparaison indépendante](h20-processus.md).** O8-H avant O8-J. Aiguillage O9 différé.

**[H19 · Contexte de contrôle et généralisation de H](h19-controle.md).**
O8-H. Qualifier les chemins, récupérer les en-têtes puis vérifier les
priorités locales avant O8-J. Conserver B et la décision de report O9.

**[Pilote H18 sur CVA6](h18-cva6.md) · 16 générations sur données de développement.**
Le témoin ciblé conserve l'avantage dans ces cas. La réserve reste intacte.

**Lot 8 · [Marges mesurées, aiguillage reporté](lot8-aiguillage.md).**
[Guide des représentations](representations-rtlprep.md) · [Réserve du lot 7](lot7-reserve.md).

Avant d'ajouter un analyseur, vérifier ce que les rapports
existants savent déjà restituer. Sur les trois fichiers CVA6 de H16, la vue
compacte transmettait 138 des 374 affectations physiquement localisées dans
l'instantané de la #401. Le [bilan et son calcul reproductible](apres-h17-affectations.md)
distinguent extraction, livraison et lecture par le modèle.

Cette séquence de travail prolonge la [section 0.1 du pilotage A–K](roadmap-pilotage-2026-12-08.md).
Les numéros de lot ci-dessous sont propres à cette séquence. Les contrats
historiques, leurs dénominateurs, les refus et les dettes restent en vigueur.
Aucun lot n'est déclaré terminé par cette planification.

### Intensité de réflexion Codex par lot

La colonne « Départ » indique le réglage conseillé pour conduire le lot.
« Maximum » désigne le cran le plus haut disponible pour le modèle choisi.
Ces recommandations de travail reposent sur la difficulté des décisions.
Elles ne mesurent ni la consommation du forfait ni l'effort des modèles
évalués dans les benchmarks.

| Lot | Objectif et résultat vérifiable | Départ | Quand ajuster |
|---|---|---|---|
| 1 | **Inventorier les acquis depuis la #1.** Relier chaque famille de faits à son producteur, ses configurations, son oracle, ses limites et ses interfaces Python, CLI ou MCP. Repérer les doublons. | **Moyen** | Élevé si deux schémas attribuent des identités ou des portées différentes au même site. |
| 2 | **Localiser les pertes.** Suivre chaque occurrence du RTL élaboré au message livré. Réconcilier d'abord les 374, 138 et 236 sites, puis les 91 refus à part. Distinguer omission, refus, filtrage et fait partiel. | **Élevé** | Maximum pour arbitrer un conflit de provenance, de macro ou de hiérarchie. Moyen pour rejouer la comparaison figée. |
| 3 | **Construire une vue hybride.** Compléter automatiquement les faits insuffisants par du RTL sourcé. Garantir l'identité des sites, l'absence de doublons et la visibilité des lacunes. Comparer les coûts à fichiers constants. | **Élevé** | Maximum si le découpage risque de modifier le sens d'une garde ou d'une écriture. Moyen pour la sérialisation déjà spécifiée. |
| 4 | **Réintégrer la sémantique et le temps.** Relier types, bits, gardes, priorités, horloges, resets et écritures non bloquantes aux observations et preuves locales. Vérifier les hypothèses, les conflits et les contre-exemples. | **Maximum** | Réserver ce niveau à la composition entre processus et aux ordres de mise à jour. Revenir à Élevé pour les cas locaux établis. |
| 5 | **Rechercher à travers la hiérarchie.** Comparer recherche lexicale, arbre syntaxique et parcours des dépendances inspirés de HDLxGraph. Tester renommages, homonymes, branches actives et effets après le port récepteur. | **Élevé** | Moyen pour les parcours déjà définis. Maximum si plusieurs chemins ou cycles donnent des explications incompatibles. |
| 6 | **Isoler chaque contribution.** Geler les comparaisons, témoins, budgets, oracles et critères d'arrêt. Séparer contenu, encodage, sélection, preuves et interface MCP. | **Élevé** | Maximum pour le plan expérimental, les biais et les résultats contradictoires. Moyen pour les calculs et audits déterministes. |
| 7 | **Évaluer des tâches réalistes.** Comparer une tâche longue de documentation, un diagnostic et une modification sous contraintes. Vérifier fidélité, régressions et propriétés de sécurité pertinentes sur un corpus réservé. | **Élevé** | Moyen pour exécuter un protocole gelé. Maximum pour définir les oracles de sécurité ou analyser un échec intermodule. |
| 8 | **Décider de l'aiguillage, objectif 9 / RQ4.** Après O8-J, tester une sélection adaptative seulement si le meilleur choix change de façon reproductible selon la tâche. Comparer à la meilleure stratégie fixe, frais inclus. | **Élevé** | Maximum pour décider sur données indépendantes et exclure une fuite du corrigé. Si la marge est insuffisante, reporter ou abandonner. |

**Pour économiser le forfait**, automatiser inventaires, recomptages, contrôles
d'empreintes et suivi de CI. Le niveau faible suffit pour une mise en forme
ou une collecte mécanique sans interprétation. Garder les mêmes oracles,
tests et contrôles de provenance quel que soit le réglage. En cas d'écart,
conserver les résultats puis augmenter l'effort sur le point litigieux.

### Comparaisons et conditions de passage

- **Lots 1 à 4, moteur en priorité.** Réutiliser les acquis de RQ1 et RQ2.
  Établir la fidélité sur CVA6 et vérifier le transfert sur CV32E40P.
  Le complément RTL se décide sans lire les questions ni le corrigé.
  Un repère de ligne ne prouve ni le rôle fonctionnel ni une chronologie.
- **Lots 5 et 6, objectif 8.** À RTL identique, comparer le brut, le brut
  avec index de symboles et le brut avec relations explicites. À faits
  identiques, comparer les formats. Mesurer séparément la recherche
  interactive face à un témoin lexical et syntaxique performant.
  Conserver le retour aux sources. Distinguer les mécanismes étudiés dans
  [HDLxGraph et hdl-kgraph](objectif-8-graphes.md) de leur évaluation locale.
- **Lot 7, applications.** La documentation signal par signal d'un processeur
  illustre le coût des relectures et l'amortissement sur une longue tâche.
  C'est un exemple d'évaluation. Aucun chantier d'index dédié n'est prévu.
  [HWE-Bench](https://arxiv.org/abs/2604.14709) et
  [Phoenix-bench](https://arxiv.org/abs/2605.15226) motivent l'étude de la
  localisation, du retour des tests et des modifications coordonnées.
  Étudier jusqu'où les connaissances vérifiables aident un agent à intégrer
  un changement en préservant les propriétés fonctionnelles et de sécurité.
  Utiliser des copies expérimentales autorisées, préserver les RTL épinglés.
- **Lots 6 à 8, décisions.** Préenregistrer les familles indépendantes avant
  adaptation. Séparer les cas CSR des autres, publier les gains et pertes
  appariés, les abstentions, les citations et les erreurs causales. Rapporter
  tokens d'entrée et de sortie, coût, latence, construction, cache, appels
  d'outils et reprises. Conserver les priorités expérimentales de la #304
  et son absence de fournisseur favori. Respecter les budgets autorisés.
  Cette planification ne lance aucune campagne payante. Le [contrat RQ4](objectif-9-aiguillage.md)
  conserve la décision finale d'adopter ou non un sélecteur.

### Repères antérieurs

H17 · [H11 à fichiers identiques](h17-cva6.md). Fort effet CSR. Séparer coût du format, fidélité et utilité des liens. Témoin à RTL constant avec index global, puis tâches traversant le récepteur. O9 reste conditionnel.

H16 · [Terra sur les tables](h16-cva6.md). 2/12 succès complets malgré 24,77 % de tokens économisés. Rapprocher les écritures manquantes du RTL avant toute conclusion sur le format.

H15 · [Tables réversibles](h15-cva6.md). 26,29 % de tokens d’entrée en moins face à A sur les trois fichiers. Mesurer les erreurs de lecture des tables et le coût complet avant routage.

H14 · [Contrôle sans filtre](h14-cva6.md). Surcoût JSON de 81,50 %. Isoler la sérialisation à faits constants avant toute décision de routage. Qualité LLM ouverte.

**O8-H9** · [Vérification du journal et des limites](objectif-8-reserve.md).

**O8-H6–H8** · [Représentations, coûts et répétition hors ligne](objectif-8-reserve.md).

**O8-H1–H5** · [Réserve expérimentale et barème](objectif-8-reserve.md).

**O8-G22–G31** · [Hiérarchie active et sémantique locale](objectif-8-semantique.md).

**O8-G16–G21** · [Granularité et parcours entre fichiers](objectif-8-parcours.md).

**O8-G13–G15** · [Témoin RTL par blocs](objectif-8-blocs.md).

**O8-G10–G12** · [Protocole des cinq conditions](objectif-8-contrastes.md).

**O8-G · bilan hors ligne** · [Protocole comparatif et journal](objectif-8-representations.md).
Tester les différences avant de sélectionner les formats utiles. Maintenir les
dettes D, E, F et I, la réserve H et la décision différée RQ4.

La [finalité doctorale §0.1](roadmap-pilotage-2026-12-08.md) reste le fil conducteur.
Que peut retrouver et déduire un modèle à partir des représentations du RTL,
avec quelle fidélité, à quel coût et dans quels cas le RTL brut suffit-il ?
Le [backlog](rtlprep-backlog.md) conserve les dettes A–K et la
[transmission](rtlprep-transmission.md) consigne les exécutions et leurs limites.

## Réconciliation des plans

Sources conservées séparément dans la [PR #418](https://github.com/Antoine310/scientist_parseur/pull/418),
[plan Q0–Q7](https://github.com/Antoine310/scientist_parseur/blob/280c58206b105bce2db1bf2b8127ec690d75dc64/docs/roadmap-consultation-llm-2026-12-15.md)
et [état de l'art](https://github.com/Antoine310/scientist_parseur/blob/280c58206b105bce2db1bf2b8127ec690d75dc64/docs/etat-art-2026-12-15.md).
La correspondance se fait par résultat vérifiable. Les numéros Q ont évolué.

| Plan de la #418 | Travail documenté sur la branche de la #449 | Ce qui reste à établir |
|---|---|---|
| Q0, catalogue et concurrence | État de l'art proposé dans la #418 | O8-A, matrice des capacités, accès et limites vérifiés |
| Q1–Q2, découverte et services | [#439, consultation par nom](objectif-8-consultation.md) | O8-B, orientation, hiérarchie et impact, parité des interfaces |
| Q3, comportement | [Événements](objectif-8-evenements.md), [priorités locales](objectif-8-decisions.md), [chemins](objectif-8-chemins.md), [conditions](objectif-8-conditions.md) | O8-C, composition, bits, cycles et preuves sous hypothèses |
| Q4, sélection et formats | [#444, chemins compacts](objectif-8-compacite.md), [#445, budget](objectif-8-budget.md), [#446, fidélité](objectif-8-fidelite.md) | O8-D/E, sélection progressive, intelligibilité et pertes |
| Q5, index et actualisation | Le Q5 réalisé porte sur les plafonds de consultation | O8-I, mesure et invalidation restent ouvertes |
| Q6, benchmark concurrent | Le Q6 réalisé vérifie les faits nécessaires à 12 questions | O8-F, comparaison externe à reproduire |
| Q7, agents | [7T, pilote CPU](rq3-halt-run.md), [#447, questions publiques](objectif-8-benchmark.md), [#448, front unique](objectif-8-front-unique.md), [#449, contexte partagé](objectif-8-contexte-partage.md) | O8-G/H/J, transfert, réserve indépendante et essais appariés |

**Q9 de la #449 appartient à l'objectif 8.** Il mesure un format fixe.
L'[objectif 9](objectif-9-aiguillage.md) étudiera éventuellement le choix
de la représentation. Son identifiant de recherche est RQ4.

## Objectif 8 — Plan de travail

Les identifiants ci-dessous survivent aux changements de numéro de PR.
L'ordre est indicatif. Une étape peut produire plusieurs PR. Les observations
peuvent justifier de revenir au moteur avant d'optimiser une présentation.

| ID et statut | Travail prévu | Critère de sortie |
|---|---|---|
| O8-A · [matrice établie](objectif-8-audit.md) | Auditer les fonctions disponibles, leur granularité, les versions et les limites des trois outils. | Pour chaque intention, conserver source, commande ou référence, exemple, contre-exemple et statut observé, publié, incompatible ou inconnu. |
| O8-B · partiel | Compléter la recherche par nom, source, profil ou instance, la hiérarchie active, les paramètres, les ports, les producteurs, lecteurs et l'impact potentiel d'une modification. | Vérifier les ensembles attendus, homonymes, instances répétées, tableaux, cycles, chemins alternatifs et refus. Comparer les réponses Python, CLI et MCP. |
| O8-C · partiel | Générer des résumés déterministes lisibles des relations et transitions locales. | Relier chaque fait aux bits, conversions, gardes, ordre des écritures, horloge, reset, phase et limites disponibles. Tester conflits, X/Z et absence d'écriture. Conserver les inconnues. |
| O8-D · partiel | Proposer résumé, contexte, détail RTL puis preuve ou observation à la demande. | Mesurer rappel des faits utiles, étapes, ambiguïtés et omissions par budget. Vérifier une continuation stable, le retour au RTL et une explication des refus. Reprendre le cas V6. |
| O8-E · partiel | Étudier la redondance entre faits de chemins et de sorties de modules, puis les formats texte, tables, JSON et hybrides. | Reconstituer exactement les vues annoncées réversibles avec un lecteur indépendant. Pour toute sélection, publier les pertes de faits et alternatives par rapport à l'oracle. |
| O8-I · partiel, en parallèle de B–E | Mesurer les index existants et l'intérêt de résumés persistants, d'un index inverse et de mises à jour incrémentales. | Publier temps à froid et à chaud, mémoire, stockage et amortissement. Si le bénéfice justifie un prototype, comparer chaque mise à jour à une reconstruction complète. Sinon consigner le résultat. |
| O8-F · partiel | Reproduire hors ligne le benchmark hdl-kgraph, puis évaluer HDLxGraph sur les tâches compatibles. | Séparer reproduction des auteurs et comparaison commune. Publier versions, corpus, échecs, dénominateurs et témoins lexicaux. |
| O8-G · ouvert | Transférer les consultations et formats à CV32E40P et CVA6 RV64 en configurations figées. | Comparer avec le RTL et un inventaire indépendant par architecture et famille. Ventiler les erreurs d'identité, de fidélité et de livraison. Préserver une réserve indépendante. |
| O8-H · ouvert | Préenregistrer les questions, oracles, bras, modèles, répétitions, critères et estimation de dépense. | Vérifier l'isolation, le barème et le budget par essai et cumulé, échecs et reprises inclus. Publier un essai à blanc. |
| O8-J · différé | Exécuter les comparaisons LLM après autorisation adaptée au budget et aux modèles. | Publier résultats appariés, cas résolus uniquement avec RTLPrep et cas perdus, incertitude et coûts complets. Décider ensuite du sort de RQ4. |

### Questions de référence pour O8-A et O8-F

Repartir des [quatre tâches agent de hdl-kgraph, révision 7b77bab5](https://github.com/hdl-tools/hdl-kgraph/blob/7b77bab5b546a0a4bd430bbaa17679401a3f4da6/docs/scale/benchmarks.md).
Qui instancie `cdc_2ff_sync` ? Quel est l'impact d'une modification de
`apb4_register_bank` ? Quels sont les domaines d'horloge et leurs traversées ?
Quels sont les ports et paramètres de cette banque ? Vérifier le traitement
des stubs, macros, liens incertains et instances multiples. Distinguer recherche
syntaxique et élaboration. Un croisement repéré ne démontre aucun défaut CDC.

Les auteurs rapportent 46,8 % de réduction médiane des tokens non mis en cache
sur Claude Code (30 essais valides sur 32), avec deux tâches perdantes sur quatre.
Leur médiane de 97,9 % hors ligne concerne un autre protocole de contexte.
Ces chiffres ne fixent aucun seuil de succès pour RTLPrep. Pour
[HDLxGraph](https://arxiv.org/abs/2505.15701), examiner la recherche combinant
AST et flux de données et son adaptation à la tâche. Séparer recherche,
débogage et complétion, documenter la disponibilité du code et des corpus.
Ne jamais présenter une adaptation locale comme une reproduction des auteurs.

### Contrat commun et dettes à garder visibles

- Recenser configuration, sources et includes, macros, packages, types,
  paramètres, hiérarchie, signaux, expressions, processus, transitions,
  inventaires et preuves. Pour chaque famille, indiquer l'accès disponible
  ou une dette. Réutiliser les interfaces existantes quand elles suffisent.
- Joindre les faits par profil, instantané, instance et site contrôlés.
  Préserver RQ1-LOC-01 (#335–336). Une ligne ou un ordinal isolé ne suffit
  pas. Refuser les index périmés. Tester suppression, renommage, modification
  de paramètres, macro, package, include transitif, version et dépendances.
  Prévoir une reconstruction complète de secours et la consultation en lecture seule.
- Rendre version, origine, statut, références ouvrables, limites, compte connu,
  compte livré et suite. Distinguer ambiguïté, absence de données, budget
  atteint, erreur et refus scientifique. Borner tokens, octets, profondeur,
  nœuds, lignes et temps. Ne pas conclure à l'absence sur réponse vide.
- Distinguer information retrouvable dans le RTL, fait représenté, sémantique
  qualifiée et fait livré. Le retour aux sources reste valide quand la
  temporalité ne peut pas être dérivée. Séparer syntaxe, dépendance structurelle,
  influence, faisabilité, exécution, simulation et preuve. Exposer propriété,
  configuration, hypothèses, domaine, verdict et contre-exemples éventuels.
- Garder visibles les 78 obligations DECODE et les 36 divergences historiques
  de masques RVFI du [bilan A–K](roadmap-pilotage-2026-12-08.md), avec leurs
  périmètres d'origine. Vérifier leur état avant toute nouvelle affirmation.
  Conserver oracle ISA, simulation CPU, validation formelle, généralisation
  à d'autres corpus dont Ibex et OpenTitan, sécurité matérielle et reproductibilité.

## Repères à conserver avant de comparer

| Question | Témoin et limite |
|---|---|
| RQ1 · Quelles connaissances du RTL sont conservées et qualifiées ? | [#446](objectif-8-fidelite.md) retrouve tous les témoins pour 11/12 questions en intégral, 7/12 à 2 048 et 11/12 à 8 192 tokens. La lecture terminale V6 coûte 680 tokens supplémentaires en requête directe. Garder le score initial. |
| RQ2 · Combien coûte leur mise à disposition ? | [#449](https://github.com/Antoine310/scientist_parseur/pull/449#issuecomment-7819285493) mesure 82 692 tokens d'entrée en D contre 111 420 en C et 7 292 en RTL ciblé sur 16 questions publiques. La restitution exacte de C ne démontre ni complétude du RTL ni gain LLM. |
| RQ3 · Le modèle résout-il mieux le problème ? | [7T](objectif-8-consultation.md) observe 50 795 tokens totaux en V et 28 128 en R hybride, avec une sortie de 4 457 à 5 302. Les bras sont propres au protocole. Garder les surcoûts et éviter les conclusions causales sur le format. |

### Prochaine campagne de comparaison

1. Prévoir six niveaux, de l'affectation locale aux gardes et priorités,
   aux traversées de modules, aux cycles successifs, aux interactions
   pipeline/mémoire/registres puis au diagnostic sur CPU. Ajouter des
   questions ambiguës, impossibles et des cas où un seul fichier suffit.
2. Figer les réponses et témoins indépendamment des moteurs. Séparer
   développement, pilote et [réserve par famille](rq3-reserved.md).
   Exclure les questions publiques, variantes #415 et pilotes déjà vus du
   test final. Vérifier la disponibilité et l'intégrité de la réserve avant
   usage. Isoler les sessions et interdire au modèle l'accès aux corrigés.
3. Comparer à question constante RTL brut intégral, RTL ciblé, recherche
   lexicale forte, index, RTLPrep historique, vue optimisée et hybride.
   Déclarer le coût de localisation des extraits et l'aide fournie.
   Séparer format à faits constants, sélection à budget constant, structure
   seule ou enrichie, accès direct ou MCP. Analyser à part les bras
   incompatibles. Tester aussi des tâches de modification si autorisées,
   avec contrôles fonctionnels, sécurité et non-régression.
4. Suivre la [directive révisée](https://github.com/Antoine310/scientist_parseur/pull/304#issuecomment-7625632274).
   Comparer chaque modèle avec et sans RTLPrep. Inclure les catégories
   pointe, intermédiaire et compacte sans fournisseur favorisé. Vérifier
   versions, accès et prix au moment de l'expérience. Codex, GPT, Claude,
   Gemini et des modèles compacts dont Qwen sont des candidats. Garder
   Sol et Terra comme références des pilotes. Aucun achat implicite.
5. Apparier budgets, questions et barèmes, alterner l'ordre, répéter
   les essais et traiter les questions d'une famille comme corrélées.
   Fixer à l’avance les marges de qualité, mesurer exactitude, raisonnement justifié,
   citations, omissions, abstentions, hallucinations et erreurs d'intégration.
   Distinguer réponses justes avec les deux bras, avec un seul et avec aucun.
   Publier aussi les cas défavorables, les délais dépassés et les échecs MCP.
6. Rapporter entrée, sortie, total, raisonnement observable sans double
   comptage, cache lu et écrit, outils, tours, latence et coût effectif.
   Inclure construction et mises à jour amorties selon le nombre de questions.
   Conserver tentatives et rejets, avec analyse de tous les essais et des
   essais valides séparément. Publier les empreintes et le protocole de reprise.

## Objectif 9 — Décision différée sur RQ4

La question utilisateur reste naturelle. Le sélecteur n'a accès ni au
corrigé ni à une indication imposée du meilleur outil. Appliquer le
[contrat RQ4](objectif-9-aiguillage.md) après O8-J.

| ID | Décision attendue |
|---|---|
| O9-A · [volume étudié](lot8-aiguillage.md), qualité en attente | Rechercher des inversions reproductibles de classement entre brut, ciblé, RTLPrep et hybride à qualité comparable. Estimer la marge après frais de sélection. |
| O9-B · conditionnel | Si la marge le justifie, comparer choix par le LLM, règle déterministe en amont et partage des rôles. Autoriser retour aux sources, approfondissement et abstention. |
| O9-C · conditionnel | Geler les règles avant le test réservé. Comparer à la meilleure stratégie fixe applicable, reprises et erreurs incluses. Décider d'adopter, différer ou abandonner et publier le résultat, même négatif. |

## Journal de décision et reprise

**20 décembre 2026 · Périmètres après [#583](https://github.com/Antoine310/scientist_parseur/pull/583#issuecomment-7886774754).**
Base `c6b6de9`, certifiée et non fusionnée à la revue. Les écarts de coût
H28a changent de signe selon le témoin sur les trois groupes CPU.
La comparaison principale exige désormais une transformation autonome à
fichiers entiers. Garder les anciens identifiants, mesures et diagnostics.
Contrôler la fidélité avant H30. Les entrées historiques ci-dessous décrivent
leur état à la date du lot et ne valent pas autorisation de lancement.

**[H27 · Contrat et références](h27-factorisation.md).** Départ #576 e08eab4 certifiée. Figer les deux panels H20, leurs replis et le contenu avant factorisation. Étendre ensuite la comparaison aux contrôles H25 sans effacer les refus H26.

**[H27 · Lecteur préalable](h27-factorisation.md).** Contrat f34ac88. Les deux reçus H20 sont reproduits. Lecteur séparé des paires et contrôle par empreinte avant écriture du producteur. Aucun score modèle.

**[H27 · Résultat des paires](h27-factorisation.md).** Lecteur 0fdf1c5. Onze restitutions exactes, deux replis. Sur CVA6, F consomme 469 tokens contre 499 pour B. Sur le pilote, 1 380 contre 1 271. 123 tests ciblés réussis. Suite sur les contextes groupés de H25.

**[H27 · Contrat de regroupement](h27-factorisation.md).** Base #577 491b7d1. Comparer 428 blocs et 8 020 sélections isolées, avec les limites H21 et H26, les deux témoins RTL, les actions de processus et les gardes.

**[H27 · Témoin des contextes](h27-factorisation.md).** Contrat 9ac0760. Le parcours ascendant et la vue H25 concordent sur 2 328 et 5 692 écritures. Témoin par bloc et lecteur autonome figés avant partage. Les trois divergences de découpage restent signalées.

**[H27 · Accès isolé et regroupé](h27-factorisation.md).** Lecteur e787881. 16 896 restitutions exactes. Le partage réduit le coût des blocs face à D mais reste plus cher que B dans 421 cas sur 428. Traiter les 174 dépassements isolés du CSR, sans cacher les autres alternatives.

**[H27 · Contrat de lecture des listes](h27-factorisation.md).** Base #578 6f7d7e1. Conserver les 90 et 77 alternatives des grandes listes CSR. Protocole Q à frontières réversibles et accès borné sans suppression.

**[H27 · Lecteur des listes et des fragments](h27-factorisation.md).** Contrat 7dd5e28. Contrôle indépendant des frontières entre tokens, des octets et de la fin de message. Le consommateur doit réassembler avant lecture.

**[H27 · Sélecteur et restitution](h27-factorisation.md).** Lecteur d2aaba8. Les deux exemples de sélection et les contrôles de corruption sont exécutés. 161 tests ciblés réussis. Une clé de processus erronée provoque un refus. Les coûts de transport sont séparés du contenu.

**[H27 · Bilan de la factorisation](h27-factorisation.md).** Code dc367f6. Les 8 020 clés isolées tiennent dans 4 096 tokens. Douze blocs entiers exigent encore une suite. Q coûte 40,65 % de plus que le RTL ciblé sur les blocs. 5 362 tests locaux réussis. H28 à préparer sans inférence.

**[H28 · Contrat de préparation](h28-preparation.md).** Base #579 9a66ba5. Distinguer onze diagnostics locaux, six requêtes intermodules sur deux cœurs et la réserve indépendante intacte. Aucune inférence autorisée par cette préparation.

**[H28 · Références antérieures aux bancs](h28-preparation.md).** Corrigés publics pour onze cas locaux et six cas intermodules, dont deux requièrent les deux complétions. Sept tests de barème réussis. Simulations intermodules et préparation des entrées en attente. Aucun appel.

**[H28 · Chaînes vérifiées sur les sources](h28-preparation.md).** Sept instances réélaborées, huit observations conformes à l’oracle 44b8262. Avertissement CASEINCOMPLETE du LSU qualifié et conservé avec les trois avertissements SRAM. Dix tests réussis. Comparaison des messages et CI encore à faire.

**[H28 · Messages et grille hors ligne](h28-preparation.md).** 17 questions, 68 cellules, 66 messages distincts. Deux constructions identiques. Q plus coûteux que le RTL ciblé sur les deux chaînes. 234 tests ciblés réussis. CI et certification à suivre. Réserve scellée, aucune inférence.

**[H28 · Préparation complète](h28-preparation.md).** Après 9e26f75, 234 tests ciblés et 5 379 sur la suite locale. Manifeste reproduit, barème et comptage hors ligne vérifiés. Les 136 emplacements par modèle restent théoriques. Conditions de collecte et de lancement en attente. Aucun gain d’utilité mesuré.

**[H28a · Contrat antérieur aux générations](h28a-terra.md).** Depuis #580 certifiée bdb2d47, autorisation limitée à la grille publique Terra Medium, 136 générations et 2 USD maximum. Réservation selon les comptes individuels du fournisseur. Collecteur à qualifier, aucune génération à ce stade.

**[H28a · Comptage et collecteur](h28a-terra.md).** Protocole antérieur 29865c2. Réservation de 1,780100 USD pour 136 essais. 232 tests réussis, arrêt et reprise à 71 sur transport fictif. La campagne réelle aura son propre relevé. Aucun score de modèle à ce jalon.

**[H28a · Lancement et revue](h28a-terra.md).** Depuis #581, premier essai réel réservé et vérifié puis reprise à la position suivante. Les 136 positions incluent cet essai. Rapprochement des reçus et lecture des explications en attente. Aucun lancement additionnel.

**[H28a · Point de sauvegarde 1](h28a-terra.md).** 32 réponses relues sur 136. Registre privé conservé. Réponses et avis provisoires sauvegardés par empreinte, sans ordre des bras. Mesures par format et contrôle final en attente.

**[H28a · Premier passage](h28a-terra.md).** 68 réponses et justifications sauvegardées par empreinte. Des interprétations concurrentes des quatre stimuli et des affirmations annexes sur monitor ont été relevées. Aucun changement de consigne. Reprise des mêmes questions en ordre de bras inversé. Aucune conclusion comparative avant les 136 avis.

**[H28a · Revue intermédiaire](h28a-terra.md).** 108 avis sauvegardés par empreinte. Les répétitions non concordantes et les assertions sur des signaux hors sélection doivent rester visibles. Résultats appariés et attribution des coûts différés jusqu’au relevé intégral.

**[H28a · Relecture terminée](h28a-terra.md).** 136 réponses reçues et relues, aucun essai restant. Avis enregistrés avant rapprochement des positions. Coût standard de 0,624015 USD d’après le registre, à réconcilier hors ligne. Aucune autre génération autorisée.

**[H26 · Contrat des règles locales](h26-regles.md).** Départ #573 certifiée 720f0fe. Reprendre les 137 premiers refus H20 en distinguant le site, le nouveau candidat, la qualification binaire et le lien au front. Conserver les références H20 et les 405 refus historiques H21.

**[H26 · Attentes des premiers obstacles](h26-regles.md).** Contrat cbde0e2. Témoin manuel H21 et sources par position sur 20 sites de processus. Attentes pour les 66 indices, 42 littéraux et 24 paramètres. Vérifier ensuite les événements du compilateur avant toute extension.

**[H26 · Résultat du diagnostic](h26-regles.md).** Témoin 5abbff1 vérifié aux 137 positions. Les 66 indices sont dans les bornes, 42 littéraux et 24 paramètres. Les 71 conditionnelles comprennent 63 gardes paramétriques et huit gardes sur données. 89 tests ciblés réussis. Consulter CI et certificat de #574.

**[H26 · Contrat des conditionnelles](h26-regles.md).** Base #574 0e52733. Sélection des 71 premiers refus de conditionnelle. Quatre familles de témoins prévues, incluant la priorité du PC et les états de classification contradictoires. Aucune admission anticipée.

**[H26 · Tables des choix et priorités](h26-regles.md).** Après c2c1550, 71 clés et 16 projections de source. Entrées binaires locales, lignes gagnantes et mutants figés. Les résultats du moteur et les preuves restent à établir.

**[H26 · Extension des gardes](h26-regles.md).** Témoin db3f2a7. Les 71 processus ont compilé lors de l’exploration. 107 tests ciblés réussis. Les essais du banc statique et les diagnostics d’indices de la voie inactive sont documentés. Vérification finale des preuves en cours.

**[H26 · Résultats des choix binaires](h26-regles.md).** Code 2ff8ffd. 71 clés sur 71 vérifiées, 16 projections SAT distinctes, 16 mutants réfutés et rejoués, 4 134 vecteurs supplémentaires. 74 compilations sur 348 dans le transfert. Les dix diagnostics de la voie inactive restent enregistrés. Voir la CI et le certificat de #575.

**[H26 · Contrat des lectures et des fronts](h26-regles.md).** Base #575 653a22e. Réconcilier les 66 premiers refus d’indice. Pour les 36 SRAM, distinguer ancien mot, masque, adresse retenue, donnée visible et reset. Conserver chaque site hors itération.

**[H26 · Oracle SRAM](h26-regles.md).** Après 6e647d3, 36 instances attendues, 1 031 cycles de simulation locale, six tests de l’oracle. Trois diagnostics strictement contrôlés. Extension du compilateur et vérifications formelles encore à faire.

**[H26 · Adresses et lien au front](h26-regles.md).** Témoin 9ddfdc9, 141 tests ciblés réussis. Les 36 paires de processus concordent avec leurs positions, symboles, types et chemins. La sélection des 66 clés conserve 30 refus. Rejeu consolidé et suite complète en cours.

**[H26 · Résultats et reprise](h26-regles.md).** Code 396df67. Après 107 nouvelles compilations sur neuf positions, 130 sur 428 compilés et 298 refus. Deux propriétés SMT locales, quatre mutants réfutés, 1 031 cycles simulés. 5 297 tests locaux réussis. Consulter les certificats des trois PR avant reprise.

**[H25 · Contrat de livraison MCP](h25-livraison.md).** Base #570 certifiée f45d28c. Comparer les messages après sélection explicite, à la première page et après pagination complète, aux témoins H21 et H24. O9 reste conditionnel.

**[H25 · Témoin des sites](h25-livraison.md).** Contrat 93966cf. Les positions couvrent aussi les deux types de sélection. Figer les 121 872 réponses, les 874 résultats négatifs et la différence de 435 avant livraison. Service encore à tester.

**[H25 · Sites reçus par MCP](h25-livraison.md).** Témoin 1ed9272. Après correction du calcul de taille, 121 872 sites vérifiés et 874 négatifs accessibles par clé, dont les 435 absents des compléments H23 seuls. 126 tests ciblés réussis. Consulter la CI et le certificat de #571. Suite sur les positions physiques.

**[H25 · Contrat de navigation physique](h25-livraison.md).** Après #571 5bbd34c, en attente de CI. Demander les fichiers et lignes des positions H22 de masque 00. Vérifier aussi les tokens écartés lors du prétraitement, sans déduire leur activité globale.

**[H25 · Témoin des variantes](h25-livraison.md).** Après 6d62236. Le frontal a désactivé 5 256 clés physiques distinctes au moins une fois. Toutes appartiennent aux 20 554 positions H22 visées. Les 3 033 lignes de retour sont fixées avant consultation MCP.

**[H25 · Navigation par fichier et ligne](h25-livraison.md).** Témoin 57474fc. Les 521 820 tokens et les 20 554 positions particulières sont retrouvés par le client. Parmi 3 033 lignes sélectionnées, 86 demandent une suite. 134 tests ciblés réussis. Suivre la CI et le certificat de #572. Contrôles et actions ensuite.

**[H25 · Contrat du contexte de contrôle](h25-livraison.md).** Après #572 b20ade4, sous réserve de CI. Tester la recherche par instance, la lecture complète par écriture et le retour aux lignes effectivement citées. Rendre les refus antérieurs indissociables de la consultation.

**[H25 · Témoin des écritures](h25-livraison.md).** Contrat ecf64bb. Les 8 020 écritures renvoient à 6 456 lignes distinctes. Conserver les premiers motifs de refus H21 de 405 processus. Le parcours du client reste à vérifier.

**[H25 · Lecteur progressif et préparation locale](h25-livraison.md).** Témoin ee9c961. 144 tests ciblés réussis. Le parcours des 2 328 écritures CV32E40P a retrouvé les opérateurs. Mesure CVA6, rejeux transversaux et suite complète en cours. Les chiffres définitifs et le certificat restent à vérifier.

**[H25 · Bilan de livraison](h25-livraison.md).** Code fcd160f. Les 8 020 écritures sont vérifiées après pagination et 1 152 exigent une suite. Les 405 refus de processus H21 restent visibles. Six préparations contrôlées et quatre rejeux A et B identiques. 144 tests ciblés et 5 232 tests complets réussis. CI et certifications sur les PR.

**[H24 · Contrat de lecture autonome](h24-autonomie.md).** Départ #567 a0ea87b certifiée. Séparer lecture sans RTL et relecture explicite. Figer les réponses par clé avant le lecteur. Aucun lancement LLM.

**[H24 · Références physiques](h24-autonomie.md).** Contrat 4db14fc. Les clés et champs des 521 820 tokens ont été vérifiés contre les empreintes des archives. Tester les deux modes autonomes avant de mesurer le recours au RTL.

**[H24 · Lecture lexicale isolée](h24-autonomie.md).** Témoin 39e493c. Les 521 820 textes sont exacts aux positions attendues. Garder les 836 écarts de sorte, les 1 572 abstentions et 501 266 coordonnées incomplètes. Le retour explicite aux sources récupère les champs et octets restants. 69 tests ciblés réussis. Certification sur #568 après CI. Suite, relations et contextes.

**[H24 · Contrat de lecture des relations](h24-autonomie.md).** Base #568 361bd8c. Vérifier les chemins et alternatives, les déclarations parentes et expansions, les refus et champs de conversion. Isoler la lecture de H23 des compléments historiques.

**[H24 · Références des relations](h24-autonomie.md).** Contrat 53f674c. Nouvelles élaborations, empreintes des chemins H23 inchangées, 4 512 déclarations englobantes distinctes et 15 290 expansions de tokens. Tester le lecteur séparé sur les deux configurations.

**[H24 · Résultats relationnels](h24-autonomie.md).** Référence fd6ae44. Les chemins des 8 020 écritures et les 4 512 déclarations englobantes concordent. Les seuls compléments H23 restituent explicitement 439 des 874 refus ou non-résolutions. Le registre H22 restitue les 874. Conserver cette différence pour H25. 91 tests ciblés réussis. CI et certification sur #569.

**[H24 · Contrat de la variante lexicale](h24-autonomie.md).** Après #569 706d4c0. Comparer à A une relecture des catégories par le texte, un index des longueurs de ligne puis les deux ensemble. Le témoin reste celui de 39e493c. Expérience supplémentaire sur les configurations de développement.

**[H24 · Premier essai de restitution des coordonnées](h24-autonomie.md).** Contrat eca1088. 112 tests ciblés réussis. L’essai combiné en mémoire retrouve les champs des deux cœurs. Une frontière déplacée à taille constante peut échapper aux contrôles internes. Geler les deux empreintes et rejouer sur des index persistés.

**[H24 · Résultats de la variante isolée](h24-autonomie.md).** Après b42c12d. Les 521 820 tokens ont les cinq champs vérifiés avec les longueurs de ligne et la règle lexicale. Index de 287 333 octets. Les trois JSON complets représentent 86 362 563 octets. Aucune extrapolation à la norme ou aux gains LLM. 113 tests ciblés et 5 201 tests complets réussis. Suite H25 après contrôle des certificats.

**[H22 · Contrat de localisation](h22-h23.md).** Départ #563 e55d5ba certifiée. Figer les trois sorties H21 par configuration et rapprocher les clés par champ. Examiner aussi les positions sans témoin et les sortes hors famille. Préparer les oracles H23 avant toute récupération.

**[H22 · Différence de référence](h22-h23.md).** Après 334c0be, contrôle sur les six sorties H21. Les 46 refus de #401 ont déjà une transcription exacte dans written. Vérifier la jonction, les autres familles et la présence réelle des champs.

**[H22 · Registre par occurrence](h22-h23.md).** Référence f33f673. Les 296 300 clés des deux configurations sont reliées à 19 vues, 257 517 autres visites restent hors taxonomie. 27 tests H21–H22 réussis. H23 doit restituer les opérandes, les contrôles et les sorties de boucle sans crédit d’exécution.

**[H23 · Contrat combinatoire](h22-h23.md).** Base #564 6b96059. Figer les chemins, opérateurs, assertions et sorties de boucle avant de produire un instantané consultable. Ne pas modifier le compilateur H20 ni les refus #401.

**[H23 · Témoin ascendant](h22-h23.md).** Contrat e61d047. 8 020 écritures combinatoires, 240 assertions immédiates et cinq break recensés avant descente. Les effectifs des actions et des chemins partiels sont distincts.

**[H23 · Écritures combinatoires](h22-h23.md).** Témoin 0b0ee24. Tous les chemins des 8 020 écritures concordent dans la nouvelle vue, dont les 476 clés H22. 97 tests ciblés réussis et 6 mutations rejetées. Les 3 écarts stricts et les refus historiques sont conservés. Étendre maintenant la cartographie du langage.

**[H23 · Contrat SystemVerilog](h22-h23.md).** Base #565 aa7054c. Conserver les arbres de syntaxe partagés et qualifier les liens par occurrence, y compris les sortes hors famille. Préserver les absences de lien, les expansions et les variantes hors configuration.

**[H23 · Témoin de syntaxe](h22-h23.md).** Contrat 4db594a. Visiteurs de référence figés sur les arbres des deux configurations avant indexation. Observer 113 et 200 sortes de syntaxe ne mesure pas la part du langage prise en charge.

**[H23 · Première projection syntaxique](h22-h23.md).** Témoin b7b868f. Deux observateurs facultatifs sans changement du recensement. Vérifier les bornes de chacun des 428 994 sous-arbres par une seconde mesure. Classer à part les noms générés et les éléments sans syntaxe.

**[H23 · Liens et témoins complémentaires](h22-h23.md).** Après 49c4552, 428 994 sous-arbres et les deux populations vérifiés. 103 tests ciblés et 5 126 tests complets réussis après distinction des processus et assertions. Examiner les 51 cas sans lien ni reçu et les références nommées.

**[H23 · Témoin des identités élaborées](h22-h23.md).** Sur 0c89e1f, visite indépendante depuis les tops. Deux instances racines, 25 opérations, 22 variables et deux appels sans lien direct. Garder séparées les 43 510 références NamedValue sans syntaxe propre.

**[H23 · Bilan de conservation SystemVerilog](h22-h23.md).** Témoin 3ee7720. [Rapport par famille](h23-systemverilog.md). 428 994 sous-arbres et 43 510 références supplémentaires contrôlés. Les 51 cas restants des familles ont une identité élaborée, refus préservés. 106 tests ciblés et 5 129 tests locaux complets réussis. H24 doit éprouver un lecteur indépendant sans le RTL. Certifications sur les PR #564 à #566 après CI. Aucune fusion.

**[H23 · Contrat sur les positions physiques](h22-h23.md).** Après #566 8f90eb8. Examiner les 20 554 positions de code 00 avec un témoin séparé des directives et des adresses physiques. Conserver les statuts H22 et les inconnues.

**[H23 · Témoin de prétraitement](h22-h23.md).** Contrat f768fa3. À partir du RTL et du masque H21, le témoin localise les 20 554 positions. Confronter les champs à H22, H23b et à un autre parcours du prétraitement. Aucun crédit de conservation autonome.

**[H23 · Directives dans les expansions](h22-h23.md).** Après 2a7e7f8, les témoins physiques concordent. Les 44 visites de directives sans plage physique directe sur CVA6 ont deux origines et 22 appels. Les identifier séparément sans créer de sites physiques.

**[H23 · Bilan des positions physiques](h22-h23.md).** Témoin 2a7e7f8 et complément 25fb683. Les 20 554 tokens sans correspondance H22 ont un texte brut et une plage englobante contrôlés. Les 44 visites indirectes sont séparées. 119 tests ciblés et 5 144 tests locaux complets réussis. Voir le [rapport par famille](h23-systemverilog.md). H24 doit éprouver la reconstruction sans sources. CI et certification sur #567, sans fusion.

**[H21 · Contrat et feuille de route](h21-conservation.md).** Après #560 b6d081e. Priorité à la conservation sur les deux configurations avant tout nouvel enrichissement. O8-J et O9 différés. Prochain contrôle, populations physiques et élaborées indépendantes.

**[H21 · Références](h21-conservation.md).** Contrat 8aae7db. Parcours des deux tops, 23 145 et 273 155 visites des familles retenues. Les multiplicités concordent. Vérifier les champs et la localisation au prochain jalon.

**[H21 · Inventaire et témoins physiques](h21-conservation.md).** Référence 7c20c6d. Deux relectures physiques et élaborations locales. 27 et 29 familles réconciliées. Les 27 732 et 298 240 positions sans ces témoins ne sont pas des omissions prouvées. 24 tests ciblés réussis. Suite, vérifier le contenu #401 et les processus.

**[H21 · Contrat de livraison](h21-conservation.md).** Après #561 6cfc94a. Comparer tous les champs visés de #401 aux deux élaborations. Distinguer les tokens du bloc de ceux présents dans les seules écritures. Séparer les trois divergences physiques et le décompte des règles.

**[H21 · Origine des trois écarts](h21-conservation.md).** Contrat 2424ca7. Première inspection des fiches de #401 réussie. Écarts stricts localisés sur des littéraux. Vérifier séparément la conservation des octets couverts, sans reclasser les blocs.

**[H21 · Contenu et processus](h21-conservation.md).** Sur #561 6cfc94a, contrôle des 36 246 fiches de #401 et des 1 289 processus, dont 428 combinatoires. Les trois divergences strictes se limitent au découpage des octets couverts. 52 tests ciblés réussis. Contrôler maintenant la récupération des gardes sur demande.

**[H21 · Référence des contrôles](h21-conservation.md).** Sur #562 9cb2eef. Étendre le contre-parcours H19 aux 404 instances CVA6. Les 5 646 écritures physiques des always_comb sont retrouvées par ascendance. Vérifier la restitution des en-têtes et garder les 298 ascendances non résolues de la configuration entière.

**[H21 · Bilan de conservation](h21-conservation.md).** Après #562 9cb2eef, référence 2d6790a. Contrôles sur demande vérifiés pour toutes les écritures de 66/66 et 303/362 blocs combinatoires. 59 occurrences RV64 à 27 origines restent incomplètes. Suite locale 5 101 réussis, aucun ignoré avec Verilator 5.040 après quatre échecs XML en 5.055. H22 doit localiser les lacunes par champ, sans note globale. Certificats sur les PR #561–563. Aucune fusion automatique.

**[H20 · Inventaire](h20-processus.md).** Départ #557, 19d93d9. Les 176 processus et 80 always_comb ont été figés avant mesure. Prochain contrôle, classer chaque tentative sans retirer les refus.

**[H20 · Mesure](h20-processus.md).** Oracle 62697da. H19 compile 5/80 processus combinatoires. 49 des 75 refus rencontrent d'abord un case. Deux audits natifs et 49 tests ciblés réussis. Priorité aux multiplexeurs à bras vérifiables.

**[H20 · Oracles de transfert](h20-processus.md).** À partir de d5a462c, quatorze tables manuelles et un circuit à boucles imbriquées figés avant compilation.

**[H20 · Extension](h20-processus.md).** Oracles 51df950. Compilation 20/80, 15 admissions CPU avec SAT locale dont une référence rétrospective. Transfert synthétique séparé. 62 tests ciblés, 16 contre-exemples rejoués. Suite, comparaison hors développement.

**[H20 · Contrat de transfert](h20-processus.md).** Gel de 401 autres instances CVA6, huit circuits publics appariés et oracle indépendant avant comparaison A/B/R. Réserve intacte.

**[H20 · Résultats intermédiaires](h20-processus.md).** Trois candidats sur 348 dans le transfert. Le pilote public donne huit refus initiaux puis six équations et deux replis avec FixedRead. R reste plus cher que B. Suite, diagnostic rétrospectif sur les trois candidats réels.

**[H20 · Comparaison A/B/R](h20-processus.md).** Gel 5687a2e, pilote f6376bd. 24 requêtes synthétiques et 9 sur CVA6, hors ligne. Trois confrontations SAT locales rétrospectives sur CVA6, trois mutants rejoués. R coûte 571 tokens contre 499 pour B. Suite locale 5 078 réussis, 10 ignorés. O8-H reste ouvert, O9 différé.

**H19 · Oracle des chemins · [H19](h19-controle.md).**
Plan en trois jalons après #554. Deux parcours du même frontal, références
sur CVA6 et CV32E40P gelées avant extraction.

**H19 · Chemins réconciliés · [H19](h19-controle.md).**
Oracle 3bd2200, accord sur les deux périmètres. La restitution des
en-têtes précède toute interprétation de priorité.

**H19 · Contrat de restitution · [H19](h19-controle.md).**
Comparer des lignes repérables dans G aux en-têtes vérifiés et mesurer le
coût à la demande ainsi que le surcoût exhaustif.

**H19 · Restitution à la demande · [H19](h19-controle.md).**
Plan d4e5996. Tous les chemins physiques sélectionnés disposent de leurs
en-têtes vérifiés. Ajouter l'ensemble à G coûte 39,44 % et 51,21 % de plus.
Privilégier la consultation avant une mesure complète avec recherche.

**H19 · Priorité locale, contrat · [H19](h19-controle.md).**
Geler les quatre oracles avant toute généralisation. Deux architectures
et une boucle décroissante pour réfuter une priorité systématique au plus
grand port.

**H19 · Confrontation aux oracles · [H19](h19-controle.md).**
Quatre règles générées, quatre obligations locales satisfaites et quatre
mutants réfutés puis rejoués. La liste exhaustive des alternatives est
coûteuse. Conserver la règle et examiner la factorisation sans perte.

**H19 · Règles à la demande · [H19](h19-controle.md).**
Après ddeb710, vérification réversible du regroupement par cible. Les
petits exemples n'amortissent pas le coût de la légende. O8-H reste
ouvert sur la généralité et les refus. O8-J et O9 restent en attente.

**H18 · [Coût et limites des vues hybrides](h18-cva6.md).**
Plan eddcedd, mesures 88753e2. Terra 6.1 medium, 0,340847 USD.
Succès avec citations A 4/4, B 4/4, G 0/4 et H 3/4. L'explicitation
locale de la priorité coïncide avec la résolution de la paire de
forwarding. Deux abstentions persistent sur le flush. Examiner dans
O8-H le contexte de contrôle entourant les écritures, puis tester le
transfert hors développement. O8-J et l'évaluation de bout en bout
restent ouverts. Décision O9 inchangée.

**Lot 8 après H17 · [Reporter RQ4](lot8-aiguillage.md).**
Plan 1b8a2fe, calcul 93c9cfb. RTL seul le plus court sur 72/72 entrées,
marge de 0,64 % sur H17 avec récepteur et numéros face aux tables fixes,
aucune économie API additionnelle à score historique égal dans H12.
Le cas sans numéros reste distinct. L'exemple de polarité montre comment
retrouver l'opérateur dans le RTL ou les expressions. Retour à O8-H puis
O8-J pour mesurer le raisonnement et le coût complet, sans choix automatique.

**Lot 7 après H17 · [Réserve et contrôle des entrées](lot7-reserve.md).**
Plan 30becaf, engagement avant simulation b0496e9, reçu 55c96c9 et
livraison fc16133. Douze lignées synthétiques, équilibrées CSR et hors CSR.
Les trois bras tiennent en 8 192 tokens par question, mais ajouter index et
graphe multiplie le volume par 4,12 face au RTL seul. Mesure corrigée
après séparation des arêtes et tokens. Aucune conclusion de qualité.
Avant la comparaison, faire revoir oracles et réalisme, vérifier l'isolation
du candidat et fixer modèle, plafonds, prix et autorisation. Garder ouverte
la documentation longue et le transfert industriel. Reporter l'aiguillage
jusqu'aux observations appariées d'O8-J.

**Lot 6 après H17 · [Essai à blanc](lot6-protocole.md).**
Plan af7551e gelé avant les mesures. Les colonnes économisent 16,90 %
face aux relations en JSON en cumul, mais le contexte reste plus coûteux
que les fichiers seuls. La syntaxe active et les relations donnent les
mêmes lignes dans les 108 cas. Deux preuves locales et 784 appels MCP
appariés. Au lot 7, constituer les familles indépendantes CSR et hors CSR,
avec témoins scellés. O8-J et RQ4 restent conditionnels.

**Lot 6 après H17** · [Plan des comparaisons](lot6-protocole.md).
Geler avant mesure les témoins directs et interactifs, la syntaxe active,
les budgets, l'oracle et les familles futures. Développement sur les
108 requêtes de la #550. Aucun résultat réservé ni appel fournisseur.

**Lot 5 après H17** · [Recherche depuis les ports](lot5-recherche.md).
Les 39 références externes CVA6 sont retrouvées. Sur 108 requêtes de
développement, 68 réponses exactes par mots, 81 par syntaxe, 108 par
syntaxe active et 108 par symboles. Un homonyme synthétique sépare les
deux dernières méthodes. Aucun gain du graphe sur le témoin actif sur
ces deux extraits réels. Au lot 6, conserver ce témoin et comptabiliser
son élaboration. Geler périmètre, oracles, budgets et règles d'arrêt.

**Lot 4 après H17** · [Annexe H et contrôles locaux](lot4-temporalite.md).
Priorité de la paire O543–544 et 15 sites NBA hors FACT reliés aux
alternatives de 13 registres. Les projections locales passent simulation
et SAT, les deux mutants sont réfutés. Conserver +224 tokens par entrée
CVA6 et +894 par corps CV32E40P face à G. Prochain contrôle, recherche
hiérarchique et effets après le port, sans conclure sur la qualité LLM.

**Lot 3 après H17** · [Vue G à fichiers constants](lot3-hybride.md).
Les 236 sites manquants et cinq refus du corps avec texte lexical sont retrouvables
sur CVA6. Les 12 entrées coûtent 7,50 % de moins que le RTL numéroté et
1,04 % de plus que le RTL sans numéros. Sur le cœur CV32E40P, le corps G
coûte 17,56 % de plus que le RTL numéroté. Garder G comme témoin. Au lot 4,
vérifier les gardes et l'ordre de mise à jour avant toute expérimentation.

**Lot 2 après H17** · [Trace des 465 sites H16](lot2-trace-h16.md).
Les 236 sites physiques hors FACT sont écartés par la jointure aux ports.
Les 138 autres restent identiques jusqu'aux douze messages. Sur les 91
refus, distinguer 86 adaptateurs et cinq écritures lexicalement récupérables.
Au lot 3, construire à fichiers constants un complément sourcé pour les
sites insuffisamment représentés et vérifier son coût avant toute inférence.

**Lot 1 après H17** · [Carte de 14 familles et contrôle des recoupements](lot1-acquis.md).
Réutiliser les affectations natives et conserver les relations des ports
par référence. Sur CV32E40P et CVA6 RV64, toutes les affectations du contexte
retrouvent leurs champs natifs. Cela ne qualifie pas les relations ajoutées.
Prochaine vérification au lot 2, localiser le premier écart de chaque site H16
entre rapports, projection, tables et message.

**Après la #544** · [Séquence de huit lots](#huit-lots-après-h17).
La #401 dispose déjà de 236 affectations physiques non transmises dans F.
Le [contrôle exploratoire](apres-h17-affectations.md) motive une réconciliation
des rapports avant de poursuivre la compression. Le score H16 reste inchangé.
Prochaine vérification, inventorier les interfaces utilisables et rapprocher
leurs identités sur plusieurs configurations.

| Référence | Décision | Limite et prochaine vérification |
|---|---|---|
| [#447](https://github.com/Antoine310/scientist_parseur/pull/447#issuecomment-7817139996) | Conserver les refus et différer RQ4 | Les cas séquentiels demandent une nouvelle projection. |
| [#448](https://github.com/Antoine310/scientist_parseur/pull/448#issuecomment-7818614844) | Qualifier le front unique et les six chemins locaux | Les entrées compactes de relay augmentent de 6 626 tokens. |
| [#449](https://github.com/Antoine310/scientist_parseur/pull/449#issuecomment-7819285493) | Partager les métadonnées identiques | Tester la lisibilité et comparer le coût d'accès aux faits. |
| Révision après #449 | Prioriser O8-A et la consultation avant de poursuivre O8-E | Conserver les deux pistes. La comparaison externe et l'indexation restent ouvertes. |
| [O8-A](objectif-8-audit.md) | Distinguer sites et instances dans O8-B | Deux comptes égaux cachent des identités différentes. Garder O8-C-INV et O8-D-LIMIT. |
| B1 · [occurrences](objectif-8-instances.md) | Conserver chaque chemin élaboré même à coordonnée égale | Les sites inactifs restent hors index. Poursuivre avec les ancêtres. |
| B2 · [ancêtres](objectif-8-instances.md) | Conserver une relation par origine et ancêtre | Séparer plafond de profondeur et fin de page. Vérifier les interfaces. |
| B3 · [interfaces](objectif-8-instances.md) | Étendre rtl_module sans modifier son résumé par défaut | Contrôler les trois interfaces puis traiter O8-C-INV. |
| C1 · [paramètres](objectif-8-valeurs.md) | Résoudre par instance, symbole et type | Conserver les refus et rapprocher les conversions des chemins NBA. |
| C2 · [décisions](objectif-8-valeurs.md) | Rattacher la valeur au nœud NBA pendant le parcours | Égalité de largeur obligatoire. Prochaine vérification, restitution des refus dans les résumés. |
| C3 · [résumés](objectif-8-valeurs.md) | Présenter les alternatives par cible et refuser les vues partielles | Mesurer la fidélité et le coût sans présumer un gain agentique. |
| C4 · [audit](objectif-8-valeurs.md) | Conserver le témoin RTL et le surcoût sur lanes | 148 observations binaires concordantes. Tester la consultation progressive O8-D. |
| D1 · [Liens de décision](objectif-8-progressif.md) | #459 | Vérifier les lignes RTL et les ancres refusées. |
| D2 · [Retour au RTL](objectif-8-progressif.md) | #460 | Borner les réponses avec reprise exacte. |
| D3 · [Reprise par curseur](objectif-8-progressif.md) | #461 | Mesurer le coût cumulé et le rappel intermodule. |
| D4 · [Coût des compléments](objectif-8-progressif.md) | #462 | Vérifier la parité MCP et conserver les cas négatifs. |
| D5 · [Consultation MCP progressive](objectif-8-progressif.md) | #463 | O8-E, mesurer et réduire la redondance sans perdre les alternatives. |
| E1 · [Inventorier les faits répétés dans les réponses D4](objectif-8-mutualisation.md) | #464 | Mutualiser uniquement les sous-arbres identiques. |
| E2 · [Mutualiser les sous-arbres JSON exacts des réponses](objectif-8-mutualisation.md) | #465 | Reconstruire indépendamment chaque réponse et tester les corruptions. |
| E3 · [Reconstruire les réponses avec un lecteur indépendant](objectif-8-mutualisation.md) | #466 | Comparer les formats et leurs coûts complets. |
| E4 · [Comparer quatre présentations réversibles hors ligne](objectif-8-mutualisation.md) | #467 | Ventiler les pertes, les gains et les refus par architecture. |
| E5 · [Réconcilier coûts et fidélité sur les deux architectures](objectif-8-mutualisation.md) | #468 | O8-I et O8-F, coûts des index et préparation de la comparaison externe. |
| I1 · [Mesurer la construction des index de consultation](objectif-8-index-comparaisons.md) | #469 | Mesurer la première consultation et le second passage à résultat constant. |
| I2 · [Chronométrer les consultations Q6 à réponses constantes](objectif-8-index-comparaisons.md) | #470 | Estimer séparément le coût amorti sur les préfixes de questions. |
| I3 · [Estimer le coût amorti sur les préfixes Q6](objectif-8-index-comparaisons.md) | #471 | Rejouer les témoins externes disponibles de hdl-kgraph hors ligne. |
| F1 · [Rejouer les témoins hors ligne de hdl-kgraph](objectif-8-index-comparaisons.md) | #472 | Qualifier la disponibilité des entrées HDLxGraph avant toute comparaison. |
| F2 · [Qualifier les entrées HDLSearch et les conditions de comparaison](objectif-8-index-comparaisons.md) | #473 | O8-F et G, préparer le corpus commun et son témoin lexical sans ajout de cibles. |
| F3 · [Figer le corpus commun de recherche structurelle](objectif-8-parents.md) | #474 | Figer les deux oracles et vérifier les instances actives indépendamment. |
| F4 · [Figer les parents syntaxiques et les hiérarchies actives](objectif-8-parents.md) | #475 | Construire les deux témoins textuels et compter les tokens. |
| F5 · [Comparer la livraison du RTL complet et du contexte lexical](objectif-8-parents.md) | #476 | Exécuter les deux index sur les mêmes octets et conserver leurs réponses. |
| F6 · [Interroger les deux moteurs sur les mêmes profils](objectif-8-parents.md) | #477 | Compter omissions, ajouts, coûts natifs et projections sur trois constructions. |
| F7 · [Réconcilier la fidélité des parents et le coût de chaque livraison](objectif-8-parents.md) | #478 | Transférer le protocole aux deux processeurs et conserver la provenance dans une vue compacte. |
| F8 · [Inventorier le schéma interne de hdl-kgraph](objectif-8-graphes.md) | #479 | Capturer les deux graphes natifs sans confondre schéma et observations. |
| F9 · [Extraire les graphes natifs des deux profils](objectif-8-graphes.md) | #480 | Comparer les faits, les sites et les occurrences avec les deux oracles. |
| F10 · [Comparer déclarations et sites aux deux oracles F4](objectif-8-graphes.md) | #481 | Qualifier les liaisons, sélections et paramètres avec des tests de mutation. |
| F11 · [Localiser les écarts de précision des liaisons de ports](objectif-8-graphes.md) | #482 | Identifier les mécanismes distincts de HDLxGraph par inspection statique. |
| F12 · [Distinguer recherche AST, flux amont et évaluation HDLxGraph](objectif-8-graphes.md) | #483 | Consolider la matrice des connaissances et prioriser les mécanismes transférables. |
| F13 · [Consolider la matrice des connaissances et le plan de transfert](objectif-8-graphes.md) | #484 | Retour à la vue compacte avec provenance, lecteur indépendant puis transfert CV32E40P et CVA6. |
| G1 · [Figer le protocole et la projection commune des ports](objectif-8-representations.md) | #485 | Rétablir les sélections et compacter à information constante. |
| G2 · [Restituer les indices et factoriser les valeurs par colonne](objectif-8-representations.md) | #486 | Comparer table et texte structuré. |
| G3 · [Isoler le coût des libellés en table et en texte structuré](objectif-8-representations.md) | #487 | Introduire relations et extraits mutualisés. |
| G4 · [Comparer relations hiérarchiques et résumé avec extraits RTL](objectif-8-representations.md) | #488 | Vérifier la réversibilité et les oracles du banc. |
| G5 · [Contre-lire les six vues et vérifier les connexions attendues](objectif-8-representations.md) | #489 | Mesurer séparément le coût et la livraison sous plafond. |
| G6 · [Mesurer hors ligne les contextes par instance à budget égal](objectif-8-representations.md) | #490 | Transférer sur les 782 ports du CV32E40P. |
| G7 · [Réconcilier les 782 ports et mesurer les vues du CV32E40P](objectif-8-representations.md) | #491 | Rejouer le même protocole sur CVA6 RV64. |
| G8 · [Mesurer le transfert aux 403 instances de CVA6 RV64](objectif-8-representations.md) | #492 | Consolider les contrastes et les limites sans choisir de format par défaut. |
| G9 · [Réconcilier coûts, refus et omissions des six vues](objectif-8-representations.md) | #493 | Isoler taille et répétition puis comparer les candidats utiles aux sources sur questions indépendantes. RQ4 différée. |
| G10 · [Isoler taille et répétition des signaux à schéma constant](objectif-8-contrastes.md) | #494 | Préparer les questions appariées et les messages complets. |
| G11 · [Apparier les cinq messages sur deux configurations du banc](objectif-8-contrastes.md) | #495 | Transférer sur CPU et tester le barème sans modèle. |
| G12 · [Préparer les six consultations CPU et leur notation isolée](objectif-8-contrastes.md) | #496 | Conserver R1 et comparer séparément des extraits RTL par blocs avant tout essai à budget égal. |
| G13 · [Sélectionner les instanciations par lexèmes sur le banc](objectif-8-blocs.md) | #497 | Transférer le témoin syntaxique aux deux CPU. |
| G14 · [Transférer la sélection de blocs aux deux CPU épinglés](objectif-8-blocs.md) | #498 | Vérifier les citations et réconcilier les budgets appariés. |
| G15 · [Contrôler les lignes et les budgets communs des six conditions](objectif-8-blocs.md) | #499 | Contrôler la granularité puis tester les traversées de plusieurs fichiers et les homonymes. |
| G16 · [Restreindre les vues aux ports demandés sans perdre les refus](objectif-8-parcours.md) | #500 | Comparer au RTL filtré sur les mêmes noms. |
| G17 · [Comparer les lignes RTL et les vues sur les seuls ports nommés](objectif-8-parcours.md) | #501 | Passer de la lecture directe à la remontée entre fichiers. |
| G18 · [Remonter les ports entre fichiers par identité de symbole](objectif-8-parcours.md) | #502 | Éprouver les collisions et les ruptures de continuité. |
| G19 · [Tester les renommages et les collisions de noms](objectif-8-parcours.md) | #503 | Comparer les coûts des parcours sans nom intermédiaire fourni. |
| G20 · [Comparer dix conditions sur les parcours entre fichiers](objectif-8-parcours.md) | #504 | Préparer les appels isolés et le barème hors ligne. |
| G21 · [Préparer les messages isolés et la notation des parcours](objectif-8-parcours.md) | #505 | Qualifier la résolution syntaxique des portées generate, préparer une réserve indépendante et comptabiliser la recherche. |
| G22 · [Localiser les portées nommées sur le RTL physique](objectif-8-semantique.md) | #506 | Relier les paramètres effectifs aux chemins actifs. |
| G23 · [Lier les valeurs effectives aux deux configurations F9](objectif-8-semantique.md) | #507 | Éprouver les tableaux générés et les noms répétés. |
| G24 · [Qualifier les indices générés et les branches paramétrées](objectif-8-semantique.md) | #508 | Distinguer chemin, site physique partagé et configuration. |
| G25 · [Refuser les identités ambiguës et les profils étrangers](objectif-8-semantique.md) | #509 | Rejouer les remontées par port avec prise en compte des blocs nommés. |
| G26 · [Réévaluer le témoin syntaxique sur les six parcours CPU](objectif-8-semantique.md) | #510 | Extraire les décisions locales du banc relay. |
| G27 · [Extraire les décisions de front et leur provenance Q7](objectif-8-semantique.md) | #511 | Vérifier la partition binaire et les priorités locales. |
| G28 · [Vérifier la partition des gardes et les priorités locales](objectif-8-semantique.md) | #512 | Composer les deux registres sur un front et vérifier le domaine binaire. |
| G29 · [Composer les lectures avant front et la stabilisation de relay](objectif-8-semantique.md) | #513 | Exécuter les mêmes transitions sur le RTL épinglé. |
| G30 · [Confronter les 65 536 transitions au RTL simulé](objectif-8-semantique.md) | #514 | Comparer les interventions unitaires immédiates et différées. |
| G31 · [Qualifier les effets immédiats et différés à état fixé](objectif-8-semantique.md) | #515 | Constituer la réserve indépendante et mesurer les coûts complets avant inférence. |
| H1 · [Figer le plan des deux strates expérimentales](objectif-8-reserve.md) | #516 | Contrôler les paires et les contrastes indépendamment des moteurs. |
| H2 · [Vérifier les paires et refuser les collisions entre strates](objectif-8-reserve.md) | #517 | Sceller les nouveaux cas et vérifier les tables sur deux simulateurs. |
| H3 · [Sceller le complément hiérarchique après double simulation](objectif-8-reserve.md) | #518 | Tester la notation sur des témoins publics fictifs. |
| H4 · [Noter les traces et les abstentions avec témoins alternatifs](objectif-8-reserve.md) | #519 | Auditer hors ligne la préparation de messages isolés. |
| H5 · [Isoler les messages et rejouer le barème à blanc](objectif-8-reserve.md) | #520 | Geler les bras, les coûts, les modèles et les conditions d’isolation avant toute inférence. |
| H6 · [Préparer sept conditions sur la réserve sans exposer les corrigés](objectif-8-reserve.md) | #521 | Mesurer construction, rendu et tokens. Chiffrer les scénarios sans appel. |
| H7 · [Mesurer les coûts des conditions et isoler les doublons](objectif-8-reserve.md) | #522 | Répéter hors ligne les émissions, la notation et les refus de plafond. |
| H8 · [Répéter le plan isolé et tester les refus budgétaires](objectif-8-reserve.md) | #523 | Vérifier disponibilité, tarifs, comptage fournisseur, registre de dépense et autorisation avant lancement. |
| H9 · [Tester le registre et les plafonds avec un transport fictif](objectif-8-reserve.md) | #524 | Valider le comptage et les modèles depuis un environnement privé avant toute génération. |
| H10 · [Comparaison sur deux réserves](objectif-8-reserve.md) | #525 | Aucun gain de coût sur fichiers courts. Séparer format et sémantique sur de nouvelles familles avant tout routage. |

À chaque décision durable, ajouter une ligne indiquant référence Git ou PR,
choix, raison, résultat ou statut, limite et prochaine vérification. Mettre à
jour l'étape concernée, les dettes et le point de reprise dans la même PR.
Conserver les conclusions remplacées avec un lien vers la correction.

## H11 · Après H10

[Recherche par signal CVA6](h11-cva6.md), Terra exploratoire puis validation indépendante à préparer. Conserver les dettes A–K, les échecs de format H10 et le coût complet de recherche avant routage.

H11 terminé, #526–532. [Bilan par signal](h11-cva6.md). D gagne trois cas et en perd un face au ciblage lexical. Répliquer sur de nouvelles familles avec un concurrent capable de retrouver les gardes et mesurer le coût initial avant routage.

H12 · [Traces multicycles](h12-cva6.md). Confronter la vue enrichie à une sélection de processus complets, conserver les échecs et séparer calcul et localisation.

H12 #533–536. [Bilan](h12-cva6.md) sur six paires contrôleur–frontend. Aucun gain de score face au ciblage par processus. Mesurer ensuite les dépendances hors de ce chemin et le coût complet de construction.

## Neuf familles de questions pour les agents · H13

Taxonomie expérimentale distincte de RQ1–3 et des jalons historiques Q0–Q7.
[Premier pilote sur l'émission CVA6](h13-cva6.md).

| Famille | Compétence à mesurer |
|---|---|
| Q1 | Localiser et relier les ports |
| Q2 | Calculer une valeur et justifier le mécanisme |
| Q3 | Suivre les états et les priorités sur plusieurs cycles |
| Q4 | Expliquer le rôle d'un signal, registre, module ou sous-système |
| Q5 | Distinguer comportement observable, choix plausible et intention documentée |
| Q6 | Analyser l'impact local d'une modification |
| Q7 | Diagnostiquer une anomalie et expliciter les hypothèses |
| Q8 | Expliquer l'architecture sans identifiant fourni, puis découvrir le périmètre |
| Q9 | Proposer et vérifier du RTL, d'abord une expression, ensuite des modifications intégrées |

Conserver les coûts de préparation, le coût des erreurs, la provenance,
les abstentions, les résultats négatifs et la distinction entre preuve et
hypothèse. Prévoir une double notation indépendante, de nouvelles familles
et la comparaison intermodèles avant une conclusion doctorale.

H13 #537–540. [Résultats et limites](h13-cva6.md). Q4 et Q8, cinq succès communs A, B, D. Gain de coût D/B limité. Prochaine expérience, découverte du périmètre et notation indépendante des explications.

**[H29 · Contrat](h29-fichiers.md).** Depuis #582 certifiée 211f071, CI 50616388567 à 50/50 et 38 archives contrôlées. Branche rtlprep/h29-fichiers. Reprendre les 17 questions publiques à fichiers entiers avec témoin de numérotation. Vérifications et devis à faire, aucun nouvel appel.

**[H29 · Référence](h29-fichiers.md).** Contrat 83a6813. 17 témoins A reproduits. La remontée inclut désormais les deux affectations composées détectées par H27. Référence physique de 42 blocs et 179 écritures, 9 tests locaux réussis. Construction des messages I puis vérification autonome à faire.

**[H29 · Fichiers et devis](h29-fichiers.md).** Référence 71bfd22. 16 fichiers restitués, 42 blocs et 179 écritures rapprochés. Deux divergences de découpage casez maintenues. 534 tests ciblés réussis. Plan d7a799fd pour 68 positions, 0,488648 USD en projection. Aucune inférence. Contrôler les simulations des textes restitués, les coûts et la CI.

**[H29 · Validation locale](h29-fichiers.md).** Branche rtlprep/h29-fichiers sur #582, contrat 83a6813, référence 71bfd22, messages 2327d40. Coût avec numéros de A −3,45 % en entrée, sans numéros +19,12 % selon la sonde hors grille. Simulations sur les textes restitués, 536 tests ciblés et 5 451 locaux réussis après correction du test monitor. [#583](https://github.com/Antoine310/scientist_parseur/pull/583) en attente du certificat opérationnel. Vérifier autorisation propre, tarif et provision avant tout appel. La grille de H28a est close.
