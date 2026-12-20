# RTLPrep — Point de reprise

## Reprise après #583 · 20 décembre 2026

**Commencer par le [contrôle hors ligne à fichiers entiers](roadmap-objectifs-8-9.md#prochaine-vérification-avant-h30).**
Comparer RTL-Fichiers à une transformation autonome des mêmes fichiers.
L’ingénieur choisit les fichiers. Le générateur ignore les questions et
les corrigés. Les blocs choisis à la main restent un diagnostic secondaire.
H30 conserve la sélection automatique et H31 les consultations itératives.

- [#583 certifiée](https://github.com/Antoine310/scientist_parseur/pull/583#issuecomment-7886774754)
  à `c6b6de9`, sans fusion lors de la revue. I est un témoin hybride avec
  index ajouté au RTL intégral. Les 68 positions A/I restent en attente.
  H28a est close. Réserve scellée, aucun nouvel appel autorisé.
- Relecture hors ligne des [136 réponses H28a](h28a-terra.md#comparaison-par-groupe)
  avec `python -m scripts.h28a_results` et recomptage des entrées du
  [plan H29](../benchmarks/h29/plan.json). Sur CVA6 local, LSU–OBI et SRAM,
  F ou Q coûte moins que les fichiers entiers et davantage que les extraits
  fournis. L’efficacité de la localisation automatique reste inconnue.
- Prochaine preuve à produire avec H20, H24–H27 et un lecteur indépendant.
  Distinguer `order0` et `order1` sans rouvrir le RTL, puis vérifier les
  autres paires, le multiplicateur et LSU–OBI. Publier le message livré,
  les divergences et les refus avant toute mesure sur modèle. Voir les
  [critères de reprise](rtlprep-backlog.md). Les entrées antérieures
  ci-dessous décrivent les états successifs du projet.

## H29 · Validation locale

[Comparaison à fichiers entiers](h29-fichiers.md). Branche rtlprep/h29-fichiers sur #582, contrat 83a6813, référence 71bfd22, messages 2327d40. Coût avec numéros de A −3,45 % en entrée, sans numéros +19,12 % selon la sonde hors grille. Simulations sur les textes restitués, 536 tests ciblés et 5 451 locaux réussis après correction du test monitor. [#583](https://github.com/Antoine310/scientist_parseur/pull/583) en attente du certificat opérationnel. Vérifier autorisation propre, tarif et provision avant tout appel. La grille de H28a est close.

## H29 · Fichiers et devis

[Comparaison à fichiers entiers](h29-fichiers.md). Référence 71bfd22. 16 fichiers restitués, 42 blocs et 179 écritures rapprochés. Deux divergences de découpage casez maintenues. 534 tests ciblés réussis. Plan d7a799fd pour 68 positions, 0,488648 USD en projection. Aucune inférence. Contrôler les simulations des textes restitués, les coûts et la CI.

## H29 · Référence

[Comparaison à fichiers entiers](h29-fichiers.md). Contrat 83a6813. 17 témoins A reproduits. La remontée inclut désormais les deux affectations composées détectées par H27. Référence physique de 42 blocs et 179 écritures, 9 tests locaux réussis. Construction des messages I puis vérification autonome à faire.

## H29 · Contrat

[Comparaison à fichiers entiers](h29-fichiers.md). Depuis #582 certifiée 211f071, CI 50616388567 à 50/50 et 38 archives contrôlées. Branche rtlprep/h29-fichiers. Reprendre les 17 questions publiques à fichiers entiers avec témoin de numérotation. Vérifications et devis à faire, aucun nouvel appel.

## Reprise après H28a · 136 générations consommées

[Protocole, réponses et résultats](h28a-terra.md). Ne jamais relancer la
campagne ni utiliser son plafond restant. La réserve est fermée. Depuis
#580 certifiée, [#581](https://github.com/Antoine310/scientist_parseur/pull/581#issuecomment-7885416896)
9576ae9, CI 50614689763 à 50/50 et 38 archives contrôlées. Puis
[#582](https://github.com/Antoine310/scientist_parseur/pull/582)
sur `rtlprep/h28a-terra`, grille 9bc571d, relecture figée 01927fc.
Le commentaire de certification de #582 donnera SHA final, arbre, CI et
liens d’archives après validation. PR empilées sans fusion.

Terra Medium. 387 460 entrées et 47 311 sorties. 0,624015 USD sur les
reçus, aucune troncature ou relance. Valeurs et lignes conformes sur
131/136, accord avec justification suffisante sur 118/136. Les deux
témoins sont au plafond pour les champs attendus. Les explications ont
été relues sans affichage des formats, par un seul opérateur. Les
résultats sont exploratoires. 461 tests ciblés et 5 405 réussites locales.
Recompter avec `python -m scripts.h28a_results`. Ne pas déduire une
absence d’écriture d’un extrait sans pilote. Poursuivre la qualification
des frontières de contexte, des écritures hors fragment et des coûts
de localisation. Les 298 refus locaux H26, les douze blocs longs de H27,
les axes A–K, les contrôles d’indépendance et le réexamen O9 restent ouverts.

## H28a · Contrat antérieur aux générations

[Protocole Terra](h28a-terra.md). Depuis #580 certifiée bdb2d47, autorisation limitée à la grille publique Terra Medium, 136 générations et 2 USD maximum. Réservation selon les comptes individuels du fournisseur. Collecteur à qualifier, aucune génération à ce stade.

## H28a · Comptage et collecteur

[Protocole Terra](h28a-terra.md). Protocole antérieur 29865c2. Réservation de 1,780100 USD pour 136 essais. 232 tests réussis, arrêt et reprise à 71 sur transport fictif. La campagne réelle aura son propre relevé. Aucun score de modèle à ce jalon.

## H28a · Lancement et revue

[Protocole Terra](h28a-terra.md). Depuis #581, premier essai réel réservé et vérifié puis reprise à la position suivante. Les 136 positions incluent cet essai. Rapprochement des reçus et lecture des explications en attente. Aucun lancement additionnel.

## H28a · Point de sauvegarde 1

[Protocole Terra](h28a-terra.md). 32 réponses relues sur 136. Registre privé conservé. Réponses et avis provisoires sauvegardés par empreinte, sans ordre des bras. Mesures par format et contrôle final en attente.

## H28a · Premier passage

[Protocole Terra](h28a-terra.md). 68 réponses et justifications sauvegardées par empreinte. Des interprétations concurrentes des quatre stimuli et des affirmations annexes sur monitor ont été relevées. Aucun changement de consigne. Reprise des mêmes questions en ordre de bras inversé. Aucune conclusion comparative avant les 136 avis.

## H28a · Revue intermédiaire

[Protocole Terra](h28a-terra.md). 108 avis sauvegardés par empreinte. Les répétitions non concordantes et les assertions sur des signaux hors sélection doivent rester visibles. Résultats appariés et attribution des coûts différés jusqu’au relevé intégral.

## H28a · Relecture terminée

[Protocole Terra](h28a-terra.md). 136 réponses reçues et relues, aucun essai restant. Avis enregistrés avant rapprochement des positions. Coût standard de 0,624015 USD d’après le registre, à réconcilier hors ligne. Aucune autre génération autorisée.

## Reprise après préparation de H28

[Protocole, mesures et reproduction](h28-preparation.md). Les brouillons
restent empilés depuis #576. Certifications opérationnelles de
[#577](https://github.com/Antoine310/scientist_parseur/pull/577#issuecomment-7878718898)
491b7d1 et [#578](https://github.com/Antoine310/scientist_parseur/pull/578#issuecomment-7878735039)
6f7d7e1, 50/50 chacune, archives vérifiées et reçus identiques au rejeu.
Puis [#579](https://github.com/Antoine310/scientist_parseur/pull/579)
9a66ba5 et [#580](https://github.com/Antoine310/scientist_parseur/pull/580)
sur `rtlprep/h28-preparation`. Contrat 572b698, références 44b8262,
modules simulés 45f29c6, grille 9e26f75. Les commentaires de certification
donnent le SHA final, la fusion de test, la CI et les empreintes des
archives une fois les contrôles terminés. Aucune fusion effective.

Les deux chaînes publiques coûtent davantage en Q qu’en RTL ciblé.
Les 298 refus locaux H26, les 12 blocs longs et les limites de fidélité
restent ouverts. Les deux entrées inconnues exigent les deux complétions.
Prochaine étape expérimentale conditionnelle, valider la collecte des
répétitions, le modèle et les coûts avant toute inférence expressément
autorisée. Les 72 questions de la réserve restent scellées. Maintenir
O9 différé, le développement du moteur, O8-J et les axes A–K.

## Reprise après H27

[Contrat, mesures par périmètre et coûts négatifs](h27-factorisation.md).
Depuis #576 certifiée e08eab4, brouillons [#577](https://github.com/Antoine310/scientist_parseur/pull/577)
491b7d1, [#578](https://github.com/Antoine310/scientist_parseur/pull/578)
6f7d7e1 et [#579](https://github.com/Antoine310/scientist_parseur/pull/579)
après dc367f6. Consulter les certificats des heads avant reprise.
Aucune fusion. Les paires F sont réversibles sur les onze messages H20.
Le partage P et la notation Q préservent les 8 020 clés et les limites,
dont 298 refus H26. Les 174 dépassements isolés de P disparaissent avec
Q. Le RTL ciblé reste moins coûteux sur 416 blocs sur 428. H28 doit
mesurer justesse, abstention et coût complet. La réserve reste scellée.

## Reprise après H26

[Contrat, rejeu, résultats et limites](h26-regles.md). Brouillons empilés
sur #573, sans fusion. [#574](https://github.com/Antoine310/scientist_parseur/pull/574#issuecomment-7877867730)
0e52733, [#575](https://github.com/Antoine310/scientist_parseur/pull/575)
653a22e et [#576](https://github.com/Antoine310/scientist_parseur/pull/576)
après 396df67. Vérifier les certificats de chaque head pour la CI et le
rejeu des deux rapports depuis les archives. Aucun appel de modèle.

H26 réconcilie 137 premiers refus du transfert, dont 107 compilations
locales supplémentaires et 30 refus à l’obstacle suivant. Conserver
les 298 refus du parcours optatif, les 861 processus hors compilateur,
les témoins historiques et la distinction entre preuve binaire sur
extraits, simulation du composant et validité CPU. H27 porte sur la
factorisation réversible des conditions et citations à contenu constant.
Inclure les refus, le coût de reconstruction et le concurrent RTL ciblé.
H28 et O9 restent différés.

## Reprise après H25

[Protocole, mesures et limites de livraison](h25-livraison.md). Trois
brouillons empilés depuis #570 certifiée. Vérifier les commentaires
permanents de [#571](https://github.com/Antoine310/scientist_parseur/pull/571)
5bbd34c, [#572](https://github.com/Antoine310/scientist_parseur/pull/572)
b20ade4 et [#573](https://github.com/Antoine310/scientist_parseur/pull/573)
après fcd160f pour la CI et les empreintes des archives. Aucune fusion.

Le service optionnel livre un contexte choisi explicitement. Les 874
résultats négatifs, les 20 554 positions particulières et le détail des
8 020 écritures sont vérifiés dans leurs périmètres respectifs. Le
client doit poursuivre les pages et connaître la clé. Aucun modèle n’a
été évalué. Reprendre en H26 les 71 premiers refus de conditionnelle et
les 66 de domaine d’indice H20 avec des témoins indépendants. Distinguer
des 405 processus refusés par le compilateur historique H21.

## Reprise après H24

[Contrat, mesures et rejeu](h24-autonomie.md). PR empilées
[#568](https://github.com/Antoine310/scientist_parseur/pull/568) 361bd8c,
[#569](https://github.com/Antoine310/scientist_parseur/pull/569) 706d4c0
et [#570](https://github.com/Antoine310/scientist_parseur/pull/570) après
b42c12d. Consulter les certificats après CI avant de reprendre. Les trois
PR restent sans fusion à la publication. Prochain périmètre H25, contenu
réel des messages, sans campagne payante. Les fichiers sources restent
nécessaires pour la reconstruction intégrale des octets dans ce protocole.

## H27 · Contrat et références

[Mesures et protocole](h27-factorisation.md). Départ #576 e08eab4 certifiée. Figer les deux panels H20, leurs replis et le contenu avant factorisation. Étendre ensuite la comparaison aux contrôles H25 sans effacer les refus H26.

## H27 · Lecteur préalable

[Mesures et protocole](h27-factorisation.md). Contrat f34ac88. Les deux reçus H20 sont reproduits. Lecteur séparé des paires et contrôle par empreinte avant écriture du producteur. Aucun score modèle.

## H27 · Résultat des paires

[Mesures et protocole](h27-factorisation.md). Lecteur 0fdf1c5. Onze restitutions exactes, deux replis. Sur CVA6, F consomme 469 tokens contre 499 pour B. Sur le pilote, 1 380 contre 1 271. 123 tests ciblés réussis. Suite sur les contextes groupés de H25.

## H27 · Contrat de regroupement

[Mesures et protocole](h27-factorisation.md). Base #577 491b7d1. Comparer 428 blocs et 8 020 sélections isolées, avec les limites H21 et H26, les deux témoins RTL, les actions de processus et les gardes.

## H27 · Témoin des contextes

[Mesures et protocole](h27-factorisation.md). Contrat 9ac0760. Le parcours ascendant et la vue H25 concordent sur 2 328 et 5 692 écritures. Témoin par bloc et lecteur autonome figés avant partage. Les trois divergences de découpage restent signalées.

## H27 · Accès isolé et regroupé

[Mesures et protocole](h27-factorisation.md). Lecteur e787881. 16 896 restitutions exactes. Le partage réduit le coût des blocs face à D mais reste plus cher que B dans 421 cas sur 428. Traiter les 174 dépassements isolés du CSR, sans cacher les autres alternatives.

## H27 · Contrat de lecture des listes

[Mesures et protocole](h27-factorisation.md). Base #578 6f7d7e1. Conserver les 90 et 77 alternatives des grandes listes CSR. Protocole Q à frontières réversibles et accès borné sans suppression.

## H27 · Lecteur des listes et des fragments

[Mesures et protocole](h27-factorisation.md). Contrat 7dd5e28. Contrôle indépendant des frontières entre tokens, des octets et de la fin de message. Le consommateur doit réassembler avant lecture.

## H27 · Sélecteur et restitution

[Mesures et protocole](h27-factorisation.md). Lecteur d2aaba8. Les deux exemples de sélection et les contrôles de corruption sont exécutés. 161 tests ciblés réussis. Une clé de processus erronée provoque un refus. Les coûts de transport sont séparés du contenu.

## H27 · Bilan de la factorisation

[Mesures et protocole](h27-factorisation.md). Code dc367f6. Les 8 020 clés isolées tiennent dans 4 096 tokens. Douze blocs entiers exigent encore une suite. Q coûte 40,65 % de plus que le RTL ciblé sur les blocs. 5 362 tests locaux réussis. H28 à préparer sans inférence.

## H28 · Contrat de préparation

[Mesures et protocole](h28-preparation.md). Base #579 9a66ba5. Distinguer onze diagnostics locaux, six requêtes intermodules sur deux cœurs et la réserve indépendante intacte. Aucune inférence autorisée par cette préparation.

## H28 · Références antérieures aux bancs

[Mesures et protocole](h28-preparation.md). Corrigés publics pour onze cas locaux et six cas intermodules, dont deux requièrent les deux complétions. Sept tests de barème réussis. Simulations intermodules et préparation des entrées en attente. Aucun appel.

## H28 · Chaînes vérifiées sur les sources

[Mesures et protocole](h28-preparation.md). Sept instances réélaborées, huit observations conformes à l’oracle 44b8262. Avertissement CASEINCOMPLETE du LSU qualifié et conservé avec les trois avertissements SRAM. Dix tests réussis. Comparaison des messages et CI encore à faire.

## H28 · Messages et grille hors ligne

[Mesures et protocole](h28-preparation.md). 17 questions, 68 cellules, 66 messages distincts. Deux constructions identiques. Q plus coûteux que le RTL ciblé sur les deux chaînes. 234 tests ciblés réussis. CI et certification à suivre. Réserve scellée, aucune inférence.

## H28 · Préparation complète

[Mesures et protocole](h28-preparation.md). Après 9e26f75, 234 tests ciblés et 5 379 sur la suite locale. Manifeste reproduit, barème et comptage hors ligne vérifiés. Les 136 emplacements par modèle restent théoriques. Conditions de collecte et de lancement en attente. Aucun gain d’utilité mesuré.

## H26 · Contrat des règles locales

[Mesures et protocole](h26-regles.md). Départ #573 certifiée 720f0fe. Reprendre les 137 premiers refus H20 en distinguant le site, le nouveau candidat, la qualification binaire et le lien au front. Conserver les références H20 et les 405 refus historiques H21.

## H26 · Attentes des premiers obstacles

[Mesures et protocole](h26-regles.md). Contrat cbde0e2. Témoin manuel H21 et sources par position sur 20 sites de processus. Attentes pour les 66 indices, 42 littéraux et 24 paramètres. Vérifier ensuite les événements du compilateur avant toute extension.

## H26 · Résultat du diagnostic

[Mesures et protocole](h26-regles.md). Témoin 5abbff1 vérifié aux 137 positions. Les 66 indices sont dans les bornes, 42 littéraux et 24 paramètres. Les 71 conditionnelles comprennent 63 gardes paramétriques et huit gardes sur données. 89 tests ciblés réussis. Consulter CI et certificat de #574.

## H26 · Contrat des conditionnelles

[Mesures et protocole](h26-regles.md). Base #574 0e52733. Sélection des 71 premiers refus de conditionnelle. Quatre familles de témoins prévues, incluant la priorité du PC et les états de classification contradictoires. Aucune admission anticipée.

## H26 · Tables des choix et priorités

[Mesures et protocole](h26-regles.md). Après c2c1550, 71 clés et 16 projections de source. Entrées binaires locales, lignes gagnantes et mutants figés. Les résultats du moteur et les preuves restent à établir.

## H26 · Extension des gardes

[Mesures et protocole](h26-regles.md). Témoin db3f2a7. Les 71 processus ont compilé lors de l’exploration. 107 tests ciblés réussis. Les essais du banc statique et les diagnostics d’indices de la voie inactive sont documentés. Vérification finale des preuves en cours.

## H26 · Résultats des choix binaires

[Mesures et protocole](h26-regles.md). Code 2ff8ffd. 71 clés sur 71 vérifiées, 16 projections SAT distinctes, 16 mutants réfutés et rejoués, 4 134 vecteurs supplémentaires. 74 compilations sur 348 dans le transfert. Les dix diagnostics de la voie inactive restent enregistrés. Voir la CI et le certificat de #575.

## H26 · Contrat des lectures et des fronts

[Mesures et protocole](h26-regles.md). Base #575 653a22e. Réconcilier les 66 premiers refus d’indice. Pour les 36 SRAM, distinguer ancien mot, masque, adresse retenue, donnée visible et reset. Conserver chaque site hors itération.

## H26 · Oracle SRAM

[Mesures et protocole](h26-regles.md). Après 6e647d3, 36 instances attendues, 1 031 cycles de simulation locale, six tests de l’oracle. Trois diagnostics strictement contrôlés. Extension du compilateur et vérifications formelles encore à faire.

## H26 · Adresses et lien au front

[Mesures et protocole](h26-regles.md). Témoin 9ddfdc9, 141 tests ciblés réussis. Les 36 paires de processus concordent avec leurs positions, symboles, types et chemins. La sélection des 66 clés conserve 30 refus. Rejeu consolidé et suite complète en cours.

## H26 · Résultats et reprise

[Mesures et protocole](h26-regles.md). Code 396df67. Après 107 nouvelles compilations sur neuf positions, 130 sur 428 compilés et 298 refus. Deux propriétés SMT locales, quatre mutants réfutés, 1 031 cycles simulés. 5 297 tests locaux réussis. Consulter les certificats des trois PR avant reprise.

## H25 · Contrat de livraison MCP

[Mesures et protocole](h25-livraison.md). Base #570 certifiée f45d28c. Comparer les messages après sélection explicite, à la première page et après pagination complète, aux témoins H21 et H24. O9 reste conditionnel.

## H25 · Témoin des sites

[Mesures et protocole](h25-livraison.md). Contrat 93966cf. Les positions couvrent aussi les deux types de sélection. Figer les 121 872 réponses, les 874 résultats négatifs et la différence de 435 avant livraison. Service encore à tester.

## H25 · Sites reçus par MCP

[Mesures et protocole](h25-livraison.md). Témoin 1ed9272. Après correction du calcul de taille, 121 872 sites vérifiés et 874 négatifs accessibles par clé, dont les 435 absents des compléments H23 seuls. 126 tests ciblés réussis. Consulter la CI et le certificat de #571. Suite sur les positions physiques.

## H25 · Contrat de navigation physique

[Mesures et protocole](h25-livraison.md). Après #571 5bbd34c, en attente de CI. Demander les fichiers et lignes des positions H22 de masque 00. Vérifier aussi les tokens écartés lors du prétraitement, sans déduire leur activité globale.

## H25 · Témoin des variantes

[Mesures et protocole](h25-livraison.md). Après 6d62236. Le frontal a désactivé 5 256 clés physiques distinctes au moins une fois. Toutes appartiennent aux 20 554 positions H22 visées. Les 3 033 lignes de retour sont fixées avant consultation MCP.

## H25 · Navigation par fichier et ligne

[Mesures et protocole](h25-livraison.md). Témoin 57474fc. Les 521 820 tokens et les 20 554 positions particulières sont retrouvés par le client. Parmi 3 033 lignes sélectionnées, 86 demandent une suite. 134 tests ciblés réussis. Suivre la CI et le certificat de #572. Contrôles et actions ensuite.

## H25 · Contrat du contexte de contrôle

[Mesures et protocole](h25-livraison.md). Après #572 b20ade4, sous réserve de CI. Tester la recherche par instance, la lecture complète par écriture et le retour aux lignes effectivement citées. Rendre les refus antérieurs indissociables de la consultation.

## H25 · Témoin des écritures

[Mesures et protocole](h25-livraison.md). Contrat ecf64bb. Les 8 020 écritures renvoient à 6 456 lignes distinctes. Conserver les premiers motifs de refus H21 de 405 processus. Le parcours du client reste à vérifier.

## H25 · Lecteur progressif et préparation locale

[Mesures et protocole](h25-livraison.md). Témoin ee9c961. 144 tests ciblés réussis. Le parcours des 2 328 écritures CV32E40P a retrouvé les opérateurs. Mesure CVA6, rejeux transversaux et suite complète en cours. Les chiffres définitifs et le certificat restent à vérifier.

## H25 · Bilan de livraison

[Mesures et protocole](h25-livraison.md). Code fcd160f. Les 8 020 écritures sont vérifiées après pagination et 1 152 exigent une suite. Les 405 refus de processus H21 restent visibles. Six préparations contrôlées et quatre rejeux A et B identiques. 144 tests ciblés et 5 232 tests complets réussis. CI et certifications sur les PR.

## H24 · Contrat de lecture autonome

[Mesures et protocole](h24-autonomie.md). Départ #567 a0ea87b certifiée. Séparer lecture sans RTL et relecture explicite. Figer les réponses par clé avant le lecteur. Aucun lancement LLM.

## H24 · Références physiques

[Mesures et protocole](h24-autonomie.md). Contrat 4db14fc. Les clés et champs des 521 820 tokens ont été vérifiés contre les empreintes des archives. Tester les deux modes autonomes avant de mesurer le recours au RTL.

## H24 · Lecture lexicale isolée

[Mesures et protocole](h24-autonomie.md). Témoin 39e493c. Les 521 820 textes sont exacts aux positions attendues. Garder les 836 écarts de sorte, les 1 572 abstentions et 501 266 coordonnées incomplètes. Le retour explicite aux sources récupère les champs et octets restants. 69 tests ciblés réussis. Certification sur #568 après CI. Suite, relations et contextes.

## H24 · Contrat de lecture des relations

[Mesures et protocole](h24-autonomie.md). Base #568 361bd8c. Vérifier les chemins et alternatives, les déclarations parentes et expansions, les refus et champs de conversion. Isoler la lecture de H23 des compléments historiques.

## H24 · Références des relations

[Mesures et protocole](h24-autonomie.md). Contrat 53f674c. Nouvelles élaborations, empreintes des chemins H23 inchangées, 4 512 déclarations englobantes distinctes et 15 290 expansions de tokens. Tester le lecteur séparé sur les deux configurations.

## H24 · Résultats relationnels

[Mesures et protocole](h24-autonomie.md). Référence fd6ae44. Les chemins des 8 020 écritures et les 4 512 déclarations englobantes concordent. Les seuls compléments H23 restituent explicitement 439 des 874 refus ou non-résolutions. Le registre H22 restitue les 874. Conserver cette différence pour H25. 91 tests ciblés réussis. CI et certification sur #569.

## H24 · Contrat de la variante lexicale

[Mesures et protocole](h24-autonomie.md). Après #569 706d4c0. Comparer à A une relecture des catégories par le texte, un index des longueurs de ligne puis les deux ensemble. Le témoin reste celui de 39e493c. Expérience supplémentaire sur les configurations de développement.

## H24 · Premier essai de restitution des coordonnées

[Mesures et protocole](h24-autonomie.md). Contrat eca1088. 112 tests ciblés réussis. L’essai combiné en mémoire retrouve les champs des deux cœurs. Une frontière déplacée à taille constante peut échapper aux contrôles internes. Geler les deux empreintes et rejouer sur des index persistés.

## H24 · Résultats de la variante isolée

[Mesures et protocole](h24-autonomie.md). Après b42c12d. Les 521 820 tokens ont les cinq champs vérifiés avec les longueurs de ligne et la règle lexicale. Index de 287 333 octets. Les trois JSON complets représentent 86 362 563 octets. Aucune extrapolation à la norme ou aux gains LLM. 113 tests ciblés et 5 201 tests complets réussis. Suite H25 après contrôle des certificats.

## H22 · Contrat de localisation

[Mesures et protocole](h22-h23.md). Départ #563 e55d5ba certifiée. Figer les trois sorties H21 par configuration et rapprocher les clés par champ. Examiner aussi les positions sans témoin et les sortes hors famille. Préparer les oracles H23 avant toute récupération.

## H22 · Différence de référence

[Mesures et protocole](h22-h23.md). Après 334c0be, contrôle sur les six sorties H21. Les 46 refus de #401 ont déjà une transcription exacte dans written. Vérifier la jonction, les autres familles et la présence réelle des champs.

## H22 · Registre par occurrence

[Mesures et protocole](h22-h23.md). Référence f33f673. Les 296 300 clés des deux configurations sont reliées à 19 vues, 257 517 autres visites restent hors taxonomie. 27 tests H21–H22 réussis. H23 doit restituer les opérandes, les contrôles et les sorties de boucle sans crédit d’exécution.

## H23 · Contrat combinatoire

[Mesures et protocole](h22-h23.md). Base #564 6b96059. Figer les chemins, opérateurs, assertions et sorties de boucle avant de produire un instantané consultable. Ne pas modifier le compilateur H20 ni les refus #401.

## H23 · Témoin ascendant

[Mesures et protocole](h22-h23.md). Contrat e61d047. 8 020 écritures combinatoires, 240 assertions immédiates et cinq break recensés avant descente. Les effectifs des actions et des chemins partiels sont distincts.

## H23 · Écritures combinatoires

[Mesures et protocole](h22-h23.md). Témoin 0b0ee24. Tous les chemins des 8 020 écritures concordent dans la nouvelle vue, dont les 476 clés H22. 97 tests ciblés réussis et 6 mutations rejetées. Les 3 écarts stricts et les refus historiques sont conservés. Étendre maintenant la cartographie du langage.

## H23 · Contrat SystemVerilog

[Mesures et protocole](h22-h23.md). Base #565 aa7054c. Conserver les arbres de syntaxe partagés et qualifier les liens par occurrence, y compris les sortes hors famille. Préserver les absences de lien, les expansions et les variantes hors configuration.

## H23 · Témoin de syntaxe

[Mesures et protocole](h22-h23.md). Contrat 4db594a. Visiteurs de référence figés sur les arbres des deux configurations avant indexation. Observer 113 et 200 sortes de syntaxe ne mesure pas la part du langage prise en charge.

## H23 · Première projection syntaxique

[Mesures et protocole](h22-h23.md). Témoin b7b868f. Deux observateurs facultatifs sans changement du recensement. Vérifier les bornes de chacun des 428 994 sous-arbres par une seconde mesure. Classer à part les noms générés et les éléments sans syntaxe.

## H23 · Liens et témoins complémentaires

[Mesures et protocole](h22-h23.md). Après 49c4552, 428 994 sous-arbres et les deux populations vérifiés. 103 tests ciblés et 5 126 tests complets réussis après distinction des processus et assertions. Examiner les 51 cas sans lien ni reçu et les références nommées.

## H23 · Témoin des identités élaborées

[Mesures et protocole](h22-h23.md). Sur 0c89e1f, visite indépendante depuis les tops. Deux instances racines, 25 opérations, 22 variables et deux appels sans lien direct. Garder séparées les 43 510 références NamedValue sans syntaxe propre.

## H23 · Bilan de conservation SystemVerilog

[Mesures et protocole](h22-h23.md). Témoin 3ee7720. [Rapport par famille](h23-systemverilog.md). 428 994 sous-arbres et 43 510 références supplémentaires contrôlés. Les 51 cas restants des familles ont une identité élaborée, refus préservés. 106 tests ciblés et 5 129 tests locaux complets réussis. H24 doit éprouver un lecteur indépendant sans le RTL. Certifications sur les PR #564 à #566 après CI. Aucune fusion.

## H23 · Contrat sur les positions physiques

[Mesures et protocole](h22-h23.md). Après #566 8f90eb8. Examiner les 20 554 positions de code 00 avec un témoin séparé des directives et des adresses physiques. Conserver les statuts H22 et les inconnues.

## H23 · Témoin de prétraitement

[Mesures et protocole](h22-h23.md). Contrat f768fa3. À partir du RTL et du masque H21, le témoin localise les 20 554 positions. Confronter les champs à H22, H23b et à un autre parcours du prétraitement. Aucun crédit de conservation autonome.

## H23 · Directives dans les expansions

[Mesures et protocole](h22-h23.md). Après 2a7e7f8, les témoins physiques concordent. Les 44 visites de directives sans plage physique directe sur CVA6 ont deux origines et 22 appels. Les identifier séparément sans créer de sites physiques.

## H23 · Bilan des positions physiques

[Mesures et protocole](h22-h23.md). Témoin 2a7e7f8 et complément 25fb683. Les 20 554 tokens sans correspondance H22 ont un texte brut et une plage englobante contrôlés. Les 44 visites indirectes sont séparées. 119 tests ciblés et 5 144 tests locaux complets réussis. Voir le [rapport par famille](h23-systemverilog.md). H24 doit éprouver la reconstruction sans sources. CI et certification sur #567, sans fusion.

## H21 · Contrat et feuille de route

[Audit de conservation et reprise](h21-conservation.md). Après #560 b6d081e. Priorité à la conservation sur les deux configurations avant tout nouvel enrichissement. O8-J et O9 différés. Prochain contrôle, populations physiques et élaborées indépendantes.

## H21 · Références

[Audit de conservation et reprise](h21-conservation.md). Contrat 8aae7db. Parcours des deux tops, 23 145 et 273 155 visites des familles retenues. Les multiplicités concordent. Vérifier les champs et la localisation au prochain jalon.

## H21 · Inventaire et témoins physiques

[Audit de conservation et reprise](h21-conservation.md). Référence 7c20c6d. Deux relectures physiques et élaborations locales. 27 et 29 familles réconciliées. Les 27 732 et 298 240 positions sans ces témoins ne sont pas des omissions prouvées. 24 tests ciblés réussis. Suite, vérifier le contenu #401 et les processus.

## H21 · Contrat de livraison

[Audit de conservation et reprise](h21-conservation.md). Après #561 6cfc94a. Comparer tous les champs visés de #401 aux deux élaborations. Distinguer les tokens du bloc de ceux présents dans les seules écritures. Séparer les trois divergences physiques et le décompte des règles.

## H21 · Origine des trois écarts

[Audit de conservation et reprise](h21-conservation.md). Contrat 2424ca7. Première inspection des fiches de #401 réussie. Écarts stricts localisés sur des littéraux. Vérifier séparément la conservation des octets couverts, sans reclasser les blocs.

## H21 · Contenu et processus

[Audit de conservation et reprise](h21-conservation.md). Sur #561 6cfc94a, contrôle des 36 246 fiches de #401 et des 1 289 processus, dont 428 combinatoires. Les trois divergences strictes se limitent au découpage des octets couverts. 52 tests ciblés réussis. Contrôler maintenant la récupération des gardes sur demande.

## H21 · Référence des contrôles

[Audit de conservation et reprise](h21-conservation.md). Sur #562 9cb2eef. Étendre le contre-parcours H19 aux 404 instances CVA6. Les 5 646 écritures physiques des always_comb sont retrouvées par ascendance. Vérifier la restitution des en-têtes et garder les 298 ascendances non résolues de la configuration entière.

## H21 · Bilan de conservation

[Audit de conservation et reprise](h21-conservation.md). Après #562 9cb2eef, référence 2d6790a. Contrôles sur demande vérifiés pour toutes les écritures de 66/66 et 303/362 blocs combinatoires. 59 occurrences RV64 à 27 origines restent incomplètes. Suite locale 5 101 réussis, aucun ignoré avec Verilator 5.040 après quatre échecs XML en 5.055. H22 doit localiser les lacunes par champ, sans note globale. Certificats sur les PR #561–563. Aucune fusion automatique.

## H20 · Inventaire

[Rapport et reprise](h20-processus.md). Départ #557, 19d93d9. Les 176 processus et 80 always_comb ont été figés avant mesure. Prochain contrôle, classer chaque tentative sans retirer les refus.

## H20 · Mesure

[Rapport et reprise](h20-processus.md). Oracle 62697da. H19 compile 5/80 processus combinatoires. 49 des 75 refus rencontrent d'abord un case. Deux audits natifs et 49 tests ciblés réussis. Priorité aux multiplexeurs à bras vérifiables.

## H20 · Oracles de transfert

[Rapport et reprise](h20-processus.md). À partir de d5a462c, quatorze tables manuelles et un circuit à boucles imbriquées figés avant compilation.

## H20 · Extension

[Rapport et reprise](h20-processus.md). Oracles 51df950. Compilation 20/80, 15 admissions CPU avec SAT locale dont une référence rétrospective. Transfert synthétique séparé. 62 tests ciblés, 16 contre-exemples rejoués. Suite, comparaison hors développement.

## H20 · Contrat de transfert

[Rapport et reprise](h20-processus.md). Gel de 401 autres instances CVA6, huit circuits publics appariés et oracle indépendant avant comparaison A/B/R. Réserve intacte.

## H20 · Résultats intermédiaires

[Rapport et reprise](h20-processus.md). Trois candidats sur 348 dans le transfert. Le pilote public donne huit refus initiaux puis six équations et deux replis avec FixedRead. R reste plus cher que B. Suite, diagnostic rétrospectif sur les trois candidats réels.

## H20 · Comparaison A/B/R

[Rapport et reprise](h20-processus.md). Gel 5687a2e, pilote f6376bd. 24 requêtes synthétiques et 9 sur CVA6, hors ligne. Trois confrontations SAT locales rétrospectives sur CVA6, trois mutants rejoués. R coûte 571 tokens contre 499 pour B. Suite locale 5 078 réussis, 10 ignorés. O8-H reste ouvert, O9 différé.

## H19 · Oracle des chemins

[H19](h19-controle.md). Base [#554 certifiée](https://github.com/Antoine310/scientist_parseur/pull/554#issuecomment-7867669747),
6e60eb8. Remontée syntaxique et relevé manuel effectués. Prochain contrôle,
comparer les 4 174 chemins physiques à une descente par appartenance dans
l’arbre élaboré. Aucun appel de modèle.

## H19 · Chemins réconciliés

[H19](h19-controle.md). Oracle 3bd2200. Les deux parcours ont donné les mêmes chemins
sur CVA6 et CV32E40P. Le cas du défaut intermédiaire a révélé une différence
entre ordre du texte et du parcours. Test corrigé, 22 tests ciblés réussis.
Suite, vérifier le texte des en-têtes et le coût de restitution. Voir le
certificat de la PR pour la CI et les archives après validation.

## H19 · Contrat de restitution

[H19](h19-controle.md). Départ de #555, 334ce6f, validation distante en cours. Les
13 bornes nominales et les témoins de contenu sont fixés avant le rendu.

## H19 · Restitution à la demande

[H19](h19-controle.md). Base #555, 334ce6f. Les 13 bornes concordent. Les trois case
d'abord discontinus et le refus de += sont documentés. Les deux audits
natifs et 62 tests ciblés réussissent. Suite, qualifier les priorités sous
hypothèses locales. Certificat et CI sur la PR après contrôle.

## H19 · Priorité locale, contrat

[H19](h19-controle.md). Base #556, 3de0df0. Témoins, mutants attendus et domaines
de validation fixés avant le compilateur. Les validations des parents
sont suivies séparément.

## H19 · Confrontation aux oracles

[H19](h19-controle.md). Plan 3988627. 11 520 vecteurs positifs, quatre contre-exemples
rejoués et 78 tests ciblés. Suite locale 5 035 réussites et 10 ignorés.
Le contrôle des montages est local, sans conclusion globale ni essai LLM.

## H19 · Règles à la demande

[H19](h19-controle.md). Départ de #554, [#555 certifiée](https://github.com/Antoine310/scientist_parseur/pull/555#issuecomment-7868224693),
#556 3de0df0 et compilation ddeb710. Les 4 montages concordent avec les
oracles et les 4 mutants divergent aussi en simulation. Reçu, commandes
et limites dans le rapport. 89 tests ciblés, suite locale 5 046 réussites,
10 ignorés. Certificats et CI des branches sur leurs PR après validation.
Prochain travail proposé, dénominateur indépendant des processus et
refus, puis mesure de bout en bout sans toucher à la réserve ni relancer H18.

## H18 · Les 16 appels sont terminés, aucune relance

Parent [#553 certifiée](https://github.com/Antoine310/scientist_parseur/pull/553#issuecomment-7866000573).
[Plan H18](h18-cva6.md) figé dans eddcedd avant envoi.
[Réponses, citations et mesures](../benchmarks/h18/results.json).
Terra 6.1 medium, 313 312 entrées, 5 507 sorties dont 3 758 de raisonnement.
Coût au tarif standard de 0,340847 USD sur les 0,60 autorisés. Registres
privés réconciliés. Le solde ne vaut pas autorisation de nouveaux appels.
A et B 4/4, G 0/4, H 3/4. B le moins cher. Aucune conclusion générale,
aucune extension à la réserve ni à O8-J. Recalcul public hors ligne
avec `python -m scripts.h18_score`.

Mesures 88753e2. Verrou des dépendances conforme, 121 tests ciblés,
5 004 réussis et 10 ignorés sur la suite locale. Comparaison des
registres et reconstruction des 16 messages effectuées hors ligne.
Voir la PR H18 pour la CI et le certificat après vérification.
Suite proposée dans le [backlog](rtlprep-backlog.md), vérifier les
gardes et les boucles absentes avant de relancer une comparaison.

## Après H17 · Lot 8, aiguillage reporté

Parent [#552 certifiée](https://github.com/Antoine310/scientist_parseur/pull/552#issuecomment-7865449951),
`b0876acdf95b1d7c563f31958fe9704e76e84f7b`.
[Plan 1b8a2fe, calcul 93c9cfb et résultats](lot8-aiguillage.md).
Le retour idéal à la meilleure vue par question n'économiserait aucune
entrée sur le lot 7, 0,64 % sur H17 numéroté avec récepteur et aucun coût
API additionnel sur les trois vues H12 à succès conjoint égal. Conserver
la sensibilité aux numéros et les neuf échecs de C. Aucune inférence
nouvelle, aucune dépense, aucune modification du moteur ou de la réserve.

[Exemple public](representations-rtlprep.md). Icarus et Verilator
concordent avec le modèle arithmétique. Deux variantes de même index
et graphe projeté, 8 064 transitions distinctes sur 32 768. L'opérateur
reste dans le RTL et le rapport d'expressions. Relecture de la sauvegarde
et contre-calcul des volumes conformes. Verrou conforme, 87 tests ciblés
réussis, suite 4 989 réussis et 10 ignorés. Consulter le certificat de
la PR pour la CI publique et ses archives.

**Reprise.** Revenir à O8-H et aux prérequis du lot 7. Sécuriser la copie
privée hors de l'hôte, revue indépendante des oracles, tâche longue et
confinement. Geler budgets, tarifs et modèles avant autorisation. O8-J
reste à exécuter. Ne pas traiter les marges comme des scores de raisonnement.
O9-A à reprendre sur résultats appariés avant tout choix adaptatif.

## Historique après H17 · Lot 7, réserve scellée

Parent [#551 certifiée](https://github.com/Antoine310/scientist_parseur/pull/551#issuecomment-7862901067),
`36a719dccac5fe38a0e2230a82c270831d4f6dd5`.
[Contrat, reçu et contrôles](lot7-reserve.md). Entrées engagées en
b0496e9 avant simulation. Les 24 configurations et 72 questions sont
scellées hors Git. 116 480 fronts par simulateur, 16 équivalences bornées,
16 mutants réfutés. Reçu 55c96c9, livraison fc16133.
Rejeu natif de la sauvegarde conforme. Les 216 messages donnent 54 162,
138 666 et 223 230 tokens par bras sur un passage. Compteur initial
corrigé et contre-calculé. Aucun appel de modèle, aucune dépense.
Verrou conforme, tests lots 5–7 64 réussis, suite 4 966 réussis et 10
ignorés. CI et audit public à consulter au certificat de la PR, distincts
du contrôle privé. Aucun changement de main.

Prochaine étape, sécuriser la copie privée hors de l'hôte Cloud,
faire revoir les oracles et la portée des tâches, établir l'isolation
effective puis geler modèles, limites, coûts et autorisation. Ne jamais
déposer les sources réservées ou les corrigés sur GitHub. Campagne
applicative bloquée. Lot 8 conditionné à O8-J.

## Historique après H17 · Lot 6

Parent [#550 certifiée avant fusion](https://github.com/Antoine310/scientist_parseur/pull/550#issuecomment-7859051265),
`ca87ba531d6d8dd0e574312e1ce7f113913dc1a3`.
[Plan af7551e avant mesure, rapport et rejeu](lot6-protocole.md).
108 requêtes de développement. Les colonnes restent 106,23 % plus
coûteuses que le RTL numéroté en cumul, malgré une baisse de 16,90 %
face au JSON enrichi. Aucun gain de lignes face à la syntaxe active.
784 appels par interface concordent. Deux preuves SAT binaires locales,
deux mutants réfutés. Premier démarrage MCP sans pyslang corrigé par
préparation syntaxique hors serveur. Deux rejeux identiques hors temps.
87 tests ciblés réussis, suite locale 4 942 réussis et 10 ignorés.
Aucun modèle ni dépense. Certification à vérifier sur la PR. Ne pas
fusionner automatiquement. Au lot 7, préparer les 12 familles prévues
et les oracles avant adaptation. Ni réserve nouvelle ni campagne autorisée.

## Historique après H17 · Lot 5

Parent [#549 certifiée avant fusion](https://github.com/Antoine310/scientist_parseur/pull/549#issuecomment-7858573978),
`797a0f627254d5f545b50cbfc355cb5ad698d79b`.
[Protocole, résultats, empreintes et rejeu](lot5-recherche.md).
Sur 64 ports CVA6 et 44 CV32E40P, syntaxe active et relations à égalité.
66 liens vers les 39 références H16. Préserver les 31 exclusions côté
parent et le refus OBI ligne 201. Deux réélaborations, contre-calcul
et simulations locales Icarus, dont huit combinaisons CVXIF et 96
observations OBI. 76 tests ciblés réussis, suite locale 4 920 réussis
et 10 ignorés. Ni inférence, ni fusion, ni modification du RTL ou de la CI.
Certification à vérifier sur la PR. Prochain contrôle, isoler le coût et
l'apport des étapes à témoins et budgets gelés avant toute expérience LLM.

## Historique après H17 · Lot 4

Parent [#548 certifiée avant fusion](https://github.com/Antoine310/scientist_parseur/pull/548#issuecomment-7858056206),
`0c986e73ed172ff5dd2a4ec35e2cf78222e0fa9e`.
[Contrats, corrections, coûts et rejeu](lot4-temporalite.md). H ajoute la
priorité combinatoire O536–547 et les transitions de 13 cibles CV32E40P
à G. Deux contrôles SAT locaux, deux mutants réfutés, 8 192 vecteurs et
4 100 fronts simulés. H coûte +1,00 % sur les douze entrées CVA6 et
+0,39 % sur le corps CV32E40P face à G. 51 tests ciblés réussis, suite
locale 4 902 réussis et 10 ignorés. Aucun appel de modèle, aucun changement
de RTL, de CI ou d'oracle historique. Certification sur la PR. Reprendre
par la recherche hiérarchique et ses témoins à périmètre commun.

## Historique après H17 · Lot 3

Parent [#547 certifiée avant fusion](https://github.com/Antoine310/scientist_parseur/pull/547#issuecomment-7857518662),
`8869005817818043edc758fa85cff4a2ee65ecb3`.
[Vue G, rejeu, empreintes et écarts corrigés](lot3-hybride.md). Les deux
élaborations sont réconciliées. Les 465 et 4 169 nœuds ont chacun une
catégorie. CVA6, 267 720 tokens d'entrée locaux sur douze messages, 36/36
intersections de lignes. CV32E40P, surcoût de 17,56 % face au RTL numéroté.
Aucune mesure de réponse G. 53 tests ciblés réussis. Suite locale 4 879
réussis et 10 ignorés. Aucun changement de RTL, d'oracle ou de CI.
Certification sur la PR. Suite, vérifier O543–544 et les 15 écritures de
décision CV32E40P, sans assimiler présence de texte et sémantique qualifiée.

## Historique après H17 · Lot 2

Parent [#546 certifiée avant fusion](https://github.com/Antoine310/scientist_parseur/pull/546#issuecomment-7856765715),
`981194c1a49c5853b955c5ca1f9a981b74df63c2`.
[Trace, témoins et rejeu](lot2-trace-h16.md). Réélaboration CVA6 RV64
et contrôle des huit archives, puis des douze messages publics et privés.
Aucun écart. La jointure aux ports laisse de côté 236 des 374 sites physiques,
dont O544. 86 adaptateurs et cinq refus du corps à conserver séparément.
41 tests ciblés réussis. Suite locale 4 855 réussis, 10 ignorés.
Aucune inférence ni modification du RTL ou des oracles. CI et certification
sur la PR. Prochain contrôle, vue hybride à fichiers identiques avec
préservation des statuts et coût comparé au RTL numéroté et sans numéros.

## Historique après H17 · Lot 1

Parent [#545 certifiée avant fusion](https://github.com/Antoine310/scientist_parseur/pull/545#issuecomment-7856218279),
`358fe2ca17dfb4a38c245ca36291041ad81383d5`.
[Inventaire et rejeu](lot1-acquis.md) sur quatre fichiers scellés.
2 310 affectations partagées sur CV32E40P et 3 582 sur CVA6 RV64.
Conserver séparément les références de ports. Aucun contrôle fonctionnel
supplémentaire des gardes. Premier test de liens en échec sur une URL externe
traitée comme fichier, corrigé. 12 tests ciblés réussis, suite locale
4 844 réussis et 10 ignorés. Aucun rejeu EDA local ni appel de modèle.
CI et certification à consulter sur la PR. Au lot 2, suivre les 374 sites
physiques H16, isoler les 91 refus et vérifier notamment O544.

## Historique après H17 · Préparation du lot 1

Base [#544 certifiée avant fusion](https://github.com/Antoine310/scientist_parseur/pull/544#issuecomment-7855301572),
`05a7ca0df96c203f2ac8cebb03f8dd2fb2a57b72`. Mise à jour documentaire.
[Huit lots avec réglages Codex](roadmap-objectifs-8-9.md#huit-lots-après-h17)
et [rejeu local du rapprochement #401–H16](apres-h17-affectations.md).
Les 236 affectations supplémentaires donnent 215 lignes distinctes. En
complétant F, on retrouve 36/36 repères pour 252 756 tokens d'entrée,
sans mesure de qualité des réponses. 26 tests locaux H13 à H17 réussis.
Aucun appel de modèle. RTL et oracles inchangés. CI et certification
à suivre sur la PR.

Commencer au niveau **Moyen** par l'inventaire des rapports et de leurs
contrats. Consigner ce qui est extrait, accessible et effectivement livré.
Les lots restent à exécuter. Ne pas prendre le calcul exploratoire pour
une certification de fidélité ni pour une autorisation de dépense.

## H17 — Réexaminer H11 à fichiers identiques sans filtrage des faits
Parent #543, c6859ddac88fd041f0a6c3de33dfe4ed29495f6b. Analyse exploratoire.
Sur les 12 entrées locales, réduction de 28,26 % sur les fichiers H11,
23,66 % en ajoutant les récepteurs. Dans ce dernier périmètre, 96,60 %
des économies viennent de quatre cas CSR. Les huit autres perdent face
au RTL sans numérotation sur les corps seuls. Repères H11 retrouvés 36/36
dans chaque périmètre, sans prédiction des valeurs ni score de modèle.
24 tests ciblés, suite locale 4832 réussis et 10 ignorés, plan reproduit.
Pas de nouvelle simulation EDA locale, d'inférence, de dépense API ni de fusion.
[Rapport](h17-cva6.md)

## H16 — Évaluer Terra sur les tables CVA6 réversibles de H15
Parent #542, 381a60ad9790c7c0e15a9df49e4d138a3e8d3588.
12 appels F terminés, 0,244318 USD estimés. A–D historiques inchangés.
219 718 tokens contre 292 060 sur A. 19/36 faits, 2/12 réponses complètes
et citées. 17 omissions dont 10 sans intersection directe. Aucune attribution
causale à la compression. Reprendre les écritures absentes avant de généraliser.
22 tests ciblés, suite locale 4828 réussis et 10 ignorés, reçus privés vérifiés.
Pas de nouvelle simulation EDA locale ni fusion. Notation non indépendante.
[Rapport](h16-cva6.md)

## H15 — Compacter sans perte le rapport CVA6 des trois fichiers et comparer au RTL brut
Parent #541, 005715034cf41d49a2102a7bd3ddd1a4b28e81ca.
A 289 440, E 525 348, F 213 360 tokens sur 12 entrées cl100k_base.
−26,29 % face au RTL numéroté. Rapport H14 reconstruit octet pour octet.
Mêmes 26/36 intersections de citations. Aucune conclusion de qualité LLM.
19 tests ciblés, suite locale 4825 réussis et 10 ignorés, manifeste reproduit.
Ni EDA, ni appel payant, ni fusion. Comparaison des réponses à prévoir sous budget.
[Rapport](h15-cva6.md)

## H14 — Comparer le JSON natif sans filtre au RTL complet des trois fichiers CVA6
[Contrôle hors ligne](h14-cva6.md) sur #540, parent 376cffe9ac49f12565d82a33490025695351c4f3.
Entrées cl100k_base A 289 440, E 525 348 (+81,50 %). 26/36 intersections
directes avec le barème. 8 tests ciblés réussis, deux manifestes reproduits.
Pas d'exécution EDA, de génération, de dépense ni de fusion.
Prochaine étape, mesurer la redondance à contenu constant.

## #540 · H13 — Publier 48 explications et noter les 144 faits sur CVA6

Parent d06f9e8768145a61e870ee4dfddb90be61b98758.
Voir docs/h13-cva6.md et benchmarks/h13/results.json. Terra, 0,597043 USD
estimés pilote compris. Sur 12 questions, A et B 12, C 1, D 11 réponses
complètes et citées. Q4 et Q8 à 5/5 pour A, B et D. D réduit le coût API
de 3,27 % face à B sur la série, avec une omission et un cas ambigu.
Notation du contenu par un seul assistant, citations et coûts contre-vérifiés.
4 tests ciblés, 4810 réussis et 10 ignorés localement. Registres privés h13.
Aucun renvoi. Double notation et découverte du périmètre restent ouvertes.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #539 · H13 — Contrôler les explications par simulation locale et table de vérité

Parent 53916f722c0f3bf4348b239ac9b093aeb3a1b598.
Trois tests réussis après correction du rejet XNOR. Verilator 5.040 conforme sur le banc et le mutant local. Collecte en cours, ne pas répéter le pilote.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #538 · H13 — Figer quatre contextes et auditer les citations disponibles

Parent a4f6b1d5720c43c796aad8cc97fdbac136e640b8.
2 tests réussis, 48 messages distincts. A, B, D couvrent 36 critères sur 36, C 19 sur 36. Aucun score modèle à ce jalon.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #537 · H13 — Préenregistrer les neuf familles et les explications du scoreboard

Parent 50a11ac50627c165d49acf284d3d08f5d637461d.
12 questions et 36 critères physiques lus sur le RTL officiel. Validation documentaire git diff --check. Aucun appel. Suite, mesurer chaque contexte.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #536 · H12 — Comparer quatre vues sur les priorités multicycles de CVA6

Parent 1d7bfecd0002af906adf65862993951583bc9fa3.
Bilan docs/h12-cva6.md, 48 reçus uniques, 0,627946 USD pilote compris.
Sur les douze cas publics, A, B et D 12/12, C 3/12. D face au ciblage par
processus B économise 28,73 % des tokens et 24,55 % du coût d'inférence.
Pas de gain de score face à A ou B. Pas de preuve de généralisation.
5 tests ciblés, 4806 passés et 10 ignorés localement. Double calcul des
scores et des usages. Registres privés h12, ne pas renvoyer les appels.
Suite suggérée, sortir du chemin contrôleur–frontend et comptabiliser la
préparation des rapports. Les réserves H10 et les cas H11–12 sont consommés.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #535 · H12 — Vérifier les lignes livrées et rejouer le pilote Terra hors ligne

Parent 8e87ddd85f64ee0e9baad585dff691ccfd4825d0.
4 tests passés, contrôle de 48 empreintes. Pilote 4/4 pour 0,049986 USD, compris dans la campagne. Correction de la lecture locale sans nouvel appel. Suite, bilan.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #534 · H12 — Renforcer le ciblage par processus et geler les quatre vues

Parent 70d3eddfeeed8d929b2be730976825e43f03d413.
3 tests réussis, 48 messages distincts et 192 références présentes. Complément frontend lexical commun. Suite, campagne Terra avec réservation par appel.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #533 · H12 — Figer douze traces CVA6 et vérifier les oracles par simulation

Parent a5093defd82d7762dcee1e488abe805c9ddd2a20.
Voir docs/h12-cva6.md. 2 tests et 336 valeurs simulées conformes, contrôleur officiel et extraits frontend. Pas de preuve CPU. Suite, messages et comptage.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #532 · H11 — Comparer les coûts et les scores sur CVA6 et simuler le contrôleur

Parent 0dfa0af9911fb0e625056945c30a479f9fff3547.
Bilan dans docs/h11-cva6.md. 48 reçus uniques, 0,600289 USD pilote compris.
A fichiers 12/12, B ciblé 9/12, C compact 10/12, D enrichi 11/12.
D face à B économise 36,28 % des tokens, gagne trois cas et perd le CSR.
Cinq abstentions, aucune troncature. Pas de généralisation à une question
libre ou un processeur entier. Registres privés h11 à conserver, aucun renvoi.
Double calcul local, Verilator 5.040 sur le contrôleur (deux cas avec force,
quatre avertissements documentés), 5 tests ciblés, 4801 réussis et 10 ignorés.
Suite proposée, mesurer la recherche des gardes par le concurrent lexical
sur de nouvelles familles. Ne pas réutiliser H11 comme réserve indépendante.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #531 · H11 — Pilote réel Terra et validation des reçus hors ligne

Parent 67e66b799fdfa711650bfca2eb2d984cc2569ff8.
4/4 conjoints. 0,038835 USD. 15 tests locaux réussis. Suite, campagne inchangée, ne jamais répéter le pilote.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #530 · H11 — Figer les 48 messages et mesurer la conservation des ancres

Parent e5fb293eed73e22a5c55b1dd4c29e79b31fb7d8d.
Quatre tests réussis, 144/144 présences, 48 empreintes. Conditions non nécessairement complètes. Aucun appel. Suite, pilote Terra.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #529 · H11 — Relier les deux ports par symbole et livrer les gardes disponibles

Parent b0cb73006a9c5ce3ac5ae75c8c43951460f99167.
Trois tests réussis. 12 traversées résolues, 3 à 11 lignes en C et 3 à 20 en D. Aucun appel. Suite, contrôle des messages.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #528 · H11 — Retrouver automatiquement fichiers et extraits lexicaux

Parent c69f5d519876baaae3a087a96b12ca4d73e4aec1.
Deux tests réussis, manifeste épinglé, deux ou trois fichiers découverts par cas. Aucun appel. Suite, moteur.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #527 · H11 — Figer douze scénarios et les corrigés physiques CVA6

Parent 564f439d8bf52596fc6971c0f384d55e281d9efc.
36 positions vérifiées sur les sources, 1 test de notation réussi. Cas publics, hors atteignabilité. Suite, ciblage lexical.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #526 · H11 — Figer le protocole CVA6 par signal

Parent f781bebe13175c4e8780901845777c89b1d42353.
Voir docs/h11-cva6.md. Douze cas, quatre vues. Contrôle documentaire git diff --check. Aucun appel. Suite, oracles.

CI et audit à suivre dans le certificat GitHub. Sans fusion.

## #525 · O8-H10 — Comparaison sur les réserves 7E et H

Base #524 77cc9455313665c60ba4b6e3babe89519a43973e.
[Résultats et protocole](./objectif-8-reserve.md#h10--mesure-appariée-du-18-décembre-2026).
768 générations et deux sondes, 1,192207 USD estimés. Registres privés
dans le dossier h10 du volume de travail, à conserver. Ne pas relancer.
576 traces déterminées correctes, 192 erreurs de format conservées.

Aucun gain de coût sur ces cas courts. Contrôle croisé local des usages
et des scores. Validation locale, 78 tests ciblés puis 4 796 réussis et 10 ignorés. CI publique limitée aux tests hors ligne. Aucune fusion.

Suite proposée — Préenregistrer un schéma sans ambiguïté et de nouveaux
cas multimodules où le ciblage diffère réellement du RTL brut. Garder les
deux réserves consommées hors des futures évaluations indépendantes.

## #524 · O8-H9 — Tester le registre et les plafonds avec un transport fictif

Base #523 783983dcff31e0dad3fd49dcad36b57f87566688. 768 requêtes simulées sur les deux réserves. Arrêt et reprise des registres, refus des entrées hors plafond et des réservations incertaines. Aucun appel de modèle. Contrôle public de présence de clé réussi sur GitHub, accès local indisponible.

Validation locale, actionlint et pytest (4789 passed, 10 skipped in 22.84s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Valider le comptage et les modèles depuis un environnement privé avant toute génération.


## #523 · O8-H8 — Répéter le plan isolé et tester les refus budgétaires

Base #522 d65de9eb35bdff210f4c1af86bce1e56649803d2. 384 messages reçus par des processus locaux distincts. Maximum 1 241 tokens avec marge conventionnelle. Trois dépassements synthétiques refusés. Le plafond commun de 4 USD est fictif, sans autorisation ni garantie de prix. Aucun résultat de modèle.

Validation locale, actionlint et pytest (4785 passed, 10 skipped in 22.94s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Vérifier disponibilité, tarifs, comptage fournisseur, registre de dépense et autorisation avant lancement.


## #522 · O8-H7 — Mesurer les coûts des conditions et isoler les doublons

Base #521 662613c6cd9f4d75a342a9eb3d16b10008d0c3e5. 64 égalités R1 et R0 à question identique. 384 contenus distincts, 298 512 tokens avant enveloppe. 3,918384 USD hypothétiques pour un passage Sol et Terra à 512 tokens de sortie, tarifs historiques sans taxes. Aucun devis fournisseur.

Validation locale, actionlint et pytest (4784 passed, 10 skipped in 18.13s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Répéter hors ligne les émissions, la notation et les refus de plafond.


## #521 · O8-H6 — Préparer sept conditions sur la réserve sans exposer les corrigés

Base #520 2c4166ec02c957af9fd168ca71082b8dd6f8d2ed. 448 messages hors ligne sur 64 questions. Aucun refus de construction ni ligne de support manquante. Les quatre vues structurées conservent les lignes et les mêmes métadonnées. Présence des citations requises, sans validation de la réponse du modèle.

Validation locale, actionlint et pytest (4782 passed, 10 skipped in 20.67s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Mesurer construction, rendu et tokens. Chiffrer les scénarios sans appel.


## #520 · O8-H5 — Isoler les messages et rejouer le barème à blanc

Base #519 19576dd91b1b196b01e478711520d57a7f87d8b3. 64 messages RTL brut distincts, 64 corrigés reconnus et 128 contrôles de réponses absentes ou invalides. Rejeu local après restauration de la sauvegarde privée H. Aucun score modèle. Aucun cas privé dans les archives Actions.

Validation locale, actionlint et pytest (4779 passed, 10 skipped in 19.01s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Geler les bras, les coûts, les modèles et les conditions d’isolation avant toute inférence.


## #519 · O8-H4 — Noter les traces et les abstentions avec témoins alternatifs

Base #518 c81b768479dacad148e74abf17c41ecba90dfee1. Contrôles publics sur témoins distincts, citations, ordre des valeurs et erreurs de format. Les sorties absentes restent séparées des réponses invalides. Aucun score modèle.

Validation locale, actionlint et pytest (4778 passed, 10 skipped in 20.64s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Auditer hors ligne la préparation de messages isolés.


## #518 · O8-H3 — Sceller le complément hiérarchique après double simulation

Base #517 bebba9ec6ac9d7a6ce02b960907061c63000a7cb. 8 192 transitions supplémentaires concordent avec les tables figées sous Icarus et Verilator 5.040. Vérification privée des deux paquets et des 16 tables distinctes. La CI publique contrôle le reçu, sans accès aux simulations privées. Même auteur pour le complément et ses oracles.

Validation locale, actionlint et pytest (4776 passed, 10 skipped in 18.77s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Tester la notation sur des témoins publics fictifs.


## #517 · O8-H2 — Vérifier les paires et refuser les collisions entre strates

Base #516 4755872f1d7d5ed2d037b72e47a0db90c6c4b8ec. Six mutations synthétiques rejetées. Les huit tables historiques sont distinctes. Contrôle de la paire de paramètres, des stimuli et des populations sans accès CI aux questions privées.

Validation locale, actionlint et pytest (4775 passed, 10 skipped in 18.88s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Sceller les nouveaux cas et vérifier les tables sur deux simulateurs.


## #516 · O8-H1 — Figer le plan des deux strates expérimentales

Base #515 7ebff32710c234023c9378ed1a28a1d74548ac3d. Réserve 7E vérifiée hors dépôt sur son reçu original. Plan prospectif de 12 familles, 16 configurations et 64 questions. Le complément reste à constituer. La CI ne reçoit que les dénominateurs publics.

Validation locale, actionlint et pytest (4774 passed, 10 skipped in 17.72s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Contrôler les paires et les contrastes indépendamment des moteurs.


## #515 · O8-G31 — Qualifier les effets immédiats et différés à état fixé

Base #514 2734acc1e0ea1b702f2759480ec9b89ee7665257. 262 144 paires sur huit bits. Pour chaque bit de donnée le registre de sortie change sur zéro paire au front courant et 8 192 sur 32 768 au front de lecture composé. Domaine binaire du banc relay uniquement.

Validation locale, actionlint et pytest (4773 passed, 10 skipped in 17.63s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Constituer la réserve indépendante et mesurer les coûts complets avant inférence.


## #514 · O8-G30 — Confronter les 65 536 transitions au RTL simulé

Base #513 6ee10552e261fe12a153b93703328938184662d0. Verilator 5.040, deux fronts de préparation contrôlés puis un front testé par cas. Les 196 608 valeurs observées concordent avec le modèle et la table. Banc binaire sans X/Z, aucune induction ni preuve CPU.

Validation locale, actionlint et pytest (4772 passed, 10 skipped in 20.44s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Comparer les interventions unitaires immédiates et différées.


## #513 · O8-G29 — Composer les lectures avant front et la stabilisation de relay

Base #512 a0c63703e23207cbf1b62dab48f9f91e396d4327. 65 536 transitions binaires du modèle confrontées à une table indépendante. La publication lit la capture précédente. Transformateur combinatoire spécialisé au banc vérifié, aucune généralisation X/Z.

Validation locale, actionlint et pytest (4771 passed, 10 skipped in 20.64s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Exécuter les mêmes transitions sur le RTL épinglé.


## #512 · O8-G28 — Vérifier la partition des gardes et les priorités locales

Base #511 3856273a14882c5050aa13b60bccddbc4d259b76. Quatre combinaisons de capture et deux de publication. Les deux écritures simultanément activées dans la capture sont ordonnées aux lignes 3 et 4. Le cas vide reste explicite.

Validation locale, actionlint et pytest (4770 passed, 10 skipped in 20.06s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Composer les deux registres sur un front et vérifier le domaine binaire.


## #511 · O8-G27 — Extraire les décisions de front et leur provenance Q7

Base #510 cbb7674ca4a3fd117910c9f12d78997ce31832ba. Deux processus synchrones, trois écritures non bloquantes, douze liaisons et deux alternatives combinatoires sur relay. Aucun maintien déduit de ces seuls faits.

Validation locale, actionlint et pytest (4767 passed, 10 skipped in 20.72s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Vérifier la partition binaire et les priorités locales.


## #510 · O8-G26 — Réévaluer le témoin syntaxique sur les six parcours CPU

Base #509 6e9d1c0f7db6894e2e5040a317c9a21819e15be4. R1d retrouve les 15 lignes. La FPU passe de 130 tokens incomplets à 215 avec les en-têtes des deux blocs nommés. Le chemin complet est fourni. Aucune activité déduite du nom, aucun avantage LLM établi.

Validation locale, actionlint et pytest (4766 passed, 10 skipped in 19.34s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Extraire les décisions locales du banc relay.


## #509 · O8-G25 — Refuser les identités ambiguës et les profils étrangers

Base #508 1be10480c1e685e99f44bdc5fa69ac3f2f6cee36. 24 occurrences sur 50 ont un site partagé. Le chemin exact dans le profil vérifié distingue les 50 occurrences. Les colonnes manquantes ne sont pas inventées.

Validation locale, actionlint et pytest (4765 passed, 10 skipped in 19.41s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Rejouer les remontées par port avec prise en compte des blocs nommés.


## #508 · O8-G24 — Qualifier les indices générés et les branches paramétrées

Base #507 4affc4bb1172df44104e8bf31f42a80bc043f5da. Deux configurations de deux banques à quatre indices. 16 feuilles actives pour deux sites physiques. Diagnostic SignCompare corrigé dans le banc synthétique avant validation par conversion explicite du bit de choix. Aucun RTL officiel modifié.

Validation locale, actionlint et pytest (4764 passed, 10 skipped in 18.84s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Distinguer chemin, site physique partagé et configuration.


## #507 · O8-G23 — Lier les valeurs effectives aux deux configurations F9

Base #506 b4891b5ca0072e46a2aca284e76f317b1bfd0ade. 28 occurrences d’instances et 16 paramètres intégraux hors paramètres locaux. Valeurs, largeurs, signe et chemins comparés aux attentes. Colonne macro indisponible conservée nulle. Deux erreurs de développement liées aux accesseurs pyslang corrigées avant validation.

Validation locale, actionlint et pytest (4763 passed, 10 skipped in 17.17s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Éprouver les tableaux générés et les noms répétés.


## #506 · O8-G22 — Localiser les portées nommées sur le RTL physique

Base #505 f765029633dbd25ec4046ff346b95e809c499141. Quatre ancres physiques vérifiées dont les deux branches de selector et les deux blocs FPU. Un en-tête lexical ne détermine pas une branche active.

Validation locale, actionlint et pytest (4762 passed, 10 skipped in 17.64s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Relier les paramètres effectifs aux chemins actifs.


## #505 · O8-G21 — Préparer les messages isolés et la notation des parcours

Base #504 eb202b6128542d562dea668cc5be74660fed9517. 60 messages rejoués par empreinte. Les cinq parcours communs complets totalisent 898 tokens en R1c et 2 188 en R4p. Le sixième reste incomplet en R1c. Notation testée sur des réponses de contrôle uniquement.

Validation locale, actionlint et pytest (4761 passed, 10 skipped in 22.98s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Qualifier la résolution syntaxique des portées generate, préparer une réserve indépendante et comptabiliser la recherche.


## #504 · O8-G20 — Comparer dix conditions sur les parcours entre fichiers

Base #503 9d22755a577d8f1080c363607536f117c83def45. 60 messages. R1b contient les 15 lignes attendues. R1c restitue les sites sur cinq parcours, puis bloque sur la portée generate de la FPU. Ses 130 tokens incomplets sont exclus des comparaisons à couverture constante. Les projections par port utilisent les symboles élaborés.

Validation locale, actionlint et pytest (4760 passed, 10 skipped in 18.99s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Préparer les appels isolés et le barème hors ligne.


## #503 · O8-G19 — Tester les renommages et les collisions de noms

Base #502 c11ab8eb181aeeaf05348f8c0202a251e94a1529. 36 contrôles sur des copies de six parcours et six paires de blocs synthétiques homonymes. Renommages cohérents conservés, doublons et ruptures de symbole arrêtés. Ces contrôles ne sont pas de nouvelles observations CPU.

Validation locale, actionlint et pytest (4759 passed, 10 skipped in 19.50s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Comparer les coûts des parcours sans nom intermédiaire fourni.


## #502 · O8-G18 — Remonter les ports entre fichiers par identité de symbole

Base #501 270b812875c3c209a783988936d9018537b5c644. Six parcours publics de deux ou trois niveaux, 15 raccordements avec répétitions. Chaque jonction vérifie le symbole élaboré ainsi que le nom. Oracles transcrits sur le RTL après exploration des reçus, sans indépendance de sélection. Aucune preuve fonctionnelle.

Validation locale, actionlint et pytest (4758 passed, 10 skipped in 22.05s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Éprouver les collisions et les ruptures de continuité.


## #501 · O8-G17 — Comparer les lignes RTL et les vues sur les seuls ports nommés

Base #500 83e2eb9573af96e4b29eaf2cacefb61871f32494. Les 29 cibles ont une ligne dans la sélection R1c. Sur CPU les messages totalisent 919 tokens en R1c contre 2 337 en R4. Les lignes adjacentes et les attributs de type diffèrent. Aucune conclusion sur la qualité des réponses.

Validation locale, actionlint et pytest (4757 passed, 10 skipped in 18.94s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Passer de la lecture directe à la remontée entre fichiers.


## #500 · O8-G16 — Restreindre les vues aux ports demandés sans perdre les refus

Base #499 9dda6f3cefb70cecb85bf9c01ab8d24f48987b8d. 42 messages sur 14 consultations. Les six entrées CPU totalisent 2 493 tokens en R2, 2 799 en R3 et 2 337 en R4. Les couples sont fournis, aucune recherche de chemin implicite.

Premier envoi 99c5f14949aa30f709e52eb6a9671b9bcca79a6e incomplet (module non indexé, CI 50302465196 non retenue). Module testé ajouté au commit suivant sans changement de contenu.

Validation locale, actionlint et pytest (4756 passed, 10 skipped in 21.30s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Comparer au RTL filtré sur les mêmes noms.


## #499 · O8-G15 — Contrôler les lignes et les budgets communs des six conditions

Base #498 8f8f62b88fb2b59e81b5003f8f5eb8dee689a6d1. Les 16 cibles du banc et 13 cibles CPU ont leur ligne dans un bloc du nom attendu. Total des entrées CPU R1b 13 757 tokens contre 50 172 en R3. Trois questions CPU communes à R1b et R2–R4 à 8 192 tokens. Aucun cas commun aux six bras sur CPU. Une seule source par question pour les connexions attendues.

Validation locale, actionlint et pytest (4750 passed, 10 skipped in 17.88s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Contrôler la granularité puis tester les traversées de plusieurs fichiers et les homonymes.


## #498 · O8-G14 — Transférer la sélection de blocs aux deux CPU épinglés

Base #497 30599ee5fd708a8bab83d2b42d7d2e1439c26dfd. Six messages R1b de 645 à 4 945 tokens. Un bloc candidat pour chaque nom demandé et aucun diagnostic lexical sur les fichiers filtrés. La sélection ignore les chemins parents et ne démontre pas une dépendance fonctionnelle.

Validation locale, actionlint et pytest (4748 passed, 10 skipped in 16.87s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Vérifier les citations et réconcilier les budgets appariés.


## #497 · O8-G13 — Sélectionner les instanciations par lexèmes sur le banc

Base #496 af1209c12d94cc98c262416c83382302eecd8d8b. Huit consultations de 95 à 152 tokens sur quatre questions répétées. R1b conserve les lignes physiques et les homonymes sans utiliser les ports ni résoudre les chemins. Première exécution locale bloquée par un PYTHONPATH incomplet puis réussie avec pyslang 12.1.0.

Validation locale, actionlint et pytest (4747 passed, 10 skipped in 17.56s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Transférer le témoin syntaxique aux deux CPU.


## #496 · O8-G12 — Préparer les six consultations CPU et leur notation isolée

Base #495 6cda7b9bffea686072b3ee06d172ef9b0fd23b9e. 30 messages sur les deux CPU, 13 ancres manuelles, 18 restitutions des vues dérivées. Aucun message CPU admissible à 2 048 tokens. À 8 192, R2 en admet trois, R3 et R4 quatre chacun, R0 et R1 aucun. Notation testée sur réponses synthétiques uniquement.

Validation locale, actionlint et pytest (4740 passed, 10 skipped in 17.41s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Conserver R1 et comparer séparément des extraits RTL par blocs avant tout essai à budget égal.


## #495 · O8-G11 — Apparier les cinq messages sur deux configurations du banc

Base #494 3960b8c8ecd0da3f49ba45d80d964ea7604ab6ad. Quatre questions déclinées sur deux profils, 40 messages complets sous 2 048 tokens. R1 est le plus court dans les huit cas. Les 24 décodages dérivés concordent avec les réponses manuelles. Les questions ne sont pas indépendantes entre profils.

Validation locale, actionlint et pytest (4729 passed, 10 skipped in 17.87s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Transférer sur CPU et tester le barème sans modèle.


## #494 · O8-G10 — Isoler taille et répétition des signaux à schéma constant

Base #493 17c162b61be4b55258c55035600b8fad0938fee1. Huit cellules synthétiques et 24 décodages. À deux ports R4 coûte 85 tokens contre 118 à 121 pour R3. À huit ports R3 coûte 244 à 265 contre 277 pour R4. Aucun seuil universel déduit.

Validation locale, actionlint et pytest (4727 passed, 10 skipped in 17.28s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Préparer les questions appariées et les messages complets.


## #493 · O8-G9 — Réconcilier coûts, refus et omissions des six vues

Base #492 537dcfd44416b8a819e29b44285956dd877dd8c9. R3 coûte davantage que R2 sur 22 des 26 consultations du banc, une sur 23 sur CV32E40P et cinq sur 403 sur CVA6. Les économies cumulées CPU de 27,0 % et 35,8 % concernent le contexte seul. Aucun gain de raisonnement établi.

Validation locale, actionlint et pytest (4723 passed, 10 skipped in 17.10s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Isoler taille et répétition puis comparer les candidats utiles aux sources sur questions indépendantes. RQ4 différée.


## #492 · O8-G8 — Mesurer le transfert aux 403 instances de CVA6 RV64

Base #491 44fc48988f287ff1a0fb509ce4d5c2ce938e46bc. 4 108 ports, 3 165 liaisons et 943 refus dont 88 sans expression. Sous plafond R3 livre 2 416 liaisons et 911 refus contre 2 064 et 805 en R2. Coûts hors ligne uniquement, pas de qualification causale ni de mesure des sorties.

Validation locale, actionlint et pytest (4722 passed, 10 skipped in 16.45s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Consolider les contrastes et les limites sans choisir de format par défaut.


## #491 · O8-G7 — Réconcilier les 782 ports et mesurer les vues du CV32E40P

Base #490 fd45cd80d38f5100f0874ae672117cfbe9310abc. 23 instances, 760 liaisons et 22 refus dont 5 sans expression. Sous plafond par instance R3 livre 380 lignes dont 20 refus contre 313 dont 16 en R2. Les deux reçus partagent une origine et la cible RTL utilise les localisations connues. Aucune promotion des expressions refusées.

Validation locale, actionlint et pytest (4721 passed, 10 skipped in 17.49s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Rejouer le même protocole sur CVA6 RV64.


## #490 · O8-G6 — Mesurer hors ligne les contextes par instance à budget égal

Base #489 0c9535ad96ad8c747969f7ef198b9060206f6062. 26 consultations, toutes livrent les 52 ports sous 2 048 tokens par instance. R4 totalise 4 672 tokens contre 4 946 en R2 et 5 095 en R3. La compression par colonnes coûte donc davantage sur ce petit banc. R0 complet et R1 lexical par module sont des témoins distincts. Aucune mesure de réponse LLM.

Validation locale, actionlint et pytest (4719 passed, 10 skipped in 15.70s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Transférer sur les 782 ports du CV32E40P.


## #489 · O8-G5 — Contre-lire les six vues et vérifier les connexions attendues

Base #488 65ba1f282b638c7afb4520cf4eed3c861f09e298. 52 occurrences restituées dans chacune des six vues, 22 faits distincts par profil après projection sur les sites source. Contrôle des expressions et chemins par oracles manuels, extraits vérifiés sur les fichiers épinglés. La réversibilité ne démontre aucune équivalence HDL globale.

Validation locale, actionlint et pytest (4718 passed, 10 skipped in 17.59s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Mesurer séparément le coût et la livraison sous plafond.


## #488 · O8-G4 — Comparer relations hiérarchiques et résumé avec extraits RTL

Base #487 a9c019002ced36b2d171cf28c0d93613eb55f476. R6 conserve une relation par port, y compris les relations parallèles. Son orientation parent vers enfant ne qualifie aucun flux fonctionnel. R9 référence les lignes RTL et compte les refus.

Validation locale, actionlint et pytest (4711 passed, 10 skipped in 17.23s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Vérifier la réversibilité et les oracles du banc.


## #487 · O8-G3 — Isoler le coût des libellés en table et en texte structuré

Base #486 f950ad98acddbef61aa1a6c0401cadb0f1ef5a90. R4 partage les noms de colonnes et R5 répète chaque champ. Valeurs JSON échappées, extraits et coordonnées conservés. Comparaison limitée à une projection de ports.

Validation locale, actionlint et pytest (4710 passed, 10 skipped in 18.46s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Introduire relations et extraits mutualisés.


## #486 · O8-G2 — Restituer les indices et factoriser les valeurs par colonne

Base #485 610983cce8e1efbf899a42631342b41a785756c3. Les six sélections de bit par profil sont jointes sous les restrictions F11 du banc. R3 conserve les chemins répétés et mutualise les valeurs par colonne. Aucun transfert de la jointure par ligne aux processeurs.

Validation locale, actionlint et pytest (4709 passed, 10 skipped in 18.62s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Comparer table et texte structuré.


## #485 · O8-G1 — Figer le protocole et la projection commune des ports

Base #484 15b2cb5954e5b9e40f21baaf6f59a1ed386d069b. Deux profils de 26 connexions au niveau du signal de base. R2 est une projection JSON explicite, sans qualification des sélections à cette étape. Les variantes servent à tester les différences avant sélection.

Validation locale, actionlint et pytest (4708 passed, 10 skipped in 16.78s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Rétablir les sélections et compacter à information constante.


## #484 · O8-F13 — Consolider la matrice des connaissances et le plan de transfert

Base #483 d845bb9136ab07fcd1e00ea99ef6c191c150bdfe. Contrôle des 8 expressions actives et des 3 processus syntaxiques par profil. Les extrémités seules ne distinguent pas identité, inversion et XOR. Les domaines temporels, CDC et performances LLM restent hors mesure.

Validation locale, actionlint et pytest (4703 passed, 10 skipped in 17.07s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Retour à la vue compacte avec provenance, lecteur indépendant puis transfert CV32E40P et CVA6.


## #483 · O8-F12 — Distinguer recherche AST, flux amont et évaluation HDLxGraph

Base #482 45c85057e0953e56c1b30ae483f70fe05d9e24c8. Inspection statique de neuf sources épinglées et du manifeste F2. Le classement AST combine module, bloc et signal. Le parcours DFG et le lecteur de benchmark suivent des chemins distincts. Aucune exécution HDLxGraph ni inférence de performance.

Validation locale, actionlint et pytest (4702 passed, 10 skipped in 18.48s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Consolider la matrice des connaissances et prioriser les mécanismes transférables.


## #482 · O8-F11 — Localiser les écarts de précision des liaisons de ports

Base #481 33a453bc1be427935789ed91fbf4a2a1bb88e269. 16/22 liaisons actives exactes par profil avec les arcs seuls et 22/22 après jointure des sélections, 24/24 liaisons syntaxiques côté tiers. La jointure est limitée aux sites non ambigus du banc. Valeurs effectives à qualifier séparément.

Validation locale, actionlint et pytest (4701 passed, 10 skipped in 16.78s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Identifier les mécanismes distincts de HDLxGraph par inspection statique.


## #481 · O8-F10 — Comparer déclarations et sites aux deux oracles F4

Base #480 322719d78d766546bbb1ee7d319ec12a0def3adc. Chaque profil partage 11 sites, avec 14 puis 16 ports orientés communs. Les deux sites de selector distinguent les périmètres. Les 14 chemins RTLPrep de chaque profil concordent avec la référence indépendante.

Validation locale, actionlint et pytest (4698 passed, 10 skipped in 16.91s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Qualifier les liaisons, sélections et paramètres avec des tests de mutation.


## #480 · O8-F9 — Extraire les graphes natifs des deux profils

Base #479 bd750f12b7b39d1cd0a4f1306dc889a0f37a1142. Par profil, 53 nœuds et 114 arcs hdl-kgraph, 30 signaux et 34 arcs dans le graphe principal RTLPrep. Les clés des arcs parallèles, attributs, index et vues annexes sont préservés. Ces dénominateurs ne sont pas interchangeables.

Validation locale, actionlint et pytest (4696 passed, 10 skipped in 15.17s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Comparer les faits, les sites et les occurrences avec les deux oracles.


## #479 · O8-F8 — Inventorier le schéma interne de hdl-kgraph

Base #478 1495dc0fa198f119a3af9350c485e11699ad7845. Inventaire statique épinglé de 43 types de nœuds, 24 types de relations, 17 méthodes publiques de GraphQuery. La présence dans le schéma ne démontre aucune extraction sur le banc.

Validation locale, actionlint et pytest (4695 passed, 10 skipped in 18.34s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Capturer les deux graphes natifs sans confondre schéma et observations.


## #478 · O8-F7 — Réconcilier la fidélité des parents et le coût de chaque livraison

Base #477 789df7eeb39cacd65c871636d7d2b8ccc5ee141f. Sur 16 observations corrélées, RTLPrep atteint 16 réponses exactes pour la hiérarchie active et hdl-kgraph 16 pour la syntaxe. Les réponses natives RTLPrep sont plus coûteuses. Trois constructions par moteur et par profil, sans mesure du raisonnement LLM.

Validation locale, actionlint et pytest (4693 passed, 10 skipped in 14.37s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Transférer le protocole aux deux processeurs et conserver la provenance dans une vue compacte.


## #477 · O8-F6 — Interroger les deux moteurs sur les mêmes profils

Base #476 1f96fcf013a98935206b639c4c608a89e5f29ef3. 16 requêtes par moteur. RTLPrep concorde avec les parents actifs, hdl-kgraph avec les parents syntaxiques sur les deux profils. La macro conserve une colonne inconnue chez RTLPrep. Les réponses natives et les identités locales restent archivées.

Validation locale, actionlint et pytest (4692 passed, 10 skipped in 15.78s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Compter omissions, ajouts, coûts natifs et projections sur trois constructions.


## #476 · O8-F5 — Comparer la livraison du RTL complet et du contexte lexical

Base #475 e55d54fb71b8dd56e9cb2a1d0fa9f78d870ad067. Par profil, 93 tokens de requêtes communes, 3824 tokens de réponses brutes ou 1641 de fichiers filtrés. Les commentaires et les chaînes restent visibles, le RTL brut ne produit aucun verdict automatique.

Validation locale, actionlint et pytest (4690 passed, 10 skipped in 15.25s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Exécuter les deux index sur les mêmes octets et conserver leurs réponses.


## #475 · O8-F4 — Figer les parents syntaxiques et les hiérarchies actives

Base #474 1aa03d129d5dae63ebbdb5e424cdd1381212e507. Contrôle local par Icarus des 14 chemins et 9 couples actifs par profil. Les 10 couples syntaxiques distincts incluent les deux branches. Une erreur de décompte initiale a été corrigée et documentée avant mesure des moteurs.

Validation locale, actionlint et pytest (4688 passed, 10 skipped in 16.41s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Construire les deux témoins textuels et compter les tokens.


## #474 · O8-F3 — Figer le corpus commun de recherche structurelle

Base #473 23256ab55613a173433dc57ce6af7ebd510995f9. Huit fichiers, deux configurations. Seul le défaut TAG du sommet change. Premier lancement local sans le chemin Python épinglé écarté pour collecte réduite, puis réexécution complète. Ce banc original est public et distinct de la future réserve.

Validation locale, actionlint et pytest (4686 passed, 10 skipped in 16.31s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Figer les deux oracles et vérifier les instances actives indépendamment.


## #473 · O8-F2 — Qualifier les entrées HDLSearch et les conditions de comparaison

Base #472 5d434d03d87e1ac56b2057d40035f55db96f0aa7. Audit statique épinglé, 200 lignes consolidées contre 350 requêtes annoncées dans le papier. Toutes les cibles textuelles sont retrouvées dans les fichiers par projet, dont 14 à occurrences multiples. 143 paires exactes avec description. Aucune exécution HDLxGraph ni inférence.

Validation locale, actionlint et pytest (4682 passed, 10 skipped in 17.40s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — O8-F et G, préparer le corpus commun et son témoin lexical sans ajout de cibles.


## #472 · O8-F1 — Rejouer les témoins hors ligne de hdl-kgraph

Base #471 7020c7563fc5fb168b6f0acffb2c1dcf8d137fc7. Rejeu local épinglé, quatre parents corrects sur quatre contre un pour grep. Sur le corpus synthétique, 10/11 questions comptées, économie médiane de 58,16 % et surcoût agrégé de 34,85 % avec le tarif heuristique. La CI valide le lecteur. SoC original et agents non rejoués.

Validation locale, actionlint et pytest (4680 passed, 10 skipped in 17.50s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Qualifier la disponibilité des entrées HDLxGraph avant toute comparaison.


## #471 · O8-I3 — Estimer le coût amorti sur les préfixes Q6

Base #470 401417b9e336a38db5b10bca89d353d567b67447. Pour six questions, médiane des économies appariées du modèle local de 512,09 ms sur CV32E40P et 915,16 ms sur CVA6. La reconstruction répétée est modélisée à partir des démarrages mesurés. Pas de généralisation aux éditions du RTL.

Validation locale, actionlint et pytest (4678 passed, 10 skipped in 18.15s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Rejouer les témoins externes disponibles de hdl-kgraph hors ligne.


## #470 · O8-I2 — Chronométrer les consultations Q6 à réponses constantes

Base #469 5ec9ceb0cbe4d5cfa07462b4636f9262004f489b. 144 collectes et sérialisations conformes aux empreintes. Médianes locales des six paires premier et second passages, CV32E40P 1,716 et 1,755 ms, CVA6 3,468 et 3,301 ms. Le second passage peut coûter davantage. Pics RSS médians finaux de 46562 et 60076 Kio.

Validation locale, actionlint et pytest (4677 passed, 10 skipped in 16.30s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Estimer séparément le coût amorti sur les préfixes de questions.


## #469 · O8-I1 — Mesurer la construction des index de consultation

Base #468 0a141ae5eb3023ee51d2ca9309d6b403472caae8. Six processus neufs par profil. Médianes locales CV32E40P et CVA6 de 86,46 et 158,98 ms, pics RSS médians de 38854 et 55316 Kio. Les graphes ont respectivement 782 et 4108 ports, 693 et 2191 arcs contrôlés dans les deux sens. Cache disque non maîtrisé, élaboration exclue.

Validation locale, actionlint et pytest (4676 passed, 10 skipped in 17.60s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Mesurer la première consultation et le second passage à résultat constant.


## #468 · O8-E5 — Réconcilier coûts et fidélité sur les deux architectures

Base #467 e8ab8179c211693fa5a9a65da220441e716723de. La table atteint le coût minimum des quatre formats sur 36 contextes. 46/46 faits et 12/12 questions intégrales conservés. Après extension, dépassements dans 12/12 cas à 2048 et 4/12 à 8192. Les données portent sur le contexte assemblé, sans inférence.

Validation locale, actionlint et pytest (4674 passed, 10 skipped in 16.00s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — O8-I et O8-F, coûts des index et préparation de la comparaison externe.


## #467 · O8-E4 — Comparer quatre présentations réversibles hors ligne

Base #466 96a31e9488686e690acff49019d52f6f6859836f. 144 reconstructions exactes. En intégral, la table totalise 143744 tokens contre 148725 en JSON mutualisé et 366200 en cumul D4, requêtes incluses. Le texte balisé coûte 158528 tokens. Le coût de résolution par un modèle reste inconnu.

Validation locale, actionlint et pytest (4673 passed, 10 skipped in 16.13s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Ventiler les pertes, les gains et les refus par architecture.


## #466 · O8-E3 — Reconstruire les réponses avec un lecteur indépendant

Base #465 3175e3019ebd8b5e2fe9921c0999b78fdd2e4b23. 329 réponses dans 36 contextes identiques au JSON canonique D4. Les tests incluent un paquet écrit à la main, des références invalides et des changements de contenu et d’ordre. Entrées hors ligne de confiance, empreinte externe obligatoire.

Validation locale, actionlint et pytest (4672 passed, 10 skipped in 14.98s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Comparer les formats et leurs coûts complets.


## #465 · O8-E2 — Mutualiser les sous-arbres JSON exacts des réponses

Base #464 bf0d948a652585a672f85b0759e216bf26e51cb3. Sur 36 contextes, 943 entrées locales et 914204 octets contre 1760002 pour les listes initiales. Le gain en octets reste à confronter aux tokens. Le format réserve la clé $ref et refuse les flottants.

Validation locale, actionlint et pytest (4671 passed, 10 skipped in 14.80s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Reconstruire indépendamment chaque réponse et tester les corruptions.


## #464 · O8-E1 — Inventorier les faits répétés dans les réponses D4

Base #463 a192de4c345354423649663267fb58fddaa61754. Sur 12 questions intégrales, 568 répétitions sur 830 occurrences, 80 faits distincts communs aux deux vues par somme intra-question. À 2048 et 8192 avant compléments, 53/175 et 150/358 répétitions. Aucune variante observée par site sur ce panel.

Validation locale, actionlint et pytest (4669 passed, 10 skipped in 15.33s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Mutualiser uniquement les sous-arbres identiques.


## #463 · O8-D5 — Consultation MCP progressive

Base #462 5e04e0920dc766805fa16352712f38f35ea4e091. Sur trois profils stdio, 38 réponses structurées identiques à Python et 18 refus attendus. La signature initiale non sérialisable a été corrigée et la raison du refus de référence vérifiée. Le serveur dédié lit un rapport C2 figé et une source autorisée. Ni preuve à la demande ni mesure du transport.

Validation locale, actionlint et pytest (4668 passed, 10 skipped in 16.79s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — O8-E, mesurer et réduire la redondance sans perdre les alternatives.


## #462 · O8-D4 — Coût des compléments

Base #461 e6adfa275d49053e758f3759c8431d629f47c06c. Les 12 questions Q6 intégrales passent de 45 à 46 faits sur 46 et de 11 à 12 questions complètes au prix de 88 appels supplémentaires et de 129403 tokens en plus. Les 12 parcours initialement limités à 2048 dépassent ce plafond après complément. Aucun gain de raisonnement démontré.

Validation locale, actionlint et pytest (4667 passed, 10 skipped in 16.67s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Vérifier la parité MCP et conserver les cas négatifs.


## #461 · O8-D3 — Reprise par curseur

Base #460 e0aadb0a3e29bfc1b375d6143a075bba7695a392. Sur sept cibles, 7 pages de résumé, 11 de détail et 14 de RTL restituent les données sans perte. Limites respectives de 4096, 4096 et 640 octets de JSON canonique par appel. Un chemin est indivisible. Le statut budget exige une limite supérieure, une enveloppe impossible est refusée. Le curseur détecte la dérive, il ne sert pas au contrôle des droits.

Validation locale, actionlint et pytest (4666 passed, 10 skipped in 16.20s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Mesurer le coût cumulé et le rappel intermodule.


## #460 · O8-D2 — Retour au RTL

Base #459 7e2cf22207daac8f65723e4563cae2400e105082. Les 28 lignes attendues sur sept consultations concordent avec les octets épinglés, après retrait des fins de ligne. Les rôles partagés sont regroupés par coordonnée. Une ancre indisponible est signalée. Aucune lecture de chemin client, aucune garantie de contexte syntaxique complet.

Validation locale, actionlint et pytest (4665 passed, 10 skipped in 15.59s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Borner les réponses avec reprise exacte.


## #459 · O8-D1 — Liens de décision

Base #458 ed2a9a6ed9a8aebca7b067a14fa91469fe3be3a6. Sur trois profils, sept résumés retrouvent les sept décisions C2 et leurs 18 chemins à l’identique. Trois absences locales sans référence. Le condensat lie cible, profil, manifeste et rapport. Il ne garantit ni autorisation ni exhaustivité du rapport.

Validation locale, actionlint et pytest (4664 passed, 10 skipped in 17.40s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Vérifier les lignes RTL et les ancres refusées.


## O8-C4 — Audit et simulation du résumé

Base [#457](https://github.com/Antoine310/scientist_parseur/pull/457)
cf86ad905c167bdf6cd7c683f0fc45730608ae95. Branche rtlprep/o8-summary-audit.
[Protocole 09254e7 et bilan](objectif-8-valeurs.md). Sept cibles, 18 chemins,
148 observations Verilator concordantes dont 37 sans écriture locale.
Entrées F/J/S de 1 827, 8 737 et 1 974 tokens. Garder le surcoût sur lanes.
Deux audits identiques. Actionlint et 100 tests ciblés réussis. Suite
locale 4 658 réussis et 10 ignorés. Certificats CI sur GitHub. Aucune
inférence ni nouvelle preuve formelle. Suite O8-D, accès progressif et V6.


## O8-C3 — Résumés par cible

Base [#456](https://github.com/Antoine310/scientist_parseur/pull/456)
2dfe3f719308f607d88c518585211c4760ec53c2. Branche rtlprep/o8-summary.
[Usage et limites](objectif-8-valeurs.md). Sept résumés, trois recherches
négatives. Deux exports identiques. Actionlint et 87 tests ciblés réussis,
suite locale 4 645 réussis et 10 ignorés. Certificats CI sur GitHub.
Suite C4, relire les résumés, simuler les cas binaires et mesurer les
entrées. Aucune inférence ou déduction de maintien global.


## O8-C2 — Décisions paramétrées

Base [#455](https://github.com/Antoine310/scientist_parseur/pull/455)
36a79cdfe52c85c8ca4c1e64c32a8c62c75fe1da, branche rtlprep/o8-decisions.
[Contrat C2](objectif-8-valeurs.md). Neuf couples cible et ligne et
18 chemins locaux vérifiés. Deux exports identiques. Premier test de
mutation inter-instance en erreur car il visait une affectation de port.
Sélection corrigée par symbole MASK étranger. Actionlint et 76 tests
ciblés réussis, suite locale 4 634 réussis et 10 ignorés. CI et certificats
sur GitHub. Suite C3, résumés locaux. Aucun calcul global de transition.


## O8-C1 — Valeurs effectives

Base [#454 certifiée](https://github.com/Antoine310/scientist_parseur/pull/454#issuecomment-7821845618)
ba6671f15876fc9feafc941bc162ef1079be5418. Branche rtlprep/o8-parameters.
[Oracles du lot](objectif-8-valeurs.md) en 1024fe3. Neuf observations
de paramètres sur trois élaborations Slang. Deux exports identiques,
actionlint et 76 tests ciblés réussis. Suite locale 4 621 réussis et
10 ignorés. CI et certification sur la PR. Suite C2, réconciliation des
décisions et des conversions. Aucun changement de register_flow v1.


## O8-B3 — Parité Python, CLI et MCP

Base [#453](https://github.com/Antoine310/scientist_parseur/pull/453)
bbe6b672be7d55eb9ec905d4012f0f60e5e27435. Branche rtlprep/o8-interfaces.
[Contrat, exemples et reprise](objectif-8-instances.md). 22 réponses
équivalentes sur deux profils Slang. Deux passages identiques avec
le SDK MCP 2.3.0 et le serveur stdio réel. Refus de pagination sur
empreinte étrangère et de profondeur invalide vérifiés. Test historique
stdio des 18 outils réussi. Actionlint et 81 tests ciblés réussis.
Suite locale 4 609 réussis et 10 ignorés. Certificats CI sur les PR.
Aucune exécution LLM, aucune fusion. Suite proposée O8-C-INV, valeur
des paramètres dans les décisions séquentielles. O8-B reste partiel.


## O8-B2 — Impact structurel potentiel

Base [#452](https://github.com/Antoine310/scientist_parseur/pull/452)
335e4de11777cccac520a8fbbf52dceedcc00f54. Branche rtlprep/o8-impact.
[Oracle 4b0714e](objectif-8-instances.md). Slang retrouve 4 et 5 relations
pour 3 ancêtres distincts à profondeur 2. Deux frontières par profil à
profondeur 1. Rapport B1 inchangé. Deux exports B2 identiques. Actionlint
et 35 tests ciblés réussis. Suite locale 4 608 réussis, 10 ignorés.
CI et certifications des branches à vérifier sur GitHub. Suite B3,
parité des interfaces. Aucune conclusion fonctionnelle.


## O8-B1 — Occurrences actives

Base [#451 certifiée](https://github.com/Antoine310/scientist_parseur/pull/451#issuecomment-7821168096)
496fd67a8ce30d27fd25f98af370e152358897aa, branche rtlprep/o8-instances.
[Contrat du lot](objectif-8-instances.md) figé en 4b0714e. Les deux
élaborations Slang distinguent 2 puis 3 occurrences de store_bit pour
1 puis 2 coordonnées. Les sites inactifs restent inconnus. Deux rapports
portables identiques, actionlint réussi, 58 tests ciblés réussis et suite
locale de 4 600 réussis, 10 ignorés. CI et certification à suivre sur
la PR. Prochaine étape B2, ancêtres actifs et frontières de profondeur.


## O8-A — Audit des fonctions de consultation

Base [#450 certifiée](https://github.com/Antoine310/scientist_parseur/pull/450#issuecomment-7820596035)
au SHA 02288ed6a4f44fad34b31dcfd48535c7e8025be8. Branche rtlprep/o8-audit.
[Oracle 0a6921c, observations et reproduction](objectif-8-audit.md).
Les deux profils de store_bit distinguent sites et instances. Deux passages
locaux RTLPrep et hdl-kgraph identiques. HDLxGraph limité à une méthode
isolée et à la lecture de sources, Neo4j et Mill absents. Actionlint et
41 tests ciblés réussis. Suite locale 4 583 réussis, 10 ignorés.
CI et archives à consulter sur la PR. Aucun appel de modèle, simulation
dynamique, preuve ou fusion. Suite O8-B, consultation inverse avec
provenance et impact potentiel. Voir les trois dettes du backlog.
O8-F et O8-I restent ouverts, RQ4 différée.


## Reprise après #449 — Objectifs 8 et 9

Base [#449 certifiée avant fusion](https://github.com/Antoine310/scientist_parseur/pull/449#issuecomment-7819285493)
au SHA eb34b4b097b3ddb88f031d7b183faba8eb7dfc59. Branche
rtlprep/roadmap-objectifs-8-9, premier jalon c82ee47. [Plan et journal](roadmap-objectifs-8-9.md).
Prochaine étape O8-A, matrice fonctionnelle vérifiable de RTLPrep,
hdl-kgraph et HDLxGraph. La #418 reste distincte. L'indexation O8-I et
la reproduction O8-F restent ouvertes. La compaction O8-E est à poursuivre.
RQ4 attend les mesures appariées. Révision documentaire uniquement,
sans changement moteur, reproduction concurrente, nouvelle inférence
ni fusion. Voir la PR pour le statut des validations.


## Q9 — Contexte partagé réversible

Base [#448 certifiée](https://github.com/Antoine310/scientist_parseur/pull/448#issuecomment-7818614844).
Branche rtlprep/q-shared-context. [Contrat et mesures](objectif-8-contexte-partage.md).
Premiers tests et protocole en 54bcbe5. 52 tests ciblés réussis, suite
locale 4 576 réussis et 10 ignorés, actionlint réussi. Deux exports
identiques hors durées. Reconstruction exacte des 16 C et 16 R.
D réduit de 25,8 % les entrées de C et reste plus volumineux que T.
CI et certification à suivre sur la PR. Aucune inférence. Étudier
ensuite la redondance des faits entre chemins et sorties sans perdre
les identités locales, en préservant les témoins et la RQ4 différée.


## Q8 — Projection du contrôle à front unique

Base [#447 certifiée](https://github.com/Antoine310/scientist_parseur/pull/447#issuecomment-7817139996).
Branche rtlprep/q-single-edge. [Contrat, résultats et reprise](objectif-8-front-unique.md).
Avant correction, 8 échecs et 31 succès sur le premier essai des tests
de processus. Après correction et ajout de contrôles, 155 tests ciblés
réussis, 4 559 réussis et 10 ignorés en suite complète. Actionlint réussi.
Deux exports Q8 identiques hors durées. Le témoin Q7 avec ses refus reste
reproductible. Les trois NBA de relay et six chemins locaux sont vérifiés.
Surcoût de 6 626 tokens d'entrée pour le bras compact de relay. Prochaine
piste, réduire les duplications sans perte et garder l'accès au RTL.
Aucune inférence. RQ4 différée. CI et certification sur la PR.


## Q7 — Préparation hors ligne et question de sélection différée

Sur [#446 certifiée](https://github.com/Antoine310/scientist_parseur/pull/446#issuecomment-7815772441),
branche rtlprep/q-benchmark. Oracles et [RQ4](objectif-9-aiguillage.md)
gelés en dfd0ea2, vérificateur e95184c. [Protocole et résultats](objectif-8-benchmark.md).
Verilator 5.040 confirme les 16 cas sur 20 trajectoires. Deux constructions
identiques hors durées. 347 tests ciblés réussis, suite locale 4 535 réussis
et 10 ignorés. CI et certification à suivre sur la PR. Aucune inférence.
Préserver ce témoin avec ses 52 messages uniques et ses refus. Prochaine
priorité proposée, qualifier génériquement les contrôles à front unique
avant une nouvelle livraison séquentielle. RQ4 reste ouverte en attendant
les résultats comparatifs. Toutes les dettes antérieures restent ouvertes
selon leurs statuts respectifs.

## Q6 — Fidélité par question

Base [#445 certifiée](https://github.com/Antoine310/scientist_parseur/pull/445#issuecomment-7814527250)
718c14b28de84b0accc3a9a0f5e1947e26863277. [Contrat et résultats](objectif-8-fidelite.md)
gel f294ae9 et extension exploratoire 370888b. Témoins complets pour
11/12 questions en intégral, 7/12 à 2 048 et 11/12 à 8 192. La lecture
terminale V6 manque même en intégral. Un appel direct la retrouve pour
680 tokens de plus. Ne pas l'intégrer rétroactivement au score. Actionlint,
338 tests ciblés réussis, suite locale complète à 4 526 réussis et 10 ignorés.
Deux productions déterministes identiques, durées séparées. PYTHONPATH
local rétabli pour le lexer épinglé après un échec d'import. CI et archives
à consulter dans le certificat. Aucune nouvelle inférence, simulation ou
preuve formelle. Suite, préparer un benchmark indépendant, distinguer
lecture terminale, choix de l'outil, omission et raisonnement du modèle.
## Q5 — Consultation progressive sous plafond

Base [#444 certifiée](https://github.com/Antoine310/scientist_parseur/pull/444#issuecomment-7812646610)
d2494b5aa068784b5069cbc174333f049af109cc. [Contrat et résultats](objectif-8-budget.md)
gel initial 073732e. Deux plafonds tenus sur 4 890 départs chacun.
À 2 048 puis 8 192 tokens, 4 606 et 4 848 parcours complets mais seulement
4 689 et 6 229 chemins sur 7 119 récupérés. Conserver les 269 et 42
refus terminaux et la sensibilité aux arguments par défaut. Aucun gain
général démontré à contenu égal. Réutilisation du chargeur historique
hors ligne, après correction d'un import Path manquant et transmission
du PYTHONPATH au processus MCP de validation. Actionlint, 329 tests
ciblés réussis, suite locale complète à 4 517 réussis et 10 ignorés.
Aucune inférence, simulation ou preuve supplémentaire dédiée. Voir la PR
pour CI et archives. Suite Q6, vérifier les faits nécessaires à chaque
question et les omissions sous budget avant les expérimentations LLM.
## Q4 — Pages de chemins réversibles

Base [#443 certifiée](https://github.com/Antoine310/scientist_parseur/pull/443#issuecomment-7811243887)
c572ad0f30cf7876648a5595810a34216515dc0f. [Protocole et résultats](objectif-8-compacite.md)
gel initial 95e402d. 5 309 pages #443 restituées octet pour octet.
6 909 713 tokens standard, 5 370 714 en compact forcé avec 1 491 surcoûts,
5 350 995 en auto par octets, soit 22,56 % économisés sur le contenu
structuré avec cl100k_base. Aucun gain LLM ou coût API mesuré.
Actionlint et 326 tests ciblés réussis. Suite complète locale à 4 514
réussis et 10 ignorés. Deux rapports reproductibles. CI et audit à
consulter dans le certificat de la PR. Suite Q5, exploration progressive
à budget fixé en incluant chaque appel, les refus et les pages intermédiaires.
## Q3 — Conditions locales des chemins intermodules

Base [#442 certifiée](https://github.com/Antoine310/scientist_parseur/pull/442#issuecomment-7810512605)
911341212d01885000ae9bf8a1c4f4d9752050fb. [Contrat et reproduction](objectif-8-conditions.md)
gel initial 2d13bb2. 7 119 chemins conservés, 1 765 avec garde if et
539 avec NBA sur front, dont 14 avec plusieurs NBA. 65 paires alternatives
avec bras opposés. Aucun conflit de ce type entre étapes observé, faisabilité
indéterminée. Actionlint et 318 tests ciblés réussis. Suite locale complète
à 4 506 réussis et 10 ignorés. Six observations locales Icarus sur modèle
réduit. Rapports #442 reproduits sans changement et deux reconstructions
identiques de la nouvelle archive. CI et audit à consulter dans le certificat
de la PR. Aucune inférence ni preuve formelle supplémentaire. Suite Q4,
mesurer la compacité à faits constants en conservant les refus et la provenance.
## Q3 — Chemins intermodules orientés

Base [#441 certifiée](https://github.com/Antoine310/scientist_parseur/pull/441#issuecomment-7809893922)
2d2fe7a8827bc82323658d3e959cc0d80ed5c6cf. [Contrat et reproduction](objectif-8-chemins.md)
gel initial e2cfe8f. Réconciliation dans les deux sens de 2 884 paires,
2 232 chemins de trois ports et 2 003 de quatre ports, dont respectivement
879, 1 153 et 1 451 avec affectation intermédiaire. Les 965 exclusions
et les 148 refus de décisions par cible partielle restent conservés.
Actionlint et 315 tests ciblés réussis. Suite locale complète à 4 503
réussis et 10 ignorés. Deux rapports locaux identiques par configuration.
CI et audit à consulter dans le certificat de la PR. Aucune nouvelle
simulation dédiée, preuve ou inférence. Suite proposée, confronter les
gardes des sites sur un même chemin sans supposer de cycle commun ni de
causalité à partir de la seule structure.
## Q3 — Chemins locaux et dernière écriture NBA

Base [#440 certifiée](https://github.com/Antoine310/scientist_parseur/pull/440#issuecomment-7807997359)
d61444b975974019b9e46d1767e1907796ae9da7. [Contrat et reproduction](objectif-8-decisions.md)
gel initial 0599539. 428 sites sur 576 qualifiés, 148 refus partiels.
26 sites complémentaires gardés séparément. 179 groupes dont 82 avec
chemin sans écriture locale et un avec écritures successives possibles.
2 494 combinaisons abstraites contrôlées. Actionlint, 308 tests ciblés,
4 496 tests locaux réussis et 10 ignorés, six échantillons Icarus locaux
sur microcircuit. Sorties v3 reproductibles et retour v2 exact.
CI et audit à consulter dans le certificat de la PR. Aucune nouvelle
inférence ni preuve formelle. Garder la dette par bit et les limites
interprocessus lors du passage aux chemins intermodules transitifs.
## Q3 — Contrôles sur front et écritures conditionnelles

[Première CI](https://github.com/Antoine310/scientist_parseur/actions/runs/50063792481)
sur b6e55bc en échec. Quatre nouveaux tests utilisaient pyslang dans le job
sans EDA. Ajout d'un oracle lexical manuel et maintien du passage natif
dans le job équipé. Après correction, 304 tests ciblés réussis et suite
locale complète à 4 492 réussis, 10 ignorés. Relance CI sur le nouveau head.

Base [#439 certifiée](https://github.com/Antoine310/scientist_parseur/pull/439#issuecomment-7807056661)
7b8f4da9eb67af607017147218995d10b631effe. [Contrat](objectif-8-evenements.md)
gelé en 595bc5b. 297 tests ciblés et actionlint réussis. Deux productions
v2 identiques, conservation exacte des deux instantanés v1. 576 NBA
conditionnelles dans 101 processus. Hypothèse initiale du contrôleur
invalidée par un latch, cas conservé. Neuf observations Icarus locales
sur un processus extrait du contrôleur CVA6. Pas de nouvelle preuve
formelle ni de dépense API. Voir la PR pour la CI et les empreintes.
Suite Q3, distinguer bras incompatibles, priorité et conservation de
valeur. Ne pas déduire une priorité de deux coordonnées de source.
## Objectif 8 — Première consultation intermodule par nom

Base main 0b4ecc218c027f25f62e21e1697e2b7936d26374, [résultats 7T](https://github.com/Antoine310/scientist_parseur/pull/438#issuecomment-7805445353).
[Contrat et limites](objectif-8-consultation.md) gelés en 7e6ecd6.
285 tests ciblés et actionlint réussis. Deux reconstructions locales
identiques à partir des rapports natifs archivés et des sources épinglées.
4 890 ports réconciliés dont 965 exclus, 5 892 sites distincts dont
2 365 avec garde if. Aucun nouvel appel de modèle, aucun gain présumé.
CI et audit de l'archive à vérifier dans le certificat de la PR.
Suite proposée Q3, qualifier les transitions entre sites sans déduire
une priorité ou une latence de la seule connectivité. Conserver #418.

## Lot 7T — Exécution CVA6

[Plan](rq3-halt-run.md) gelé en 0074e16 sur #437 certifiée
[50/50](https://github.com/Antoine310/scientist_parseur/pull/437#issuecomment-7803829291).
205 tests ciblés et actionlint réussis. Rejeu local de 72 réponses
synthétiques, aucun résultat de modèle à ce stade. Intégration autorisée
pour le lancement, CI, mesures et certificats à consulter sur la PR.
Conserver la séparation des phases et les limites scientifiques de 7S.

## Lot 7S — Benchmark CVA6 à six niveaux

Base #436 certifiée [50/50](https://github.com/Antoine310/scientist_parseur/pull/436#issuecomment-7802341877).
[Contrat, coûts et reproduction](rq3-cva6-halt.md) gel initial 020874e.
Douze questions, trois vues, deux modèles proposés. 197 tests ciblés
réussis après correction du marqueur de test « unique » également
présent dans « uniquement ». Actionlint et douze observations Verilator
locales réussies. CI à contrôler sur la PR. Aucun appel de modèle.
Prévoir un profil de comptage adapté avant envoi. Réserve 7E fermée.
Le bras R inclut un complément manuel de gardes temporelles.

## Lot 7R — Entrée, sortie et total entre modules

#435 fusionnée sur c1578f0, [résultats 7Q](https://github.com/Antoine310/scientist_parseur/pull/435#issuecomment-7791341046).
108 réponses dont 12 répétitions, 98 882 tokens. Surcoût B de 28,8 %.
[Contrat 7R](rq3-cross-module.md) gelé en f57fad9. 135 paires CVA6
contrôlées hors ligne, 134 ensembles physiques. Gain d'entrée estimé
de 35,5 % sur 60 comparaisons lexicales complètes. 190 tests ciblés
et actionlint réussis. CI à contrôler. Aucune nouvelle inférence.
Suite proposée, confronter les réponses et le coût total à des
questions multi-modules, y compris gardes, priorités et cas négatifs.

## Lot 7Q — Série publique

#434 fusionnée sur 0277854, [CI 50/50](https://github.com/Antoine310/scientist_parseur/pull/434#issuecomment-7790292099).
[Pilote réussi](https://github.com/Antoine310/scientist_parseur/pull/434#issuecomment-7790327873),
six réponses, 0,011330 USD estimé. 6/6 correctes sur valeur, cause,
écritures et trace, 3/6 au critère strict de citations. HTTP 429 antérieur
conservé. [Plan 7Q](rq3-completion.md) gelé en 762dc02. 163 tests ciblés,
actionlint et répétition synthétique des 90+12 réussis. CI, intégration
et exécution réelle à vérifier dans le certificat de PR. Aucune
promotion des répétitions ni ouverture de la réserve 7E.

## Reprise 7P après HTTP 429

#419–433 intégrées sur be225a3, [CI 50/50 et certificats](https://github.com/Antoine310/scientist_parseur/pull/433#issuecomment-7781129228).
Clé présente, premier comptage accepté, [échec de génération Sol](https://github.com/Antoine310/scientist_parseur/pull/433#issuecomment-7781160221).
Aucun score. Rechargement déclaré par le mainteneur. [Reprise unique](rq3-dispatch.md)
préparée et testée hors ligne sur historique réel complété d'une entrée
synthétique. 157 tests ciblés et actionlint 1.7.9 réussis. CI à vérifier.
Nouvelle fusion à autoriser avant toute exécution. Aucun nouvel envoi.

## Lot 7P — Déclenchement manuel

[Protocole](rq3-dispatch.md) sur #432 certifiée (2c7e80a,
[CI 50/50](https://github.com/Antoine310/scientist_parseur/actions/runs/49835859340),
[certificat](https://github.com/Antoine310/scientist_parseur/pull/432#issuecomment-7776924229)).
Environnement rtlprep-rq3 trouvé, aucune restriction de branche observée.
Liste des secrets inaccessible (403). 146 tests ciblés, actionlint et
répétition synthétique réussis. CI de branche à contrôler. Pas de fusion,
de dispatch réel ni de dépense. Après intégration, vérifier d'abord
le mode check. Conserver les limites 7O et les dettes A–K.

## Lot 7O — Sol et Terra

Base #431 certifiée 35fe1d8. [Contrat synchrone](rq3-standard.md).
Gel 0176279. 138 tests ciblés réussis dont 23 nouveaux. Répétition
HTTP locale et relecture de 96 reçus factices, messages rapprochés
de 7M, coûts simulés recalculés séparément. CI et archives à vérifier
sur la PR. Aucun résultat de modèle. Avant le pilote public de six
générations, revérifier accès et tarifs et obtenir un accord de dépense.
Aucun appel payant autorisé. Conserver
7E fermée et les résultats antérieurs.

## Lot 7N — Banc API

Base #430 certifiée 26725cf. [Contrat et oracle comptable](rq3-api.md).
Gel 3306102. Répétition hors réseau complète, 7 puis 41 demandes
synthétiques, 48 reçus distincts. Recompte SQLite contre la page 7M.
115 tests ciblés réussis, dont 30 du banc API. Aucun modèle réel,
tarif ou plafond de dépense autorisé. Aucun appel de génération. Vérifier
ensuite le modèle, ses limites, le transport HTTP et la tarification avant
activation. Conserver 7E fermée, FUT-AGENT-01 et PR16-BENCH-01.
Voir la PR pour la CI et le certificat du head final.

## Lot 7M — Sonde CLI et pilote manuel

Base #429 certifiée 6b81608. [Protocole](rq3-manual.md). Serveur
factice local, profil renforcé avec request_user_input encore annoncé.
Gel manuel 8c9ec75. 48 messages A/B/C, page opérateur et correcteur
hors ligne préparés. 85 tests ciblés réussis. Relecture témoin des
16 réponses A de 7G, aucune génération nouvelle. Chromium testé en
mémoire après blocage de la navigation file://. Confinement réel,
identité servie et coûts toujours inconnus. Préserver 7E, FUT-AGENT-01
et PR16-BENCH-01. Voir la PR pour la CI et le certificat final.

## Lot 7L — Transport portable

Base #428 certifiée 48ad7fb. [Contrat](rq3-portable.md). CLI connectée,
confinement Codex non qualifié. Gel d6d0dfd. Export unitaire,
64/64 reçus de la sonde fixe, 12 appels MCP mutualisés et 48 restitutions
D par passage. 73 tests ciblés réussis. Aucun appel de génération, dépense
API ou accès 7E. À qualifier séparément sur un adaptateur réel avec
restrictions vérifiables. Maintenir FUT-AGENT-01 et PR16-BENCH-01.
Voir la PR pour la CI et le certificat du head final.

## Lot 7K — Canal agent

Base #427 certifiée 110183e. [Protocole](rq3-agent-isolation.md).
Lecture réussie du fichier témoin hors paquet par un sous-agent sans
historique transmis. Canal partagé refusé pour l'aveugle. Contrat 856b1ef.
64 messages publics A/B/C/D préparés. 59 tests ciblés, 12 appels MCP
de contrôle et 2 105 344 comparaisons binaires Python réussis. B dépasse
A de 37,6 % en octets. Aucun essai modèle RTL ni accès à 7E. Révision
servie, coût, isolation et routage interactif restent à qualifier.
Conserver FUT-AGENT-01, PR16-BENCH-01 et la portée locale du gabarit.
Voir la PR pour la CI et le certificat du head final.

## Lot 7J — Essai public numéroté

Base #426 certifiée dfc7605. [Contrat et résultats 7J](rq3-numbered.md).
Gel f92cf6a, lanceur 75449e9. [Reçus #427](https://github.com/Antoine310/scientist_parseur/pull/427#issuecomment-7767470690).
A historique vérifié et 32 générations locales N/P terminées. 49 tests
ciblés réussis. Mêmes 4/16 valeurs exactes, 0/16 conjoint par bras.
Huit réponses N refusées par 7D malgré acceptation grammaticale.
Recompte indépendant du correcteur et sonde native sur 32 sorties.
Étudier le contrat de sortie sans réviser les notes. Conserver les dettes
A–K, FUT-AGENT-01 et PR16-BENCH-01. Aucun accès à 7E, dépense API
ou fusion. Voir la PR pour la CI et le certificat du head final.

## 16 décembre 2026 — Lot 7I, grammaire et coordonnées

Base #425 certifiée `6a7a2c3809b0c4bfe51840e40b0e532b27067be3`.
[Protocole, résultats et reprise](rq3-grammar-compact.md). 44 tests
ciblés réussis. Sonde native locale sur 88 chaînes, null accepté 10/10
au niveau caractère. Correspondances exactes avec des identifiants
internes dans 16/16 B et 12/14 C, causalité inconnue. 16 paires N/P
contrôlées contre le RTL. Aucun score modèle pour N/P. Prochaine étape
proposée, figer les témoins et mesurer les tokens avant comparaison.
Conserver FUT-AGENT-01, PR16-BENCH-01, réserve 7E et résultats 7G.
Aucune inférence ni fusion. Voir la PR pour la CI et le certificat.

## 16 décembre 2026 — Lot 7H, diagnostic hors ligne

Base #424 certifiée `1e3146bd978609ab1441a92100f314168430da56`.
[Diagnostic et reprise](rq3-diagnostics.md). 34 tests ciblés réussis.
Recompte séparé des 48 reçus publiés contre le RTL. Aucun décalage
uniforme ne répare les 46 listes complètes. Dix contradictions historique
inconnu / valeur 2, deux troncatures. Aucune nouvelle génération, aucun
accès à 7E. Prochain contrôle proposé sur la grammaire de sortie avant
nouvelle expérience. Conserver FUT-AGENT-01 et PR16-BENCH-01.
Voir la PR pour la CI et le certificat du head final.

## 16 décembre 2026 — Lot 7G, calibration locale

Base [#423 certifiée](https://github.com/Antoine310/scientist_parseur/pull/423#issuecomment-7754069836)
`32a88a7a2d04438d61abf6c226324f61e46806ed`. [Protocole](rq3-local.md)
préenregistré au commit 8591121. 0,5B exclu après le 3/8 de #250.
Lanceur f55bf35. [#424 et reçus](https://github.com/Antoine310/scientist_parseur/pull/424#issuecomment-7754383938).
Qwen2.5-Coder-3B Q4_K_M local b13072 qualifié 8/8. Bloc public BCA
terminé, 48 essais, 46 évaluables, deux troncatures C. A/B/C donnent
4/0/2 réponses exactes sur 16 et zéro succès conjoint. 77 551 tokens
hors calibration. Recompte séparé des sorties et des lignes, 52 tests
ciblés réussis. Serveur de confiance avec restriction réseau uniquement.
Pour 7H examiner les citations hors fichier et les abstentions manquées
sans modifier les oracles. Conserver les dettes FUT-AGENT-01 et PR16-BENCH-01.
CI et certificat à consulter sur la PR pour le SHA final.
Aucun accès à la réserve 7E, aucun service payant ni fusion.

## 16 décembre 2026 — Lot 7F, répétition sans modèle

Base [#422 certifiée](https://github.com/Antoine310/scientist_parseur/pull/422#issuecomment-7753415080)
`0456b51664a1f1c9376cac168043e392fb3635f0`. Contrat bbf6c8e.
[Protocole et résultats 7F](rq3-dry-run.md). 45 tests ciblés réussis.
Six ordres sur les données publiques, 288 reçus contrôlés et rejetés
comme réponses par 7D. C préchargé représente 3,51 fois le volume de A
en octets. Bubblewrap indisponible pour les espaces de noms, filtre
seccomp contrôlé sur la sonde Linux. CI et audit à suivre sur la PR.
Aucune exposition de la réserve 7E aux sondes. Avant 7G, qualifier le
canal, les limites, l'isolation réelle et obtenir l'autorisation d'inférence.
Conserver FUT-AGENT-01, PR16-BENCH-01, les limites A–K et la suite différée #418.

## 16 décembre 2026 — Lot 7E, premier gel

Base [#421 certifiée](https://github.com/Antoine310/scientist_parseur/pull/421#issuecomment-7745128089)
`4684ad78c422bbff168fb2b1dadfc82fd7cfef13`, 50/50. Contrat du [lot 7E](rq3-reserved.md)
figé au commit fa3efdd. Huit familles synthétiques, 32 questions dont huit
abstentions, 8 192 transitions concordantes par simulateur. Reçu public
dans benchmarks/rq3-reserve-v1.json. Sources, oracles et banc hors dépôt.
39 tests ciblés réussis dont 22 du nouveau vérificateur. CI et certificat
à suivre sur la PR. Aucun modèle lancé ni fusion. Livrer le paquet privé
séparément au mainteneur. Revue indépendante et extension CPU encore ouvertes.
Tester la future orchestration 7F uniquement sur des données disjointes.

## 15 décembre 2026 — Lot 7D

[Notation du pilote](rq3-scoring.md) sur la base #420
`482524c87fa48f5bf2655982ff96214d366e2a00`. Les certifications
[#419](https://github.com/Antoine310/scientist_parseur/pull/419#issuecomment-7742916237)
et [#420](https://github.com/Antoine310/scientist_parseur/pull/420#issuecomment-7742917197)
confirment chacune 50/50 et les archives pré-fusion. Contrat 7D figé
avant implémentation au commit 45715d3. Verilator 5.040 rejoué,
132 observations, quatre rapports identiques à #415. 17 tests ciblés
réussis dont neuf du correcteur. CI complète et audit à suivre sur la PR.
Aucune inférence. Les cas synthétiques publics restent exclus du futur
corpus indépendant 7E. Préserver les limites A–K, la séparation entre
observation et preuve, les résultats négatifs et la suite différée #418.

## 15 décembre 2026 — Lot 7, accès modèles

Suite de #419 (`3840b8573d9ab75eafd9bc88cd58225805d5e335`), CI parente en cours lors de la rédaction.
[Inventaire hors ligne](rq3-model-access.md) et huit tests ciblés réussis.
Archive b13072 et poids Qwen Coder 0.5B vérifiés, 3B limité aux métadonnées.
Aucun modèle qualifié pour l’évaluation finale. Aucun appel de génération.
CI et contrôle d’archives à suivre sur cette PR. Prochaine étape 7D,
notation indépendante des réponses, avant gel du corpus et toute inférence.

## 15 décembre 2026 — Lot 7C

Base intégrée `46caa134e00ea9f50bb59f0e41407214f4a7de7f`. [Accès au pilote](rq3-access.md)
vérifié sur quatre variantes, deux serveurs MCP et 44 fichiers identiques à #416.
Cinq tests ciblés réussis. Écart initial de borne de littéral corrigé dans
le nouvel oracle. CI et audit à suivre sur la PR. Aucun changement de workflow
ni inférence. Inventaire des modèles puis notation et corpus réservé à préparer.
La consultation unifiée #418 reste distincte. Dettes A–K et limites #417 conservées.

## 2 décembre 2026

La #146 est certifiée post-fusion sur `69e6a7409ea7f2d55ae4813b554da8b352fb7286`, arbre `5e09399bbfc1eed2d4d83cbbfde99fd800862a94`, avec 50/50 jobs sur le [run 46914368986](https://github.com/Antoine310/scientist_parseur/actions/runs/46914368986). Les archives 15622823939 et 15624548182 ont été contrôlées par CRC et SHA256. L'audit indépendant a reconstruit 18 occurrences, 30 reçus et l'union des 34 producteurs historiques, 98/98 ALU et 384/384 cœur. Les 39 résumés formels archivés donnent `passed`. La [certification permanente #146](https://github.com/Antoine310/scientist_parseur/pull/146#issuecomment-7350808522) consigne les empreintes et les limites.

Le [contrat #147](omitted-enum-mux-pr147.md) couvre les cinq conditions de mux enum du véritable cœur, avec 70 valuations locales. Il préserve les pointeurs dans l'AST exact et les reçus de contrôle syntaxique. Les sept arguments d'appel, le pattern structuré, les cinq cibles refusées et les 2 594 occurrences sans syntaxe de sélection restent au registre. La [roadmap A–K](roadmap-after-pr125.md) conserve les chantiers de composition sémantique, contrôle, temporalité, validation sur le RTL, simulation ISA, généralisation et évaluation IA. Les preuves et incidents antérieurs restent dans le [backlog](rtlprep-backlog.md) et l'[historique CI](ci-history.md).

Les brouillons peuvent être empilés sur des branches distinctes. Enregistrer pour chaque certification la paire base/head, le SHA réellement testé et le SHA du run Actions. Si une base ou une branche précédente évolue, revalider la PR dépendante sur la nouvelle paire. Chaque fusion requiert un accord explicite et sa validation post-fusion. Les commentaires de PR consignent les SHA, rapports et résultats obtenus au fil de l'exécution.

## Jalon #147 publié et #148 en préparation

La [#147](https://github.com/Antoine310/scientist_parseur/pull/147) est ouverte en brouillon sur `8f42130f1c5e175fceb0e311094bf99027b2d9c8`, base `69e6a7409ea7f2d55ae4813b554da8b352fb7286`. Le Cloud a exécuté 17 tests ciblés, 3 423 pour la suite, l'élaboration du cœur, les 512 vecteurs simulés sur fixture et les huit requêtes Z3. Le [run 46919658243](https://github.com/Antoine310/scientist_parseur/actions/runs/46919658243) était en cours à ce jalon. L'audit CI et sa certification restent à consigner.

La [#148](omitted-selected-casts-pr148.md) part de cette branche. Le producteur initial a été rejoué sur l'archive #146 avec deux candidats et cinq refus parmi les sept arguments d'appel. À ce jalon, le runner, les tests, la simulation et les preuves de la #148 restent à construire. Chaque mise à jour est poussée sur sa branche de brouillon. Aucune fusion n'est prévue pendant cette phase de travail.

## Jalon de validation locale #148

La [#148](https://github.com/Antoine310/scientist_parseur/pull/148) est ouverte en brouillon sur la branche de la #147. Premier commit `1ffd9adb6dec7a8f0cd5391fde774c12ec59aedd`. Le runner retrouve deux candidats et cinq refus sur la nouvelle élaboration du cœur et compare exactement le rapport frère PR146. La suite Cloud donne 10 tests ciblés et 3 433 au total, 131 104 reconstructions binaires par corpus, 1 024 vecteurs de fixture et 2 048 sorties en simulation, 2 résultats UNSAT et 3 témoins SAT sur modèles. Les rapports locaux sont `reports/pr148/run-8s212io4/summary.json` et `reports/pr148-formal/run-a9ogxi3x/summary.json`. Le premier rejeu exploratoire refusait les deux sites car il comparait le domaine de `shape` à un nom de type. Le code compare désormais les deux domaines booléens attendus et les tests couvrent un changement de domaine. La CI du head contenant les validations reste à effectuer à ce jalon.

Le prochain site étudié est mult 312, un décalage arithmétique qui applique `$signed` à `dot_short_result[31:15]` avant décalage par `clpx_shift_i`, puis tronque à 16 bits. Le contrat devra prouver la composition des coordonnées et conserver séparément les quatre appels à l'intérieur des compositions arithmétiques, le pattern structuré et les cibles refusées.

## Jalon initial #149

La [#148](https://github.com/Antoine310/scientist_parseur/pull/148) a publié le jalon de validation locale sur `66839e527357fe0193b4ad0d0614f8f888155837`. La CI initiale du premier commit a été annulée par GitHub au profit du [run 46921232737](https://github.com/Antoine310/scientist_parseur/actions/runs/46921232737) sur ce nouveau head. L'audit reste en attente.

La [#149](omitted-selected-shift-pr149.md) part de ce head et couvre le décalage du site mult 312. Rejeu exploratoire de l'archive #146, un candidat, quatre choix, 64 positions et un refus au site mult 114. Tests, fixture, runner, formel et CI de ce nouveau contrat restent à construire. Les autres dettes historiques et les axes A–K restent au backlog.

## Certification #147 et validation locale #149

La [certification pré-fusion #147](https://github.com/Antoine310/scientist_parseur/pull/147#issuecomment-7351393850) fixe l'état du brouillon `8f42130f1c5e175fceb0e311094bf99027b2d9c8`. CI 46919658243 à 50/50, archives 15627997159 et 15626976805 auditées. 140 valuations reconstruites, les quatre témoins Z3 recalculés. Le brouillon reste ouvert.

La [#149](https://github.com/Antoine310/scientist_parseur/pull/149) est empilée sur `66839e527357fe0193b4ad0d0614f8f888155837`. La validation locale a exécuté 9 tests ciblés, 3 442 pour la suite, 524 288 reconstructions par corpus, 304 vecteurs de fixture et 7 requêtes Z3. Le runner a confirmé le reçu PR146 et le refus explicite de la concaténation au site 114. Rapports `reports/pr149/run-6xvr875f/summary.json` et `reports/pr149-formal/run-0wy7cdk4/summary.json`. La CI et l'audit restent à constater sur le head publié.

## Jalon initial #150

La [#150](omitted-selected-sums-pr150.md) part de la #149 validée localement sur `17b6e9c5a8668cf412307052b9c32d077f734f04`. Le rejeu du producteur des sommes modulaires sur l'archive #146 admet les sites mult 271 et 305, 259 positions d'opérandes. L'oracle, les tests, la simulation, le formel et la CI de ce nouveau contrat restent à établir. Après ces deux sites, les compositions du multiplicateur aux lignes 108 et 114 restent ouvertes, avec le champ de pattern structuré et les cinq cibles refusées.

## Certification #148 et validation locale #150

La [certification pré-fusion #148](https://github.com/Antoine310/scientist_parseur/pull/148#issuecomment-7351580931) fixe le brouillon `66839e527357fe0193b4ad0d0614f8f888155837`, CI 46921232737 à 50/50. Archives 15630330526 et 15629150326 auditées, 262 208 reconstructions et trois témoins SAT recalculés. La #149 est en attente d'audit au [run 46922424492](https://github.com/Antoine310/scientist_parseur/actions/runs/46922424492).

La [#150](https://github.com/Antoine310/scientist_parseur/pull/150) a passé 10 tests ciblés, 3 452 dans la suite, les 3 250 combinaisons par corpus, les 512 stimuli simulés et les cinq requêtes Z3. Le premier test négatif de largeur attendait un diagnostic de layout alors que le contrôle de largeur du cast intervient avant. Les deux refus sont testés séparément sur la version validée. Rapports `reports/pr150/run-ytdqv65f/summary.json` et `reports/pr150-formal/run-vfxhqftu/summary.json`. La CI et l'audit du head restent à constater.

## Jalon initial #151

La [#151](omitted-signed-concats-pr151.md) part de la #150 validée localement sur `37ea864a35db7520c69390a731e986f5ab04ff15`. Le rejeu de l'archive #146 retrouve les sites mult 108 et 114 qui complètent le lot des sept arguments d'appel. À ce jalon, le producteur et le contrat sont sauvegardés, la validation indépendante et la CI restent à effectuer. Le champ de pattern structuré et les cinq cibles refusées sont toujours au backlog.

## Certification #149 et validation locale #151

La [certification pré-fusion #149](https://github.com/Antoine310/scientist_parseur/pull/149#issuecomment-7351691206) fixe le brouillon `17b6e9c5a8668cf412307052b9c32d077f734f04`. CI 46922424492 à 50/50, archives 15630336214 et 15629810356 auditées, 1 048 576 reconstructions et trois témoins SAT recalculés. La #150 attend son audit sur le [run 46923954065](https://github.com/Antoine310/scientist_parseur/actions/runs/46923954065).

La [#151](https://github.com/Antoine310/scientist_parseur/pull/151) a validé localement 8 tests ciblés et 3 460 dans la suite complète, 4 096 vecteurs simulés, 8 192 sorties et cinq requêtes Z3. Rapports `reports/pr151/run-_iqz501s/summary.json` et `reports/pr151-formal/run-sr5g79v6/summary.json`. Les sept arguments d'appel et les cinq conditions de mux disposent maintenant de modèles locaux dans les brouillons empilés. La #151 attend sa CI et son audit. Le pattern structuré est le dernier des 13 sites de la porte historique à caractériser. Les cinq cibles refusées et les 2 594 occurrences sans syntaxe de sélection suivent des contrats distincts.

## Jalon initial #152

La [#152](omitted-structured-pattern-pr152.md) part de la #151 validée localement sur `e0ed00a64d55dec369195c1f2e892467e844066f`. Le rejeu de l'archive #146 confirme les six champs et sept positions du pattern CSR au site 954, avec les identités de membre et les localparams corroborés. Le code et le contrat sont sauvegardés. La validation indépendante, les tests, la simulation, les modèles formels et la CI restent à construire.

## Jalon de validation locale #152

La [#152](https://github.com/Antoine310/scientist_parseur/pull/152) a passé 8 tests ciblés, 3 468 dans la suite, 256 reconstructions (128 par corpus), 512 contrôles de fixture et quatre requêtes Z3. Le runner compare les mêmes empreintes d'entrée et retrouve 13/13 sites uniques dans l'union #147–#152, avec le rapport frère PR146 identique. Rapports `reports/pr152/run-2gi79oio/summary.json` et `reports/pr152-formal/run-vtf755a7/summary.json`. La CI et l'audit du head restent à constater.

La #150 et la #151 sont en cours de validation sur les [runs 46923954065](https://github.com/Antoine310/scientist_parseur/actions/runs/46923954065) et [46925147470](https://github.com/Antoine310/scientist_parseur/actions/runs/46925147470). Les autres dettes appartiennent aux cinq cibles refusées, à la migration du walker et aux axes A–K. Pour les cibles, repartir des trois accès membre et des deux cibles nommées de l'archive PR146. Les chantiers PR107/108 documentent le recouvrement historique à vérifier avant toute nouvelle carte de bits.

## Jalon #153

La [réconciliation #153](omitted-target-reconciliation-pr153.md) part de la #152 validée localement sur `ae29acf217414af98fb2b5316ad547eabbe0d87b`. Les preuves historiques des cinq cibles CSR concordent avec les reçus PR146 sur la même référence. Le nouveau rapport lie trois positions de membres et 33 positions NBA historiques, avec zéro nouvelle position. Rejeu local `reports/pr153/run-g5vdmyzc/summary.json` réussi. CI et audit du head restent à constater.

Le prochain chantier peut réutiliser ces rapports pour un premier canal de consultation des occurrences hors flat, attaché à l'empreinte d'élaboration, avec refus et catégories d'évidence explicites. Les 2 594 sites sans sélection, la migration du walker, la faisabilité des gardes, la composition intercycle, X/Z et les autres dettes A–K restent ouverts.

## Certifications #150–#151 et jalon #154

- La [certification #150](https://github.com/Antoine310/scientist_parseur/pull/150#issuecomment-7352058819) rattache 50/50 jobs au head `37ea864a35db7520c69390a731e986f5ab04ff15`. Archives 15628919208 et 15630561740 auditées. 6 500 évaluations et trois témoins recalculés. La demande manuelle de dispatch a répondu avec succès sans run manuel visible lors du contrôle. La certification s'appuie sur le run automatique 46923954065.
- La [certification #151](https://github.com/Antoine310/scientist_parseur/pull/151#issuecomment-7352167130) rattache 50/50 jobs au head `e0ed00a64d55dec369195c1f2e892467e844066f`, run 46925147470. Archives 15632580138 et 15630169276 auditées. 2 080 évaluations et trois témoins recalculés.
- La [#152](https://github.com/Antoine310/scientist_parseur/pull/152) attend sa certification au [run 46926417481](https://github.com/Antoine310/scientist_parseur/actions/runs/46926417481). La [#153](https://github.com/Antoine310/scientist_parseur/pull/153) a passé 9 tests ciblés et 3 477 au total. Le mode exact des rapports frères a aussi été vérifié sur l'archive #146, `reports/pr153-archive/run-i536nt6y/summary.json`.
- Le [catalogue #154](omission-knowledge-pr154.md) part de la #153 sur `d0c5acd072b219a243057fc49fc93427018538bb`. Il conserve les huit rapports natifs et relie 18 occurrences, avec 13 candidats locaux, cinq liaisons historiques et six refus de périmètre. Huit tests ciblés, 3 485 tests au total et runner `reports/pr154/run-4_j8iqwj/summary.json` réussi. Les premiers tests synthétiques utilisaient des pointeurs hors du préfixe `/design/members/`. Les fixtures ont été corrigées. CI et audit à constater.

La consultation de ce catalogue est le prochain jalon des axes C et H. Les reçus locaux et candidats NBA gardent leurs propres contrats. Le travail de composition de l'axe D reste ouvert.

## Reprise #155

La [consultation #155](omission-query-pr155.md) s'appuie sur le catalogue versionné du head #154 `3b2c09a752370068a134b3003695edbbcd89878b`. Une commande CLI et l'outil MCP optionnel exposent les résultats par instance, pointeur AST et statut, avec des pages bornées. L'outil reçoit des filtres et jamais de chemin. Validation Cloud, 16 tests ciblés, 3 493 tests au total et sept réponses identiques par API, CLI et MCP dans `reports/pr155-final/run-npqbusj2/summary.json`. Le verdict CI et l'audit du head restent à constater.

Les [certifications #152](https://github.com/Antoine310/scientist_parseur/pull/152#issuecomment-7359298712), [#153](https://github.com/Antoine310/scientist_parseur/pull/153#issuecomment-7359296713) et [#154](https://github.com/Antoine310/scientist_parseur/pull/154#issuecomment-7359300246) établissent 50/50 jobs sur chaque head et consignent les audits ZIP/CRC/SHA256. L'audit indépendant du catalogue #154 reproduit les digests compacts en conservant l'ordre des clés des rapports, comme le format de publication. Les statuts historiques du flat sont préservés.

## Sous-inventaire #156

La [PR155](https://github.com/Antoine310/scientist_parseur/pull/155) a été publiée sur `4ac6a7e60d7eb8650fdb55de259df974c9cc9573`. Sa CI est le [run 46974604060](https://github.com/Antoine310/scientist_parseur/actions/runs/46974604060). Le [sous-inventaire #156](non-selection-inventory-pr156.md) reprend les 2 594 occurrences sans syntaxe de sélection sur le cœur et les 133 de l'ALU. Le rejeu local est `reports/pr156/run-pna0ckmz/summary.json`, avec 8 tests ciblés et 3 501 au total. Les CI et audits du jalon restent à constater.

Les plus grandes familles du cœur sont les littéraux et noms après relevé des conversions extérieures. Ce résultat donne une base pour choisir des contrats locaux de valeur et de liaison exactes. Les analyses de contexte, les conversions, la composition intercycle et la migration du walker restent ouvertes.

## Valeurs locales #157

Les [certifications #155](https://github.com/Antoine310/scientist_parseur/pull/155#issuecomment-7359553444) et [#156](https://github.com/Antoine310/scientist_parseur/pull/156#issuecomment-7359598702) attestent 50/50 jobs sur leurs heads et l'audit des archives. La [#157](non-selection-literals-pr157.md) part de la #156 `03601ab780477a334fca1da70368458f02701555`. Le rejeu local `reports/pr157/run-40ge2dyx/summary.json` confirme 1 131 valeurs locales du cœur et 31 de l'ALU, avec 24 refus sur le cœur, 15 tests ciblés, 3 516 au total et six contrôles en simulation. La CI et l'audit du head restent à constater.

Le relevé indépendant de l'archive #156 indique aussi 725 formes AST de copie directe entre deux noms de type sérialisé identique dans le cœur et 43 dans l'ALU. Ce nombre sert de point de départ à un contrôle de résolution des cibles et sources. Les formes avec conversion ou types différents restent ouvertes.

## Copies directes #158

La [PR157](https://github.com/Antoine310/scientist_parseur/pull/157) est empilée sur la #156. La [#158](non-selection-copies-pr158.md) part de son head `89aec7689686ef5813b365ca1d6c6ef1bfa4d914`. Le rejeu local `reports/pr158/run-065_t2q1/summary.json` admet 384 copies sur le cœur et 37 sur l'ALU, soit 6 702 et 867 paires. Validation Cloud, 11 tests ciblés, 3 527 au total, 256 valeurs binaires simulées et 513 vérifications. Les CI et audits du jalon restent à constater.

Le relevé des déclarations identifie 250 références à des localparams directs de `cv32e40p_pkg` dans les 252 refus liés à une source non résolue comme signal. Il motive un lot séparé avec preuve de déclaration, d'initialiseur et de valeur locale. Les autres refus, la composition de contexte et les contrats temporels restent ouverts.

## Constantes de package #159

La [PR158](https://github.com/Antoine310/scientist_parseur/pull/158) est publiée au head `c2e33c618e17f6213cb078054c178de311add476`. La [#159](non-selection-package-pr159.md) part de ce head et confirme, dans `reports/pr159/run-2qq8ozlr/summary.json`, 250 valeurs binaires locales du cœur et deux refus de paramètres d'instance. Le rejeu concorde avec le rapport frère #158. Validation Cloud, 11 tests ciblés, 3 538 au total et six vérifications en simulation. Les audits CI viennent après la publication des heads.

Les trois contrats #157–#159 s'appuient sur le sous-inventaire #156. Les admissions sont attachées aux mêmes pointeurs d'occurrences. Les répétitions entre modèles, les refus hérités et les formes encore hors contrat doivent rester distingués lors d'un rapprochement futur. Les parties du census avec conversion de largeur ou de signe, les types agrégés et la composition des contextes restent ouverts.

## Certifications et reprise après la #159

| Brouillon | Head testé | CI | Archives auditées | Certification |
|---|---|---|---|---|
| #157 | `89aec7689686ef5813b365ca1d6c6ef1bfa4d914` | [46995297672](https://github.com/Antoine310/scientist_parseur/actions/runs/46995297672) · 50/50 | 15667890393, 15667268871 | [7362298180](https://github.com/Antoine310/scientist_parseur/pull/157#issuecomment-7362298180) |
| #158 | `c2e33c618e17f6213cb078054c178de311add476` | [46995987422](https://github.com/Antoine310/scientist_parseur/actions/runs/46995987422) · 50/50 | 15668360404, 15666418116 | [7362373217](https://github.com/Antoine310/scientist_parseur/pull/158#issuecomment-7362373217) |
| #159 | `7d95a68cb7f45f0fcf07dfe18f653c606ee6dca2` | [46996530901](https://github.com/Antoine310/scientist_parseur/actions/runs/46996530901) · 50/50 | 15667736848, 15667955702 | [7362465826](https://github.com/Antoine310/scientist_parseur/pull/159#issuecomment-7362465826) |

L'audit indépendant des archives a reproduit les oracles par occurrence et vérifié les rapports, les entrées et le XML de simulation. Le rapprochement sur les mêmes AST établit des admissions disjointes sur 1 765 des 2 594 occurrences du cœur et 68 des 133 de l'ALU dans le sous-inventaire #156. Les 829 occurrences du cœur et 65 de l'ALU encore hors de ces trois contrats restent à analyser. Parmi les refus #159, deux paramètres d'instance attendent un contrat distinct. Les conclusions sont locales au site. La faisabilité des gardes, la temporalité et les axes D–K restent au backlog. Les trois PR sont empilées en brouillon. Le contrôle final de `main` donne `69e6a7409ea7f2d55ae4813b554da8b352fb7286`.

Le relevé préparatoire suivant repart de l'AST PR80 dans l'[archive certifiée #156](https://github.com/Antoine310/scientist_parseur/pull/156#issuecomment-7359598702). Filtrer le rapport #156 sur `non_conversion_kind == "UnbasedUnsizedIntegerLiteral"`, suivre chaque pointeur `non_conversion_ast_path`, puis lire la tranche source `[source_column_start - 1:source_column_end - 1]` sur la ligne de début dans le RTL officiel du rejeu de référence. Les segments de chemin après `official_sources/` permettent d'identifier les fichiers épinglés. Tous les spans du lot sont sur une seule ligne.

Sur le cœur, le relevé retrouve 113 tokens source, dont 102 `'0` et un `'1` de type `logic` scalaire ou packed à une dimension, neuf `'0` packed multidimensionnels et un `'0` d'agrégat nommé. Sur l'ALU, il retrouve 14 tokens, dont 12 `'0` et un `'1` de type scalaire ou à une dimension, et un `'0` packed multidimensionnel. Ces comptes exploratoires orientent le futur contrat de remplissage binaire. L'implémentation, la validation des identités de destination, le gel de l'oracle complet, les fixtures et la CI de ce contrat restent à faire.

## Jalon #160 — population résiduelle et remplissages binaires

Le [contrat #160](non-selection-fill-pr160.md) reconstruit 829 reçus ouverts du cœur et 65 de l'ALU par différence des rapports #156–#159 sur les mêmes AST, index et graphes. Il caractérise 103 remplissages du cœur et 13 de l'ALU. Le résidu passe à 726 et 52. Rejeu Cloud `reports/pr160/run-49_a77f9/summary.json`, 14 tests ciblés, 3 552 tests au total et quatre contrôles en simulation. Les premières exécutions ont corrigé un décalage d'une ligne dans l'oracle de fixture et une empreinte inter-rejeu qui incluait le nom du dossier de run. L'oracle figé compare les couples pointeur/instance et vérifie les reçus complets sur les octets communs à chaque rejeu. CI et certification à constater sur le head publié.

## Jalon #161 — valeurs de membres enum directs

La #160 a été publiée en [brouillon](https://github.com/Antoine310/scientist_parseur/pull/160) sur `9e18fed21df5917bae983486355b7c202eb70164` et sa [CI 47002730950](https://github.com/Antoine310/scientist_parseur/actions/runs/47002730950) est en cours à ce jalon. Le [contrat #161](non-selection-enum-pr161.md) part de ce head et admet 270 références enum directes du cœur et quatre de l'ALU, soit 1 386 et huit positions de valeur. Le résidu passe à 456 et 48. Rejeu Cloud `reports/pr161/run-sruzye61/summary.json`, 9 tests ciblés, 3 561 tests complets et trois contrôles Verilator/cocotb. Le premier rejeu a recensé aussi deux casts d'observation volontairement refusés dans la fixture. La CI et l'audit #161 restent à constater.

Les deux paramètres d'instance refusés en #159 sont des localparams du CSR. `MTVEC_MODE` a un initialiseur littéral converti de même largeur. `MISA_VALUE` compose une expression binaire et dépend de la configuration élaborée. Les conversions enum vers packed de l'unité de décodage, les conditions, les opérations et les types agrégés restent des lots distincts.

## Jalon #162 — conversion enum vers base packed

La [#161](https://github.com/Antoine310/scientist_parseur/pull/161) est ouverte sur `6c2709998c5c5c6b0393b677382193dece6ee7ab`. Sa [CI 47003254934](https://github.com/Antoine310/scientist_parseur/actions/runs/47003254934) est en cours à ce jalon. Le [contrat #162](non-selection-encoding-pr162.md) part de ce head et admet 96 conversions locales du cœur sur 97 sites, soit 330 positions. Le résidu est de 360 pour le cœur et 48 pour l'ALU. Le rejeu Cloud `reports/pr162/run-fczjj_gi/summary.json` donne deux vérifications de simulation, 7 tests ciblés et 3 568 tests complets. La preuve Yosys SAT sur le RTL de la fixture est passée dans `reports/pr162-formal/run-rdkxqtws/summary.json`, avec requête complémentaire UNSAT et contre-exemple mutant `select_i=1`. CI et audit à constater sur le head publié.

Le refus #162 isole un élargissement de mot de 16 à 32 bits. Le résidu #157 garde aussi les conversions de littéraux à largeur différente et les chaînes mixtes. Les prochains contrats devront vérifier le signe et la position des zéros et conserver les cas ambigus en refus motivé.

## Jalon #163 — changements directs de largeur

Les certifications [#160](https://github.com/Antoine310/scientist_parseur/pull/160#issuecomment-7363329869) et [#161](https://github.com/Antoine310/scientist_parseur/pull/161#issuecomment-7363400286) attestent 50/50 sur chaque head et l'audit indépendant des archives. La [#162](https://github.com/Antoine310/scientist_parseur/pull/162) est ouverte au head `505c75981fcd05410f72122a5525596276f766ed`, [CI 47003839861](https://github.com/Antoine310/scientist_parseur/actions/runs/47003839861) en cours à ce jalon.

Le [contrat #163](non-selection-resize-pr163.md) part de ce head et établit deux valeurs élargies et un élargissement de signal sur le cœur, avec onze refus. Le résidu est de 357 sites cœur et 48 ALU. Rejeu Cloud `reports/pr163/run-j_66uod3/summary.json`, huit tests ciblés, 3 576 tests complets et 256 contrôles de simulation sur 64 vecteurs. Yosys SAT sur le RTL de la fixture a donné UNSAT et un témoin mutant avec le signe à 1 dans `reports/pr163-formal/run-g5itp9e8/summary.json`. Le premier rejeu a établi que le cas mixte est sérialisé en deux conversions. La fixture vérifie le maintien de cette chaîne hors du lot direct et les tests conservent le refus du signe mixte à une étape. CI et audit à constater sur le head publié.

## Reprise #164 — négations directes

Les PR147–163 sont toutes fusionnées et [certifiées](https://github.com/Antoine310/scientist_parseur/pull/163#issuecomment-7376983617), main `dbed115728e47c6113f19b0eb951abd7915b77d0`, arbre identique au head #163 validé localement (3576 tests). 850 jobs pré-fusion et 850 post-fusion réussis. Reprise avec une seule PR en brouillon. Le relevé indépendant de l'archive finale 15711856980 identifie 18 formes unaires cœur et 7 ALU dans le résidu 357/48. Le [contrat #164](non-selection-inversion-pr164.md) vise 15 et 5 négations directes, avec refus explicites des compositions. Les attentes ne sont pas encore des résultats d'exécution. CI, tests locaux et audit à constater. Dette PR164-INVERSION-SCOPE-01; autres axes A–K et dettes maintenus. Aucune fusion automatique.

## Reprise #165 — portes binaires directes

#164 fusionnée sur main `5867efc98e9ceb6af86367e89e42e4416364c776` (arbre pré-fusion identique), [CI 50/50 et contre-audit](https://github.com/Antoine310/scientist_parseur/pull/164#issuecomment-7379081316), [local 13 ciblés, 3579 passed et 10 skipped](https://github.com/Antoine310/scientist_parseur/pull/164#issuecomment-7381312635), simulations/formel réussis. CI post-fusion #164 [47125782396](https://github.com/Antoine310/scientist_parseur/actions/runs/47125782396) à certifier. Union 2252/2594 cœur, 90/133 ALU, résidus 342/43. Le [contrat #165](non-selection-binary-gate-pr165.md) vise 25 admissions cœur et six ALU sur 30/6 formes directes, résidus attendus 317/37, avec cinq refus. Attentes exploratoires, pas encore validées en exécution. Dette PR165-GATE-SCOPE-01; autres axes et dettes maintenus. Une seule PR brouillon, aucune fusion automatique.

## Reprise #166 — multiplexeurs conditionnels directs

#165 définitivement [clôturée](https://github.com/Antoine310/scientist_parseur/pull/165#issuecomment-7382533278), main `4c4a21f52ca17d59ee814f1c6d9b639968ffc828`, arbre identique au head certifié, CI pré et post 50/50, local 3595 passed + 10 skipped, 16 ciblés. Union 2277/2594 cœur, 96/133 ALU, résidus 317/37. Relevé indépendant de l'archive finale 15737647268 : 42/7 formes conditionnelles à deux branches nommées, 32/6 à trois noms directs. Le [contrat #166](non-selection-mux-pr166.md) vise 12/6 admissions et 270/161 coordonnées, 20 refus cœur, attentes à confirmer en CI. Dette PR166-MUX-SCOPE-01, PR164-INVERSION-SCOPE-01 et PR165-GATE-SCOPE-01 maintenues avec toutes autres dettes et axes A–K. Protocole ciblé sans revalidation locale exhaustive systématique; pas de fusion automatique.

## Reprise #167 — arithmétique modulaire directe

#166 définitivement [clôturée](https://github.com/Antoine310/scientist_parseur/pull/166#issuecomment-7383448909), main `f2772b6ec26f3bad177e1e105ee5b0260ce90740`, arbre identique au head, CI pré et post 50/50, local 15 ciblés. Union 2289/2594 cœur, 102/133 ALU, résidus 305/31. Relevé indépendant de l'archive finale 15744716794 : 15/2 formes arithmétiques directes. Le [contrat #167](non-selection-arithmetic-pr167.md) vise 15/2 admissions, 273/37 coordonnées, attentes à confirmer en CI. Dette PR167-ARITHMETIC-SCOPE-01 et autres dettes/axes A–K maintenus. Validation ciblée et aucune fusion automatique.

## Jalon #168 — multiplexeurs à branches littérales

Le socle est `2fb928542ae7d834189417a412613a3824b02361`, [#167 certifiée post-fusion](https://github.com/Antoine310/scientist_parseur/pull/167#issuecomment-7384157100), CI 47143800349, archives 15745892896 et 15745761647. Le [contrat #168](non-selection-literal-mux-pr168.md) part de l'archive scientifique certifiée et fige l'oracle des multiplexeurs à garde nommée avec une ou deux branches littérales. Rejeu Cloud confirmé, 12/17 sites et 81 coordonnées cœur, 2/2 et 38 ALU. Les cinq refus cœur restent présents. Les résidus deviennent 278 et 27, empreintes `4f1c7b2533233e048ac9120bb5f9d9c462c6273528d1b83cd98bd1b18ffa4915` et `bc32537b1dc511ef3c66c6c98843993219233263de63e43b0796bb58b7df415b`.

Validation locale, 10 tests ciblés, 194/84 comparaisons de mot cœur/ALU, 96 contrôles sur 32 vecteurs de fixture et preuve Yosys SAT de la fixture réussie avec témoin mutant `select_i=1`. Rapports locaux `/workspace/work/pr168-local/member/run-34yrxi8g/summary.json` et `/workspace/work/pr168-local/formal/run-r1_vje1i/summary.json`. La suite complète est exécutée par la CI sur le head publié. Le contre-audit CI et sa certification restent à constater à ce jalon. Une seule PR active.

## Préparation du prochain contrat — compositions booléennes scalaires

La branche de préparation part du head #168 `dc51412b58e19cd4a2cd7e8ea31dea4ba6496637`. Le relevé indépendant vise les arbres de deux opérateurs ou plus, avec feuilles nommées, opérateurs logiques ou bit à bit AND/OR, XOR et négations, et une largeur scalaire `logic` à chaque nœud. Sur le résidu local #168, il repère 33 formes cœur, dont cinq non scalaires, et deux formes ALU non scalaires. Les 28 formes cœur restantes comportent 18 affectations continues, quatre bloquantes dans `AlwaysComb` et six NBA. Le contrat local devra conserver le site d'évaluation du RHS et le statut NBA. L'exécution et le devenir de la valeur au cycle restent à établir.

L'[oracle préparatoire](../scripts/oracle_non_selection_scalar_trees.py) dérive 908 valuations binaires par opérations sur ensembles de bits, indexées par les noms uniques des feuilles. Son empreinte cœur est `00ab1970c41feee179b0b889ed5722c6d88f6e798dd3116864e1b37b1ff24ac3`. La soustraction projetée laisse 250 sites cœur et 27 ALU. L'oracle a été exécuté sur les octets d'entrée certifiés #167 et les rapports locaux #168. L'identité des déclarations et l'admission finale restent à vérifier par le futur producteur, puis par fixture, simulation et CI. La #168 est la seule PR active.

## Certification pré-fusion #168

La [certification permanente #168](https://github.com/Antoine310/scientist_parseur/pull/168#issuecomment-7384636371) fixe le head `dc51412b58e19cd4a2cd7e8ea31dea4ba6496637` validé à 50/50 par le [run 47147287428](https://github.com/Antoine310/scientist_parseur/actions/runs/47147287428). Le gate de la suite Python donne 3 611 réussites et 32 ignorés. Les archives 15748881349 et 15746602160 ont passé le contrôle CRC/SHA-256. Le contre-audit indépendant retrouve toutes les nouvelles admissions, les coordonnées et les deux empreintes du résidu. Les cinq refus du cœur ont une garde de type `logic signed[31:0]`. Le XML et les verdicts Yosys SAT de la fixture concordent. `main` est à `2fb928542ae7d834189417a412613a3824b02361`. La validation post-fusion relève du futur jalon de fusion, la #168 étant ouverte en brouillon.

L'oracle préparatoire des compositions scalaires a ensuite été rejoué sur l'archive CI auditée 15748881349. Les 908 valuations et les résidus projetés concordent. Le dépôt contient l'oracle et le rapport de transmission sur la branche `rtlprep/preparation-compositions-scalaires`. Le producteur, la validation ciblée et l'ouverture de la prochaine PR restent à faire.

## Jalon #169 — tables booléennes scalaires locales

L'empilement reprend sur la #168 certifiée `dc51412b58e19cd4a2cd7e8ea31dea4ba6496637`. Le [contrat #169](non-selection-scalar-tree-pr169.md) confirme 28 admissions cœur et 908 valuations sur les octets CI #168, avec cinq refus cœur et deux refus ALU de type. Résidus 250 et 27, empreintes `3c014430559d44bdb0773d2c519b41f61c0a6b4dd4a45f756db39ba07438be82` et `bc32537b1dc511ef3c66c6c98843993219233263de63e43b0796bb58b7df415b`. Six RHS NBA sont caractérisés. Tests 8 ciblés, simulation 16 vecteurs/48 contrôles, Yosys SAT fixture avec témoin mutant `select_i=1`. Rapports Cloud `/workspace/work/pr169-local/member/run-5i9978t6/summary.json` et `/workspace/work/pr169-local/formal/run-2mqowmdg/summary.json`. La CI complète et le contre-audit restent à constater à ce jalon.

## Jalon #170 — comparaisons d'égalité directes

La [#169](https://github.com/Antoine310/scientist_parseur/pull/169) est empilée au head `005f76bb399117bf5f120c86795a813dfa01483f`, [CI 47188345962](https://github.com/Antoine310/scientist_parseur/actions/runs/47188345962) en cours à ce jalon. Le [contrat #170](non-selection-equality-pr170.md) réutilise le résidu #169 et établit six comparaisons cœur et deux ALU, dont une NBA cœur. Résidus 244 et 25, empreintes `2adc34c82bb8f4ae6c4e79879db6a5027f6e0b333f8e9157054b7fb65e75f430` et `1c599e15fa824aba65a40d2bb19a720d2dec0e62adcf41fbde3456dd9cbf93d3`. Rejeu `/workspace/work/pr170-local/member/run-1fasuvv8/summary.json`, sept tests ciblés, 512 vecteurs/2 560 contrôles de fixture. Yosys SAT fixture `/workspace/work/pr170-local/formal/run-asevgors/summary.json` avec témoin `select_i=1`. Le premier rejeu a corrigé une ligne de décalage dans l'oracle des sites de fixture. CI et certification à constater.

## Jalon #171 — multiplexeurs à garde comparée

La [#170](https://github.com/Antoine310/scientist_parseur/pull/170) est sur `4e0b2d6bf8048893f5b54e13529fc2df44067563`, [CI 47189148125](https://github.com/Antoine310/scientist_parseur/actions/runs/47189148125) en cours à ce jalon. Le [contrat #171](non-selection-compared-mux-pr171.md) admet 11 sites cœur et un ALU. Les résidus sont de 233 et 24, empreintes `3ac3e36b66b843111db57a10741c96a33e944f72948d2ec7ba9f3b26f241961b` et `c525abc7013fbc78a0f714fb37f319e4d186f51fc460b4316e62780dad7ef706`. Rejeu `/workspace/work/pr171-local/member/run-wmfc8n33/summary.json`, six tests ciblés, 512 vecteurs et 1 536 contrôles. Preuve Yosys SAT fixture `/workspace/work/pr171-local/formal/run-ylhjklms/summary.json` avec témoin mutant. Le contrôle NBA reste refusé. CI et certification à constater.

## Jalon #172 — compositions de prédicats

La [#171](https://github.com/Antoine310/scientist_parseur/pull/171) est sur `d52439651114989f9306538d1fc90f57f5cb54c8`, [CI 47189743296](https://github.com/Antoine310/scientist_parseur/actions/runs/47189743296) en cours à ce jalon. Le [contrat #172](non-selection-predicate-pr172.md) confirme 16 admissions cœur et six ALU. Résidus 217 et 18, empreintes `3d26c3dd78577ed50ab71b42719209eff0611bb72c8b4f8d58cb335c74317245` et `b109972edf93b2c22726a1f513943379f4589115b8b5dd72e304312bdefd1b94`. Deux NBA sur le cœur décrivent leur RHS seulement. Le premier rejeu a isolé quatre enum CSR de 12 bits hors du plafond général de huit bits. Le plafond de 16 bits est explicite et borné pour le nouveau canal, et l'oracle vérifie les noms générés des deux cibles `tmatch_*`. Les contrats précédents utilisent leur plafond initial.

Rejeu `/workspace/work/pr172-local/member/run-osls49a6/summary.json`, six tests ciblés et suite locale complète de 3 660 réussites et 10 ignorés après changement du helper enum partagé. Simulation 256 vecteurs et 768 contrôles. Yosys SAT fixture `/workspace/work/pr172-local/formal/run-1qfhxhau/summary.json` avec témoin mutant. CI et certification à constater.

## Jalon #173 — transferts enum directs

Les [certifications #169](https://github.com/Antoine310/scientist_parseur/pull/169#issuecomment-7390552694) et [#170](https://github.com/Antoine310/scientist_parseur/pull/170#issuecomment-7390551171) établissent 50/50 et le contre-audit indépendant pour chaque head. La [#172](https://github.com/Antoine310/scientist_parseur/pull/172) est sur `86a5f2cedb623e2e6ab7ce570dc64eb50efd9325`, [CI 47190832301](https://github.com/Antoine310/scientist_parseur/actions/runs/47190832301). Le [contrat #173](non-selection-enum-transfer-pr173.md) admet 32 sites cœur et deux ALU. Résidus 185 et 16, empreintes `e62f0539d8f4ca8bbfa5fef12724fa23dab443b484b2e95653d33b80449e12a7` et `319b9ca320eb0024467386df471e635e9d509a3c5f90964fefd6b9bfc679a66b`.

Rejeu `/workspace/work/pr173-local/member/run-vg6q55co/summary.json`, sept tests ciblés, deux vecteurs et huit contrôles de fixture. Preuve Yosys SAT `/workspace/work/pr173-local/formal/run-z1q4g9zu/summary.json` avec témoin mutant. Les quatre refus de structure cœur restent dans le résidu. CI et certification à constater.

## Jalon #174 — transferts packed sur deux axes

La [#173](https://github.com/Antoine310/scientist_parseur/pull/173) est sur `9755c02dad304ba6f3309b1e83a37f388ca19eb7`, [CI 47191720283](https://github.com/Antoine310/scientist_parseur/actions/runs/47191720283). Le [contrat #174](non-selection-packed-transfer-pr174.md) établit dix admissions cœur et une ALU. Résidus 175 et 15, empreintes `5804ca45b399eb595878625f62be774e71aede152b8bfcb0fada54d0419bf2b8` et `3bef3cf0220adefffb3e11bd2555775c5d698f87dae2232036e257750a391f74`. Rejeu `/workspace/work/pr174-local/member/run-2xgjgjla/summary.json`, six ciblés, 64 vecteurs et 256 observations. Preuve Yosys SAT fixture `/workspace/work/pr174-local/formal/run-19sgipxr/summary.json` avec témoin mutant. Les trois cibles membre restent en refus, la CI et le contre-audit restent à constater.

## Jalon #175 — multiplexeurs enum locaux

La [#171](https://github.com/Antoine310/scientist_parseur/pull/171#issuecomment-7390740789) est certifiée à 50/50. La [#174](https://github.com/Antoine310/scientist_parseur/pull/174) est sur `c7969a6b9895359b63fcd6e916ccc7e98a636211`, [CI 47192451997](https://github.com/Antoine310/scientist_parseur/actions/runs/47192451997). Le [contrat #175](non-selection-enum-mux-pr175.md) admet 13 mux cœur, 62 coordonnées et zéro site ALU. Résidus 162 et 15, empreintes `3b7a2d7ad2bccd6699211e22e5eb15d05018d049d251064677ad2ba70fc85916` et `3bef3cf0220adefffb3e11bd2555775c5d698f87dae2232036e257750a391f74`. Rejeu `/workspace/work/pr175-local/member/run-wa0cemxv/summary.json`, six ciblés, quatre vecteurs et huit contrôles. Preuve Yosys SAT fixture `/workspace/work/pr175-local/formal/run-d__oi2yx/summary.json` avec témoin mutant. CI et certification à constater.

## Jalon #176 — catalogue consolidé hors sélection

La [#175](https://github.com/Antoine310/scientist_parseur/pull/175) est sur `4437947c3540ba32ae69f338bbc9b72596d052b1`, [CI 47193150717](https://github.com/Antoine310/scientist_parseur/actions/runs/47193150717). Le [catalogue #176](non-selection-catalog-pr176.md) rapproche les rapports #156–175 et constate 2 432/2 594 admissions et 162 sites résiduels cœur, 118/133 admissions et 15 résiduels ALU. Il conserve 927 et 13 événements de refus, dont 74 et trois sites résiduels ont au moins un refus. Le rejeu `/workspace/work/pr176-final/member/run-rddsh20_/summary.json` et les quatre tests ciblés passent. Les empreintes de catalogue relevées par l'oracle indépendant sont `2f85d73f7ec012bccc1101acca9622621abef9b35c9730b70a520e625b42d475` et `afc720fc76e3ca6debb627079eb5ee48464680d1bb7723abb909450f883f3518`. CI et audit à constater. Les dettes, dénominateurs et preuves historiques gardent leurs périmètres.

## Jalon #177 — accès en lecture seule au catalogue

La [#176](https://github.com/Antoine310/scientist_parseur/pull/176) est sur `25670ef54abceaea9a3ee20c57385f155ececdc0`, [CI 47193620292](https://github.com/Antoine310/scientist_parseur/actions/runs/47193620292). Le [canal #177](non-selection-query-pr177.md) ajoute la CLI et MCP stdio pour les reçus, admissions, refus et empreintes de ce catalogue. Résidus 162 et 15. Les validations locales donnent 13 ciblés, 3 696 réussis et 10 ignorés après modification transversale, et dix réponses concordantes sur les trois interfaces. Rapports `/workspace/work/pr177-local/member/run-42w1mero/summary.json` et `/workspace/work/pr177-local/pytest.log`. Les erreurs attendues de pagination sont explicites, les couples d'index incompatibles sont refusés. CI et contre-audit à constater.

## Jalon #178 — contexte d'écriture des cibles enum

La [#177](https://github.com/Antoine310/scientist_parseur/pull/177) est sur `b9d658e1161717689d597d0aedddc30e783db8c2`, [CI 47194590290](https://github.com/Antoine310/scientist_parseur/actions/runs/47194590290). Le [rapport #178](enum-writer-context-pr178.md) lie les cibles de la #175 aux écritures directes observées dans le census #102 et au catalogue #176. L'oracle indépendant confirme 70 sites dans l'unique bloc combinatoire observé de `ctrl_fsm_ns` et un site continu de `csr_op_o`. Les lignes 627 et 1004 du contrôleur ont un reçu mais restent ouvertes. Le rejeu `/workspace/work/pr178-final/member/run-1ibew383/summary.json` et cinq tests ciblés passent. Le contrat porte sur les ancêtres syntaxiques. La temporalité, les priorités effectives et les autres dettes restent ouvertes. CI et contre-audit à constater.

## Jalon #179 — gardes composées des deux derniers RHS observés du contrôleur

La [#178](https://github.com/Antoine310/scientist_parseur/pull/178) est sur `f3719ed33c0715ceabfa007816b3f51eb26ee913`, [CI 47195434767](https://github.com/Antoine310/scientist_parseur/actions/runs/47195434767). Le [contrat #179](composed-enum-guards-pr179.md) établit deux nouveaux RHS cœur, 12 valuations, résidu 160 cœur et 15 ALU. Empreintes `84e9df855388b8686373b34d7b21b59833cb53a9f3adff79119cf0e9871c148f` et `3bef3cf0220adefffb3e11bd2555775c5d698f87dae2232036e257750a391f74`. Rejeu `/workspace/work/pr179-local/member/run-43s0h26i/summary.json`, 13 ciblés, 3 706 réussites et 10 ignorés, huit vecteurs et 16 observations. Preuve Yosys SAT fixture `/workspace/work/pr179-local/formal/run-22szi2h5/summary.json` avec témoin mutant. Les PR #176–178 restent des consommateurs du catalogue au périmètre #175 et n'ajoutent aucune admission. CI et contre-audit à constater.

## Jalon #180 — catalogue mis à jour avec les deux gardes composées

Les [certifications #172](https://github.com/Antoine310/scientist_parseur/pull/172#issuecomment-7390842194), [#173](https://github.com/Antoine310/scientist_parseur/pull/173#issuecomment-7391008759), [#174](https://github.com/Antoine310/scientist_parseur/pull/174#issuecomment-7391158672), [#175](https://github.com/Antoine310/scientist_parseur/pull/175#issuecomment-7391212947) et [#176](https://github.com/Antoine310/scientist_parseur/pull/176#issuecomment-7391211029) attestent 50/50 et le contre-audit indépendant. La [#179](https://github.com/Antoine310/scientist_parseur/pull/179) est sur `739979336e684fc4c8a6442d6c2a991a80631d75`, [CI 47196500922](https://github.com/Antoine310/scientist_parseur/actions/runs/47196500922).

La [réconciliation #180](non-selection-catalog-pr176.md#actualisation-180) ajoute le rapport #179 à la liste explicite des producteurs. Le rejeu `/workspace/work/pr180-local/member/run-8lyoykmm/summary.json` confirme 2 434/2 594 et 118/133 admissions. Résidus 160 et 15, empreintes `84e9df855388b8686373b34d7b21b59833cb53a9f3adff79119cf0e9871c148f` et `3bef3cf0220adefffb3e11bd2555775c5d698f87dae2232036e257750a391f74`. Dix-sept tests ciblés de catalogue et de consultation ont réussi. L'API du #177 charge le catalogue actualisé et retrouve les deux sites du contrôleur. La CI et l'audit restent à constater.

## Jalon #181 — relations syntaxiques entre écritures du contrôleur

La [#180](https://github.com/Antoine310/scientist_parseur/pull/180) est sur `3e0f334327b61c28431d9b12aace5085e292c139`, [CI 47196911641](https://github.com/Antoine310/scientist_parseur/actions/runs/47196911641). Le [rapport #181](writer-pair-relations-pr181.md) rapproche les 2 415 paires des 70 sites directs observés de `ctrl_fsm_ns`. Le rejeu confirme 2 213 relations de branches distinctes et 202 relations d'ordre si les deux sites s'exécutent, dont l'empreinte est `fb25ea3050098439a8d967955420c6dc7bb7c2a4b2b2c4229d3020d91a850fed`. Rejeu `/workspace/work/pr181-local/member/run-170cfnvu/summary.json` et cinq tests ciblés réussis. CI et audit à constater. Les 202 paires constituent un point de départ pour les oracles de co-exécution, puis pour les études de priorité et de temporalité.

## Reprise après #181

Les quatre certifications pré-fusion ont été publiées après contre-audit indépendant des archives et contrôle exact du tree et des deux parents du commit de test. Chaque CI totalise 50/50.

| PR | Head | Run | Archives scientifique et formelle | Certification |
| --- | --- | --- | --- | --- |
| #177 | `b9d658e1161717689d597d0aedddc30e783db8c2` | 47194590290 | 15770349051, 15767963675 | [7395589330](https://github.com/Antoine310/scientist_parseur/pull/177#issuecomment-7395589330) |
| #178 | `f3719ed33c0715ceabfa007816b3f51eb26ee913` | 47195434767 | 15770758448, 15769272062 | [7395595149](https://github.com/Antoine310/scientist_parseur/pull/178#issuecomment-7395595149) |
| #179 | `739979336e684fc4c8a6442d6c2a991a80631d75` | 47196500922 | 15771375822, 15769802885 | [7395590557](https://github.com/Antoine310/scientist_parseur/pull/179#issuecomment-7395590557) |
| #180 | `3e0f334327b61c28431d9b12aace5085e292c139` | 47196911641 | 15769964054, 15770738737 | [7395592787](https://github.com/Antoine310/scientist_parseur/pull/180#issuecomment-7395592787) |

La [#181](https://github.com/Antoine310/scientist_parseur/pull/181) est ouverte au head `0e0872ffac39d39661352caccca0502b5960f2f4`. Sa [CI 47227200317](https://github.com/Antoine310/scientist_parseur/actions/runs/47227200317) était en cours au début de la #182.

## Préparation #182 — gardes d'un case enum de tête

L'oracle de la #182 vient du code épinglé du contrôleur et de la déclaration des 16 valeurs de `ctrl_state_e`. Huit paires relient l'écriture initiale de la ligne 285 à une écriture directement sous le case externe. Sept items ont chacun un témoin binaire, et le bras par défaut en a seize, parmi les valeurs 16 à 31 encodables sur cinq bits. Les 194 autres paires ordonnées de la #181 restent ouvertes. Le périmètre est une invocation locale qui arrive au case avec une valeur définie de sélection. L'atteignabilité des états, les effets des écritures intermédiaires et la temporalité restent des dettes.

Une expérience Cloud préliminaire a piloté les 32 codes sur le véritable contrôleur avec Verilator 5.055, entrées à zéro et valeur courante forcée par un banc externe. Le RTL épinglé est intact. Le modèle a produit 32 valeurs de `ctrl_fsm_ns`. La comparaison instrumentée et archivée, le producteur de rapport et sa CI restent à construire.

## Jalon #182 — gardes binaires d'écritures dans un case enum

Le [contrat #182](writer-case-guards-pr182.md) qualifie 8 paires locales, avec 23 codes positifs et 194 paires ouvertes. Le rejeu complet du contrat, effectué sur les mêmes octets que les rapports locaux #178 et #181, est dans `/workspace/work/resume-audits/pr182/run-p78jwovt/summary.json`. Le véritable contrôleur épinglé a donné 32 contrôles de sélection et 23 contrôles de prochaine valeur réussis dans le banc externe sous Verilator 5.055. Dix-sept tests ciblés ont réussi. La suite locale complète n'a pas été relancée pour ce producteur autonome. CI et audit à constater.

Les dénominateurs du catalogue restent 2 434/2 594 cœur et 118/133 ALU, avec 160 et 15 sites résiduels. Le sous-inventaire des paires et le catalogue des RHS portent sur deux populations différentes. La prochaine étude peut traiter en priorité les paires où le seul contrôle supplémentaire est un test scalaire direct du même bloc. Elle devra vérifier la provenance et la stabilité des opérandes avant de composer des gardes. La simulation complète du CPU, l'oracle ISA, le formel à plus grande portée, CVA6/OpenTitan et l'évaluation MCP restent au programme A–K.

## Préparation #183 — composition avec un if scalaire

La [certification #181](https://github.com/Antoine310/scientist_parseur/pull/181#issuecomment-7395765910) a vérifié les archives 15785687316 et 15783933111 du [run 47227200317](https://github.com/Antoine310/scientist_parseur/actions/runs/47227200317), 50/50 sur `0e0872ffac39d39661352caccca0502b5960f2f4`. La [#182](https://github.com/Antoine310/scientist_parseur/pull/182), head `486e72f0f9a2b89d2cb2522585cc080879f27a88`, attend sa [CI 47228752148](https://github.com/Antoine310/scientist_parseur/actions/runs/47228752148).

Sur les 194 paires ouvertes, un relevé des octets élaborés a isolé huit paires dont le second site ajoute exactement un `if` au case de tête et dont le premier est direct dans le processus ou dans le même bras de case. L'[oracle source #183](../scripts/oracle_writer_nested_if_pr183.py) fixe sept prédicats locaux et 12 essais dirigés de la valeur suivante. La paire 285–958 dépend de `COREV_CLUSTER`. Son repli sur 0 dans cet AST demande une preuve d'identité du paramètre d'instance avant de qualifier le bras. Elle reste ouverte. Les sept prédicats attendus doivent conserver le point d'observation des scalaires à l'entrée du `if`. Le producteur, le banc, les tests et la CI restent à construire.

## Jalon #183 — case et un if scalaire évalués à leurs sites

Le [contrat #183](writer-nested-if-pr183.md) qualifie 7 des 194 paires ouvertes de #182 et en conserve 187. Il traite l'ordre conditionnel dans le même bras pour 1121–1146, en plus de six paires commençant par l'affectation initiale de la ligne 285. Il laisse explicitement ouvert le paramètre d'instance de la paire 285–958. Le rejeu `/workspace/work/resume-audits/pr183/run-zes1j3vb/summary.json` confirme les sept modèles, 72 lectures de contrôle et 12 lectures de prochaine valeur sur le véritable bloc sous Verilator 5.055. La suite locale donne 3 727 réussites et 10 ignorés et les 21 tests ciblés ont réussi. L'ancien scénario de banc #182 a été rejoué sur le banc commun étendu. La CI et le contre-audit du head publié restent à constater. Aucune fusion n'est engagée.

## Préparation #184 — gardes de paramètres d'instance

La [#183](https://github.com/Antoine310/scientist_parseur/pull/183) est publiée au head `354b34c167ec09b4ec7ac83c9910eb6b1f70e408`, [CI 47229601998](https://github.com/Antoine310/scientist_parseur/actions/runs/47229601998). Le [relevé source #184](../scripts/oracle_writer_parameter_guards_pr184.py) identifie trois gardes dans le périmètre des 187 paires ouvertes. Le `COREV_PULP` de la ligne 717 domine 19 sites. Le `COREV_CLUSTER == 1'b1` des lignes 952 et 992 domine trois autres sites. Le relevé recoupe 86 paires. Chaque exclusion à venir doit partir d'une déclaration d'instance et de ses liaisons exactes, avec le repli Slang à titre de corroboration. Les deux configurations doivent être distinguées par un banc dirigé. Implémentation, validation et CI restent à établir.

## Jalon #184 — paramètres d'instance exacts

Le [contrat #184](writer-parameter-guards-pr184.md) établit trois conditions de paramètres par provenance complète sous `cv32e40p_core.id_stage_i.controller_i`. Il exclut localement 86 des 187 paires encore ouvertes et conserve précisément les 101 restantes. Le rejeu `/workspace/work/resume-audits/pr184/run-m33np2ju/summary.json` lie les octets à #178 et #183, avec 150 reçus et 22 sites de preuve. Les quatre configurations du banc ont donné douze observations conformes sous Verilator 5.055. La suite intégrale Cloud donne 3 732 réussites et 10 ignorés, et les 26 tests ciblés réussissent. Les scénarios #182 et #183 ont été rejoués avec le modèle 0/0. CI et audit à constater.

Les 101 paires ouvertes se répartissent par bras de tête entre DECODE (80), FLUSH_WB (16), DBG_FLUSH (2), SLEEP (2) et FLUSH_EX (1). Les deux premiers concentrent les structures profondes et les cases imbriqués. Un premier contrat de composition peut isoler les gardes scalaires successives simples. Le catalogue des RHS reste à 2 434/2 594 cœur et 118/133 ALU. L'analyse de l'ordre complet, l'atteignabilité, les écritures indirectes et les axes E–K restent ouverts.

## Revalidation du banc #182–184 avec Verilator 5.040

La première [CI #182](https://github.com/Antoine310/scientist_parseur/actions/runs/47228752148) a donné 48/50, avec échec du job d'observation et du verdict. La distribution 5.040 a été vérifiée contre l'empreinte publiée `fbafc8ac98a43415bc8a1f9e381553ae9f4c143391ed72d63484bb8d9cebbe3a`. La compilation a reproduit les avertissements de recouvrement provoqués par le repli de cinq entrées constantes dans le banc. Les entrées sont maintenant pilotées à zéro à l'exécution, séparément. La correction est propagée dans les branches en brouillon. Les sources officielles et les valeurs attendues restent identiques.

Les trois replays corrigés passent sous Verilator 5.040 avec le compilateur et l'éditeur de liens présents dans le Cloud. Les traces sont dans `/workspace/work/resume-audits/pr182-corrected/run-7te77bwz/summary.json`, `/workspace/work/resume-audits/pr183-corrected/run-l9cwxycg/summary.json` et `/workspace/work/resume-audits/pr184-corrected/run-hqjov484/summary.json`. Les heads corrigés de #182 et #183 sont `853b9d8237267679415e5a48520cc24062597aad` et `6bc38ab9a6de15711ff5a8a2c3708827bc9e9165`. Les CI de ces heads et du prochain commit de transmission #184 sont à constater.

## Préparation #185 — chemins de plusieurs if scalaires

La [#184](https://github.com/Antoine310/scientist_parseur/pull/184) est empilée sur le #183 corrigé. Les 101 paires ouvertes ont été regroupées indépendamment à partir de leur premier case. L'[oracle source #185](../scripts/oracle_writer_if_chains_pr185.py) fixe cinq paires qui partent de la ligne 285 et traversent deux ou trois décisions scalaires nommées dans les bras SLEEP, DECODE et FLUSH_EX. Chaque décision possède son site de lecture. Les valeurs sont modélisées à ces sites, sous les hypothèses binaires du contrat. Les dépendances entre signaux locaux, dont `wake_from_sleep_o` et `debug_req_pending`, demandent une composition supplémentaire. Le producteur, le banc et la validation restent à réaliser.

## Jalon #185 — chemins de décisions scalaires et effets observables

Le [contrat #185](writer-if-chains-pr185.md) ajoute cinq chemins pour 24 valuations scalaires et conserve 96 paires ouvertes. Le cumul de la campagne donne 20 qualifications locales, 86 exclusions propres à l'élaboration et 96 paires ouvertes sur les 202 ordres conditionnels de #181. Le rejeu `/workspace/work/resume-audits/pr185/run-ycb5mcit/summary.json` valide dix stimuli, 90 contrôles, 20 effets observables et dix valeurs suivantes sous Verilator 5.040. Yosys SAT de fixture `/workspace/work/resume-audits/pr185-formal/run-2ulcm6ib/summary.json` concorde et trouve le témoin mutant. La suite Cloud compte 3 735 réussites et 10 ignorés. Les 29 tests ciblés ont réussi. La CI du head et l'audit sont à constater.

## Préparation #186 — les deux gardes composées de DBG_FLUSH

La [#185](https://github.com/Antoine310/scientist_parseur/pull/185) est publiée au head `c3a94ac89228a30a0090e3b3439bf0cd82beaf57`. L'[oracle source #186](../scripts/oracle_writer_composed_if_pr186.py) dérive la table indépendante pour les deux paires 285–1247 et 285–1251. La première condition est l'absence d'erreur de données. Le if suivant teste six valeurs scalaires. Parmi 64 valuations binaires à ce second point, 61 l'activent et trois activent le bras else. L'oracle de simulation cible les 128 combinaisons abstraites du prédicat et de l'erreur. Le producteur, le banc étendu et la preuve de fixture restent en préparation. L'atteignabilité de ces combinaisons dans le cœur complet reste ouverte.

## Jalon #186 — les branches composées de DBG_FLUSH

Le [contrat #186](writer-composed-if-pr186.md) qualifie les deux paires et conserve 94 obligations, dont 78 dans DECODE et 16 dans FLUSH_WB. Le bilan sur les 202 ordres conditionnels de #181 atteint 22 qualifications, 86 exclusions propres à l'élaboration et 94 paires ouvertes. Le rejeu `/workspace/work/resume-audits/pr186/run-scg5dcy_/summary.json` valide les 128 stimuli, 1 024 lectures de contrôle, 128 acquittements et 128 valeurs suivantes. La preuve Yosys SAT de fixture `/workspace/work/resume-audits/pr186-formal/run-h77yq635/summary.json` confirme les chemins et détecte le mutant. Verilator 5.040 est celui de la campagne locale et la suite complète compte 3 738 réussites et 10 ignorés. Les 32 tests ciblés ont réussi. CI et contre-audit du head publié à constater.

## Préparation #187 — réconciliation des preuves de paires

La [#186](https://github.com/Antoine310/scientist_parseur/pull/186) est publiée au head `d8f7c2dcc25944057b475eb41363adb320cd2f9a`. Le catalogue des paires est préparé à partir du recensement #181 et des cinq preuves locales #182–186. L'[oracle source #187](../scripts/oracle_writer_pair_catalog_pr187.py) distingue 22 qualifications, 86 exclusions propres à l'élaboration et 94 ordres encore ouverts parmi 202. Le producteur doit conserver le statut syntaxique de toutes les paires et les liens vers les refus précédents. Ce travail prépare une future consultation MCP et la composition des contrôles de DECODE et FLUSH_WB. L'interface de consultation et les preuves temporelles restent à construire.

## Jalon #187 — catalogue auditable des preuves de paires

Le [catalogue #187](writer-pair-catalog-pr187.md) lie les 2 415 paires syntaxiques au registre des 202 ordres conditionnels. Il réconcilie les populations de #182 à #186, garde les refus et cite les preuves terminales. Les 94 paires ouvertes ont l'empreinte `22aa654850633e99df82a7a02ae7606625abd7e69024c047c0e78185f34beb8f`. Le rejeu `/workspace/work/resume-audits/pr187/run-ujo1s4b6/summary.json` et dix tests ciblés réussissent. CI et audit à constater. Les candidats pour le prochain jalon sont la consultation MCP du catalogue de preuves et la composition des contrôles imbriqués dans FLUSH_WB et DECODE. Le catalogue des RHS reste à 2 434/2 594 cœur et 118/133 ALU.

## Jalon #188 — consultation des preuves de paires pour les agents

Le [contrat #188](writer-pair-query-pr188.md) expose `rtl_writer_pair_catalog` via MCP stdio et `writer-pair-catalog` en CLI. Le fichier est lié à son résumé par SHA-256 et les artefacts éventuellement configurés doivent correspondre. Les réponses transportent la provenance et les limites scientifiques. Huit requêtes concordent entre balayage indépendant, API, CLI et véritable protocole MCP. Le rejeu est `/workspace/work/resume-audits/pr188/run-x7df4o6c/summary.json`. Douze tests ciblés et 3 750 tests de la suite Cloud ont réussi, avec dix ignorés. CI et contre-audit à constater.

## Préparation #189 — les seize paires de FLUSH_WB

La [#188](https://github.com/Antoine310/scientist_parseur/pull/188) est publiée au head `eb1c65c`. Le relevé du résidu exact trouve huit écritures tardives de FLUSH_WB, chacune associée aux deux écritures initiales 285 et 1022. L'[oracle source #189](../scripts/oracle_writer_nested_case_pr189.py) fixe leurs conditions, après les gardes d'erreur et d'instruction illégale. Le `unique case(1'b1)` interne est étudié sur le domaine où au plus une étiquette est vraie. Cette hypothèse ne vient pas du mot-clé et devra rester explicite dans le producteur et le banc. Les 576 essais indépendants croisent les neuf masques permis et six signaux de contexte. Implémentation, banc et CI restent à établir.

## Jalon #189 — dispatch interne sous FLUSH_WB

Le [contrat #189](writer-nested-case-pr189.md) qualifie les seize paires de FLUSH_WB, avec une hypothèse explicite d'au plus une étiquette vraie lorsque le chemin passe par le case interne. Le résidu exact comporte 78 paires de DECODE. Le cumul après #189 atteint 38 qualifications, 86 exclusions propres à l'élaboration et 78 paires ouvertes sur les 202 ordres conditionnels. Le [catalogue #187](writer-pair-catalog-pr187.md) exposé par #188 reflète encore le périmètre #186.

Le rejeu Cloud `/workspace/work/resume-audits/pr189-final/run-g9vp05i6/summary.json` valide les seize contrats et les 576 stimuli du contrôleur épinglé sous Verilator 5.040. Yosys SAT de fixture `/workspace/work/resume-audits/pr189-formal/run-puh0zogr/summary.json` vérifie la projection et détecte le mutant. Seize tests ciblés et suite de 3 754 réussites et dix ignorés. Les scénarios hérités ont été rejoués. CI et audit à constater.

Les certifications pré-fusion des heads corrigés de #182 à #184, ainsi que celles de #185 et #186, attestent chacune les 50 jobs et les archives auditées.

| PR | Run | Archives scientifique et formelle | Certification |
| --- | --- | --- | --- |
| #182 | 47231119878 | 15786984776, 15787515125 | [7396404849](https://github.com/Antoine310/scientist_parseur/pull/182#issuecomment-7396404849) |
| #183 | 47231124195 | 15787024035, 15787182237 | [7396406124](https://github.com/Antoine310/scientist_parseur/pull/183#issuecomment-7396406124) |
| #184 | 47231122516 | 15786908742, 15786098508 | [7396322959](https://github.com/Antoine310/scientist_parseur/pull/184#issuecomment-7396322959) |
| #185 | 47231892405 | 15787940889, 15786522640 | [7396445997](https://github.com/Antoine310/scientist_parseur/pull/185#issuecomment-7396445997) |
| #186 | 47232461640 | 15788940189, 15787063295 | [7396508645](https://github.com/Antoine310/scientist_parseur/pull/186#issuecomment-7396508645) |

## Jalon #190 — le résidu DECODE exposé aux agents

Le [rapport #190](writer-pair-refresh-pr190.md) réconcilie le catalogue #187 avec les seize qualifications de #189 et republie le résidu par les interfaces #188. Les 78 paires ouvertes se trouvent dans DECODE et leur empreinte vaut `d1c515f7e09a802dbf82d643cd3b7a00f67534d7d2b27b9c2347fa0ebcbce405`. Le catalogue doit rester lié au rapport de dispatch et à l'hypothèse commune d'au plus une étiquette vraie. Le rejeu `/workspace/work/resume-audits/pr190-final/run-xz9qdqzo/summary.json` confirme les effectifs et les huit requêtes. Dix-sept ciblés et 3 755 réussites, dix ignorés sur la suite Cloud. La CI et l'audit restent à constater.

La [#187 certifiée](https://github.com/Antoine310/scientist_parseur/pull/187#issuecomment-7396580156) a 50/50 au run 47233025435, avec archives 15788346100 et 15787413965 auditées. Le catalogue des RHS reste à 2 434/2 594 cœur et 118/133 ALU. Aucun résultat de cette pile n'a été fusionné.

## Préparation #191 — compatibilité des deux dispatchs de DECODE

La branche part du head certifié de la [#190](https://github.com/Antoine310/scientist_parseur/pull/190#issuecomment-7396873239), `4c242341636343eadb841d05cc8e7f0e5ea27caf`. Le producteur relie deux instructions adjacentes, les sélecteurs, les étiquettes élaborées et cinq entrées communes à leurs ports. L'oracle source énumère 8 192 valuations binaires. Parmi les 60 paires du bloc commun, 34 sont incompatibles dans le modèle projeté et 26 restent ouvertes dans ce modèle. Les 18 autres paires restent hors de ce contrat. Les hypothèses portent sur la stabilité des valeurs d'entrée et au plus une étiquette vraie par case évalué. Le verdict ne porte pas sur l'exécution réelle ni sur l'atteignabilité CPU. Banc, preuve de fixture et CI à établir à ce jalon.

## Jalon #191 — compatibilité conditionnelle de DECODE

Le [contrat #191](writer-decode-dispatch-pr191.md) conserve les 78 paires du catalogue #190. Il rapporte 34 incompatibilités sous hypothèses, 26 paires compatibles avec la projection seule et 18 hors contrat. L'oracle compare les 60 décomptes par paire, empreinte `974d59cbbe89993e1689e68643280c9eba42fdea8528e549966945d43fafbe99`. Les cinq identités communes sont des ports d'entrée et la stabilité entre lectures reste une hypothèse explicite.

Le rejeu Cloud `/workspace/work/resume-audits/pr191-final/run-3vfujsy1/summary.json` réussit. La fixture Verilator 5.040 vérifie 8 192 valuations et le tableau de 50 couples de bras. Le résultat Yosys SAT de fixture `/workspace/work/resume-audits/pr191-formal/run-107_6lhs/summary.json` concorde et détecte le mutant ecall. Huit ciblés et 3 759 réussites, dix ignorés en suite complète. CI et contre-audit à constater.

## Préparation #192 — composition des gardes de DECODE

La branche part de la [#191](https://github.com/Antoine310/scientist_parseur/pull/191), head `b359709f7c8265d9bb3c951bf8df901e50c5aed0`. L'oracle source compose les gardes précédant les deux cases, les gardes locales aux sites et les étiquettes sous des valeurs binaires fixées aux points de lecture. Les 60 paires du bloc commun donnent 42 incompatibilités conditionnelles et 18 paires avec témoins du modèle. Huit incompatibilités s'ajoutent à la projection #191. Les 18 paires commençant au site 285 restent hors de ce périmètre. Banc du contrôleur, validation et CI à établir à ce jalon.

## Jalon #192 — composition des gardes du bloc commun DECODE

Le [contrat #192](writer-decode-guards-pr192.md) rapproche les 13 conditions `if` et les deux dispatchs des 60 paires. Parmi elles, 42 ont une incompatibilité sous prémisses, huit de plus qu'au #191, et 18 ont des témoins de modèle. L'oracle retrouve 846 couples paire-valuation et l'empreinte `72bbe0c4280dc48225a0055a73f8ed88c3a75eed11110556e44cf514fc018e0a`. Les 18 paires qui débutent à la ligne 285 restent hors de ce contrat.

Le rejeu Cloud `/workspace/work/resume-audits/pr192/run-rwrrgo6y/summary.json` valide les douze essais du vrai contrôleur sous Verilator 5.040. Yosys SAT de fixture `/workspace/work/resume-audits/pr192-formal/run-85o8wbjj/summary.json` et témoin mutant réussis. Onze tests ciblés et une suite de 3 762 réussites et dix ignorés passent. Les scénarios hérités ont été rejoués avec le banc étendu. CI et contre-audit à constater.

## Préparation #193 — les paires qui débutent à la ligne 285

La branche prépare le contrat des 18 paires laissées hors du bloc commun par #192. Le modèle conditionne la qualification aux gardes rencontrées jusqu'au site tardif. Pour les sites du second case, il distingue le court-circuit du premier case et ses neuf bras possibles, dont le défaut, sous une hypothèse d'au plus une étiquette vraie. L'oracle source donne un témoin du modèle pour les 18 paires et 692 874 couples paire-valuation. Le banc épinglé, la preuve de fixture et la CI restent à établir.

## Jalon #193 — chemins depuis l'affectation initiale de DECODE

Le [contrat #193](writer-decode-initial-pr193.md) conserve les 18 paires #192 hors du bloc commun et leur associe des témoins de modèle. Il vérifie 692 874 couples paire-valuation et l'empreinte `66f08fa0b8603df1292f480873440608b3cb0c18e8c7ccc8fc7c02f24b7a82f7`. Combiné à #192, le résultat couvre les 78 obligations sous prémisses, avec 36 paires ayant un témoin et 42 incompatibilités. Les statuts ouverts du catalogue restent distincts.

Le rejeu Cloud `/workspace/work/resume-audits/pr193/run-3_8dty08/summary.json` valide les douze essais du vrai contrôleur sous Verilator 5.040. Yosys SAT de fixture `/workspace/work/resume-audits/pr193-formal/run-oeh855b1/summary.json` et témoin mutant réussis. Quatorze ciblés et 3 765 réussites, dix ignorés en suite locale. Le banc étendu rejoue les scénarios hérités. CI et contre-audit à constater.

## Jalon #194 — les résultats conditionnels de DECODE accessibles en MCP

Le [contrat #194](writer-guard-catalog-pr194.md) lie les 78 paires ouvertes de #190 aux rapports #192–193. La version 2 du catalogue expose 42 incompatibilités sous prémisses et 36 paires avec témoins du modèle. Les statuts d'origine et toutes les dettes restent au registre. L'empreinte des nouveaux reçus est `fd2d5e70b99baea1131d8718d9a835a1d148c4641e47883ce48cc13d3e0c01e7`.

Le rejeu Cloud `/workspace/work/resume-audits/pr194/run-p7kmpzts/summary.json` valide les douze requêtes via les trois interfaces ainsi que les versions précédentes. Seize tests ciblés et 3 768 réussites, dix ignorés en suite complète. CI et contre-audit à constater. La [certification #191](https://github.com/Antoine310/scientist_parseur/pull/191#issuecomment-7401628341) fixe le run 47267547657, 50/50 et ses archives auditées 15808834450 et 15810035389.

## Jalon #195 — inventaire direct du processus combinatoire

Le [contrat #195](writer-process-inventory-pr195.md) rapproche 373 affectations de l'AST et les 70 écritures directes de `ctrl_fsm_ns` du relevé source sous blob épinglé. L'empreinte est `f1da431d294a6717b30416383db3b65c3b9f8f59750364c26930b540adeacef9`. Une écriture précède le case, 20 se trouvent dans DECODE et 49 dans les autres bras. Le décodeur continu est refusé pour ce contrat. Sept tests ciblés et rejeu `/workspace/work/resume-audits/pr195-final/run-24hosowd/summary.json` réussis. CI et contre-audit à constater. Le prochain contrat peut étudier le dernier writer parmi les sites directs sous un modèle de lecture explicite.

## Jalon #196 — dernière écriture directe sur 25 scénarios de DECODE

Le [contrat #196](writer-local-last-pr196.md) combine l'inventaire #195 et l'ordre syntaxique de #181. Il vérifie 52 étapes dans 25 scénarios et rencontre les 21 sites comme dernier site. Une entrée à étiquettes multiples reçoit un refus. Le rapprochement de 19 valeurs finales réutilise les observations Verilator #192–193. La fixture bloque un mutant de priorité inversée. L'empreinte des séquences est `b5b14c8a9c346b6caf79ad03b46a910d1eefcc56ad693a06b2a3abf3f9c5f151`.

Le rejeu Cloud `/workspace/work/resume-audits/pr196-final/run-1_v5dct3/summary.json` et Yosys SAT de fixture `/workspace/work/resume-audits/pr196-formal/run-bfyhc17t/summary.json` passent. Neuf tests ciblés et la suite de 3 774 réussites, dix ignorés. CI et contre-audit à constater. La prochaine étude peut relier `ctrl_fsm_ns` au NBA exact de `ctrl_fsm_cs`, puis observer la transition sur horloge et reset.

## Jalon #197 — échantillonnage et reset du registre d'état

Le [contrat #197](controller-nba-pr197.md) rattache huit observations sur fronts montants et quatre à horloge basse à la relation structurée `ctrl_fsm_ns → ctrl_fsm_cs` dans le contrôleur épinglé, avec un banc autonome sans forçage de l'état. L'empreinte des sites AST est `73645b73e0147a90ce6bb165156ab539f2af44eb527aef7f8f091f428238967f`. Le rejeu Cloud `/workspace/work/resume-audits/pr197-final/run-m6tgx6ue/summary.json` passe. La preuve SBY/Z3, le témoin de couverture et le contre-exemple du mutant de la fixture sont conservés dans `/workspace/work/resume-audits/pr197-formal-final/run-rdkac4p9/summary.json`. Trois tests ciblés et 3 777 tests Python réussis, dix ignorés. Les onze configurations ou modes historiques du banc ont été rejoués localement. CI et contre-audit à constater. Reprendre par la jonction de la dernière écriture #196 au D observé avant le front de #197 en vérifiant les entrées exactes et le reset actif.

## Jalon #198 — dernière écriture modélisée et échantillonnage observé

Le [contrat #198](writer-nba-correspondence-pr198.md) concorde sur cinq essais Verilator 5.040 sans forçage, avec 26 identités et valeurs exactes lues par essai. Un sixième essai garde le même D et Q mais est refusé pour divergence de `id_ready_i`. L'empreinte est `243b8dfff46795ad9be1fc4bb73d77040271e7ab1de81715b543c717e66d1629`. Rejeu Cloud `/workspace/work/resume-audits/pr198/run-lsora0hy/summary.json` réussi, six tests ciblés et 3 783 réussites Python, dix ignorés. Huit modes du banc antérieur ont été revérifiés sur le binaire du jalon. CI et contre-audit à constater. Reprendre par le cône formel du registre issu du module épinglé, puis élargir les dernières écritures aux branches autres que DECODE.

## Jalon #199 — formel ciblé sur le contrôleur officiel

Le [contrat #199](controller-formal-pr199.md) vérifie le D et le Q du contrôleur épinglé avec 64 connexions d'entrée explicites au profil `COREV_CLUSTER=COREV_PULP=FPU=0`. SBY/Z3 réussit la preuve inductive et les trois couvertures. Le contre-exemple du moniteur qui contourne Q concorde. Le rejeu Cloud est conservé dans `/workspace/work/resume-audits/pr199-formal-final/run-l03fw04f/summary.json`. Trois tests ciblés et 3 786 réussites Python, dix ignorés. CI et contre-audit à constater. Reprendre par les dernières écritures des autres branches, notamment FLUSH_WB dont les gardes existent, et les profils de port plus larges. Les obligations relatives à la composition temporelle dans le CPU demeurent ouvertes.

## Jalon #200 — matrice de la dernière écriture de FLUSH_WB

Le [contrat #200](writer-flush-last-pr200.md) applique le moteur #196 à FLUSH_WB. Il conserve 14 408 valuations modélisées, 29 364 écritures, neuf derniers sites et 1 976 refus. Les 576 valeurs finales Verilator 5.040 du banc #189 sont rapprochées sous sélection forcée. La fixture Yosys SAT vérifie le dernier site et l'encodage, avec un résultat négatif sur le mutant. L'empreinte est `c20691d8adf479bc2cf4485e84460c23365dee2d69701488e9575fa013f4a954`.

Le rejeu Cloud `/workspace/work/resume-audits/pr200/run-8mv1t7ns/summary.json`, la fixture `/workspace/work/resume-audits/pr200-formal/run-3xj32yjb/summary.json` et les trois tests ciblés réussissent. Suite locale complète du jalon non exécutée, le moteur partagé est inchangé. CI et contre-audit à constater. Reprendre par l'entrée de FLUSH_WB sans forçage et les valeurs de ses lectures à la frontière NBA, puis par généralisation des profils hiérarchiques du contrôleur.

## Jalon #201 — trajectoires FLUSH_WB sans forçage

Le [contrat #201](writer-flush-nba-pr201.md) réconcilie onze trajectoires de reset à FLUSH_WB avec quatorze lectures avant le front d'échantillonnage. Toutes les valeurs D/Q concordent localement et les neuf derniers sites possibles de #200 sont représentés. Empreinte `093c658db1a87a318f86a3aa524637bfda6264a387629a22968ae1d161cdee0e`. Rejeu Cloud `/workspace/work/resume-audits/pr201/run-knk6p8o2/summary.json` réussi. Deux tests ciblés et 3 791 tests Python réussis, dix ignorés. Neuf modes hérités revérifiés. Le modèle garde les refus de #200 et n'interprète pas les valeurs comme observations internes d'ordre des écritures. CI et contre-audit à constater.

## Certificats pré-fusion #191 à #198

Les 50 jobs ont réussi sur chacun de ces heads. Les commentaires fixent la base exacte, le merge de test et les empreintes des archives.

| PR et head exact | Run | Archives scientifique et formelle | Certification |
| --- | ---: | --- | --- |
| #191 `b359709f7c8265d9bb3c951bf8df901e50c5aed0` | [47267547657](https://github.com/Antoine310/scientist_parseur/actions/runs/47267547657) | [15808834450](https://github.com/Antoine310/scientist_parseur/actions/runs/47267547657/artifacts/15808834450), [15810035389](https://github.com/Antoine310/scientist_parseur/actions/runs/47267547657/artifacts/15810035389) | [7401628341](https://github.com/Antoine310/scientist_parseur/pull/191#issuecomment-7401628341) |
| #192 `1bd903206631bdf6ee21d5eaf9b15ade5499442a` | [47268101885](https://github.com/Antoine310/scientist_parseur/actions/runs/47268101885) | [15810531143](https://github.com/Antoine310/scientist_parseur/actions/runs/47268101885/artifacts/15810531143), [15809543034](https://github.com/Antoine310/scientist_parseur/actions/runs/47268101885/artifacts/15809543034) | [7401697290](https://github.com/Antoine310/scientist_parseur/pull/192#issuecomment-7401697290) |
| #193 `7b8f86314bc5ac70a5a635dd6a29ef6cf08e7b57` | [47268609190](https://github.com/Antoine310/scientist_parseur/actions/runs/47268609190) | [15810677770](https://github.com/Antoine310/scientist_parseur/actions/runs/47268609190/artifacts/15810677770), [15810765338](https://github.com/Antoine310/scientist_parseur/actions/runs/47268609190/artifacts/15810765338) | [7401790278](https://github.com/Antoine310/scientist_parseur/pull/193#issuecomment-7401790278) |
| #194 `740973d24006857f8487d24b8cb8f01b2e6ea39e` | [47269184828](https://github.com/Antoine310/scientist_parseur/actions/runs/47269184828) | [15811071266](https://github.com/Antoine310/scientist_parseur/actions/runs/47269184828/artifacts/15811071266), [15809489430](https://github.com/Antoine310/scientist_parseur/actions/runs/47269184828/artifacts/15809489430) | [7401926928](https://github.com/Antoine310/scientist_parseur/pull/194#issuecomment-7401926928) |
| #195 `790733d5772a5f604b4fcf23c53e72fd8adc8477` | [47269641132](https://github.com/Antoine310/scientist_parseur/actions/runs/47269641132) | [15810837462](https://github.com/Antoine310/scientist_parseur/actions/runs/47269641132/artifacts/15810837462), [15810337132](https://github.com/Antoine310/scientist_parseur/actions/runs/47269641132/artifacts/15810337132) | [7402038744](https://github.com/Antoine310/scientist_parseur/pull/195#issuecomment-7402038744) |
| #196 `2d81b2b313ab2840303295a6bdb92d0b3f09435b` | [47270305195](https://github.com/Antoine310/scientist_parseur/actions/runs/47270305195) | [15810539036](https://github.com/Antoine310/scientist_parseur/actions/runs/47270305195/artifacts/15810539036), [15810808617](https://github.com/Antoine310/scientist_parseur/actions/runs/47270305195/artifacts/15810808617) | [7402062600](https://github.com/Antoine310/scientist_parseur/pull/196#issuecomment-7402062600) |
| #197 `97b21cfc3bdc4f286cc32e4ca98c29ac4e7728b1` | [47271067766](https://github.com/Antoine310/scientist_parseur/actions/runs/47271067766) | [15811900658](https://github.com/Antoine310/scientist_parseur/actions/runs/47271067766/artifacts/15811900658), [15811686319](https://github.com/Antoine310/scientist_parseur/actions/runs/47271067766/artifacts/15811686319) | [7402180543](https://github.com/Antoine310/scientist_parseur/pull/197#issuecomment-7402180543) |
| #198 `f6dfbc811543f58cc3432f02f9367c57af828fd4` | [47271683696](https://github.com/Antoine310/scientist_parseur/actions/runs/47271683696) | [15812475378](https://github.com/Antoine310/scientist_parseur/actions/runs/47271683696/artifacts/15812475378), [15810897809](https://github.com/Antoine310/scientist_parseur/actions/runs/47271683696/artifacts/15810897809) | [7402236194](https://github.com/Antoine310/scientist_parseur/pull/198#issuecomment-7402236194) |

## Jalon #202 — preuve du registre avec les entrées symboliques

Le [contrat #202](controller-symbolic-formal-pr202.md) vérifie chacune des 64 entrées symboliques du contrôleur épinglé, 301 bits avant optimisation, sur les quatre profils CLUSTER/PULP avec FPU à zéro. Quatre preuves SBY/Z3 réussissent, douze témoins de couverture et quatre contre-exemples du moniteur sont relus. La relation suppose un reset initial actif et l'horloge du registre stable durant un changement du reset. Le rejeu Cloud est conservé dans `/workspace/work/resume-audits/pr202-formal-final/run-ioskuxlv/summary.json`. Six tests ciblés et 3 797 réussites Python, dix ignorés. CI et contre-audit à constater.

La [#199 est certifiée](https://github.com/Antoine310/scientist_parseur/pull/199#issuecomment-7402367866) sur `d9ff3ddedc8e3231a45d8262a01a540c35a2b11c`, run [47272405706](https://github.com/Antoine310/scientist_parseur/actions/runs/47272405706) à 50/50, archives 15812271604 et 15812140530. Pour la suite, ouvrir le banc CPU minimal sur le corpus complet de #65 et séparer les observations de bus, de registre d'état et de validation ISA.

## Jalon #203 — banc de démarrage du cœur et signature mémoire

Le [contrat #203](core-boot-pr203.md) exécute deux programmes RV32I sur le cœur épinglé, chacun en accès direct et avec attentes déterministes. Les quatre essais concordent avec les signatures à `0x40` de 4 et 5 et la séquence de démarrage. Les sources sont celles du manifeste #65, sous 29 empreintes Git. Les quatre journaux et le résumé Cloud `/workspace/work/resume-audits/pr203/run-vvjxr0ox/summary.json` sont conservés. Trois tests ciblés réussis. Suite locale complète du jalon non exécutée, les anciens moteurs sont inchangés. CI et contre-audit à constater.

La [#200 est certifiée](https://github.com/Antoine310/scientist_parseur/pull/200#issuecomment-7402428117) sur `a468469a890e35d0d480527fee536346bdd3cc3a`, run [47272805813](https://github.com/Antoine310/scientist_parseur/actions/runs/47272805813) à 50/50, archives 15812272085 et 15812325944. Poursuivre la simulation CPU avec une lecture de la mémoire, des branchements pris et non pris, et distinguer l'acceptation d'instructions sur le bus de leur exécution architecturale.

## Jalon #204 — lecture OBI et signatures de branchement

Le [contrat #204](core-memory-pr204.md) ajoute la RAM du banc et un oracle RV32I borné pour les deux programmes. Les quatre essais Verilator lisent `0xfffffff9` à `0x40` après écriture et observent les signatures 17 ou 115 à `0x44`. Les profils en attente comportent chacun 38 attentes instruction, deux attentes d'écriture et une attente de lecture. Le rejeu #203 sur la même compilation et la campagne #204 sont conservés dans `/workspace/work/resume-audits/pr204-pr203` et `/workspace/work/resume-audits/pr204/run-ox4waao7/summary.json`. Trois tests ciblés et 3 803 réussites Python, dix ignorés. CI et contre-audit à constater. Reprendre par les voies d'octets et les extensions de signe sur lecture, puis les exceptions et le retrait architectural.

## Jalon #205 — voies d'octets et extensions de signe

Le [contrat #205](core-byte-lanes-pr205.md) vérifie 52 transactions OBI dans quatre essais Verilator 5.040, dont 20 lectures. Les signatures des charges signées et non signées et les mots recomposés `0xfffe8023` et `0x8000fffe` concordent. Les huit essais #203–204 ont été rejoués sur la même compilation. Rejeu Cloud `/workspace/work/resume-audits/pr205/run-ron27ycz/summary.json` réussi, quatre tests ciblés et 3 807 réussites Python, dix ignorés. CI et contre-audit à constater.

La [#201 est certifiée](https://github.com/Antoine310/scientist_parseur/pull/201#issuecomment-7402552007) sur `079d0946e2e80ce29a584051bd865d8ce2252515`, run [47273315060](https://github.com/Antoine310/scientist_parseur/actions/runs/47273315060) à 50/50 et archives 15812941148 et 15812875374. La suite doit préserver ces recettes et poursuivre les exceptions du cœur intégré et l'oracle ISA étendu.

## Jalon #206 — reprise du contre-audit depuis le dépôt

Le [guide #206](audit-archives-pr206.md) et `scripts/audit_rtlprep_archives.py` rendent portables les contre-audits #191–205 employés pour les certificats. Le rejeu a réussi avec les ZIP réels des #191, #194, #197, #200 et #202. La [#202 est certifiée](https://github.com/Antoine310/scientist_parseur/pull/202#issuecomment-7402581318), run [47273951740](https://github.com/Antoine310/scientist_parseur/actions/runs/47273951740) à 50/50, head `095489ed306006d270bcfc3fa48d29c283a2cefa`, archives 15811894314 et 15812182435. Les verdicts et contre-audits des runs #203–205 sont à suivre à leurs heads exacts. La prochaine expérience CPU doit distinguer le flux de fetch spéculatif, le détour vers le handler et la reprise observée après une exception.

## Certifications #203 à #206

| PR | Run à 50/50 | Archives scientifique et formelle | Commentaire permanent |
| --- | --- | --- | --- |
| #203 | [47274478732](https://github.com/Antoine310/scientist_parseur/actions/runs/47274478732) | 15812009972, 15812628611 | [7407570114](https://github.com/Antoine310/scientist_parseur/pull/203#issuecomment-7407570114) |
| #204 | [47274861048](https://github.com/Antoine310/scientist_parseur/actions/runs/47274861048) | 15813910303, 15812788541 | [7407570666](https://github.com/Antoine310/scientist_parseur/pull/204#issuecomment-7407570666) |
| #205 | [47275368318](https://github.com/Antoine310/scientist_parseur/actions/runs/47275368318) | 15813947144, 15813291313 | [7407571321](https://github.com/Antoine310/scientist_parseur/pull/205#issuecomment-7407571321) |
| #206 | [47275610333](https://github.com/Antoine310/scientist_parseur/actions/runs/47275610333) | 15813975999, 15812344575 | [7407571797](https://github.com/Antoine310/scientist_parseur/pull/206#issuecomment-7407571797) |

## Jalon #207 — exception ECALL et reprise MRET

Le [contrat #207](core-synchronous-trap-pr207.md) rapproche les signatures de `mcause`, `mepc` et de la reprise à `0x114` sur deux profils OBI. Le témoin NOP diffère d'un mot. Les transitions du contrôleur sont vérifiées sur les quatre essais. Les douze essais hérités #203–205 passent sur la même compilation. Rejeu Cloud `/workspace/work/resume-audits/pr207-trap-final/run-lc6ikada/summary.json` réussi. Trois tests ciblés et 3 810 réussites Python, dix ignorés. Le contre-audit portable inclut #207. CI et contre-audit de ce head à constater. Reprendre par l'expérimentation des interruptions M-mode en distinguant impulsion, source pending, acquittement et vectorisation.

## Jalon #208 — interruption machine externe et masque global

Le [contrat #208](core-machine-external-irq-pr208.md) observe deux acquittements d'identifiant 11 sur profils direct et en attente et deux fenêtres masquées avec pending sans requête qualifiée. Les chemins autorisés écrivent `mcause=0x8000000b`, `mepc=0x128` et la signature après reprise à `0x12c`. Rejeu Cloud `/workspace/work/resume-audits/pr208-final/run-nvgmt20_/summary.json` réussi. Trois tests ciblés et 3 813 réussites Python, dix ignorés. Les seize essais hérités passent. CI et contre-audit à constater. Reprendre par les relations de qualification et de priorité dans le vrai module d'interruptions, puis par le réveil WFI du cœur.

## Jalon #209 — formel du module d'interruptions épinglé

Le [contrat #209](controller-irq-formal-pr209.md) vérifie séparément le pending, le masque local et global, le réveil brut et la priorité dans `cv32e40p_int_controller` avec `PULP_SECURE=0`. Le rejeu SBY/Z3 `/workspace/work/resume-audits/pr209-formal/run-1e28n5pv/summary.json` donne une preuve inductive, trois témoins VCD et deux contre-exemples de mutants. Sept tests ciblés réussis. Suite Python locale intégrale non exécutée, CI complète en attente. L'auditeur portable inclut le nouveau formel. Prochaine expérience de la feuille de route, vérifier sur cœur épinglé qu'une source localement autorisée réveille WFI même lorsque le masque global bloque le trap, puis comparer avec la source autorisée à prendre le trap.

## Jalon #210 — sommeil WFI et réveil local

Le [contrat #210](core-wfi-wakeup-pr210.md) compare la source externe 11 autorisée ou masquée par `mie` avec le même masque global. Le profil autorisé réveille le cœur sans acquittement et écrit 22 à `0x44`. Dans le témoin, aucun front gated n'est observé sur la fenêtre de sommeil de 26 cycles. Rejeu Cloud `/workspace/work/resume-audits/pr210-replay-wfi/run-fzxsj1ci/summary.json` réussi, ainsi que les vingt essais hérités, deux tests ciblés et 3 816 réussites Python, dix ignorés. CI et contre-audit à constater. Reprendre par le réveil suivi d'un trap avec masque global ouvert, puis examiner l'outil indépendant de référence ISA et la provenance de retraite architecturale.

## Jalon #211 — réveil WFI, trap et reprise sans ajuster mepc

Le [contrat #211](core-wfi-irq-trap-pr211.md) compare à autorisation locale identique le masque global ouvert ou fermé. Les deux profils autorisés acquittent l'ID 11 au cycle suivant le réveil, écrivent `mcause=0x8000000b` et `mepc=0x12c`, puis reprennent via MRET sans modifier mepc. Les témoins se réveillent et produisent la même signature finale sans acquittement ni signatures du handler. Rejeu Cloud `/workspace/work/resume-audits/pr211/run-_zcvi1i2/summary.json` réussi, douze essais hérités revérifiés, deux tests ciblés et 3 818 réussites Python, dix ignorés. CI et contre-audit à constater. Reprendre par l'acquittement de sources concurrentes dans le profil machine, puis relier les observations à un oracle ISA externe et à une trace de retraite étudiée séparément.

## Jalon #212 — événements de performance de l'étage ID

Le [contrat #212](core-id-performance-events-pr212.md) confronte huit journaux Verilator sur 350 fronts gated. Les 110 événements admis, les deux exclusions qualifiées ECALL et les événements de branchement pris/non pris sont rapprochés aux signaux exacts du cœur. Rejeu Cloud `/workspace/work/resume-audits/pr212-final/run-kup9ezr5/summary.json` réussi, vingt-huit essais hérités revérifiés, deux tests ciblés et 3 820 réussites Python, dix ignorés. CI et contre-audit à constater. Reprendre par l'accumulation du CSR `minstret` avec et sans inhibition, avant de définir une trace architecturale indépendante.

La [#207 est certifiée](https://github.com/Antoine310/scientist_parseur/pull/207#issuecomment-7407907448) sur `7fc4aa598881eeb1670a71ffcc67bcf7aaee8dcc`, run [47308315200](https://github.com/Antoine310/scientist_parseur/actions/runs/47308315200) à 50/50 et archives 15828990635 et 15828115597.

## Jalon #213 — incrément et inhibition du CSR minstret

Le [contrat #213](core-minstret-counter-pr213.md) réconcilie 154 fronts gated dans quatre essais du cœur épinglé. Les signatures à `0x40` valent 4 sans inhibition et 0 avec inhibition. Un front de reset explicite dans ce mode corrige l'initialisation observée du bit d'inhibition. Le journal garde séparément la première lecture et les présentations EX ultérieures. Rejeu Cloud `/workspace/work/resume-audits/pr213-replay-minstret/run-tx4b8y5k/summary.json` réussi, trente-six scénarios hérités revérifiés, deux tests ciblés et 3 822 réussites Python, dix ignorés. CI et contre-audit à constater.

Les [#208](https://github.com/Antoine310/scientist_parseur/pull/208#issuecomment-7407999193) et [#209](https://github.com/Antoine310/scientist_parseur/pull/209#issuecomment-7408060099) sont certifiées 50/50. Leurs runs sont [47308938812](https://github.com/Antoine310/scientist_parseur/actions/runs/47308938812) et [47309352217](https://github.com/Antoine310/scientist_parseur/actions/runs/47309352217). Reprendre par les mesures d'instructions multi-cycles ou la comparaison à un simulateur ISA indépendant, en conservant la distinction entre compteur et trace de retraite.

## Jalon #214 — référence ISA externe épinglée

Le [contrat #214](core-external-isa-reference-pr214.md) compare huit images contre `mini-rv32ima` au commit `84858f58cb41899705e2ff2d6ee3b2d5c0795bfe`. Les 88 pas et 38 opérations mémoire rapprochent seize essais RTL de bus et huit traces ID. Deux sources externes vérifiées par SHA-256, deux tests ciblés et 3 824 réussites Python, dix ignorés. Rejeu Cloud `/workspace/work/resume-audits/pr214-final/run-a43skmbd/summary.json` réussi. CI et contre-audit à constater. Reprendre par les traces de retraite du RTL et le périmètre multi-cycles avant d'étendre l'oracle externe aux autres configurations.

La [#210 est certifiée](https://github.com/Antoine310/scientist_parseur/pull/210#issuecomment-7408095022) sur `d23634f`, run [47309873297](https://github.com/Antoine310/scientist_parseur/actions/runs/47309873297) à 50/50, archives 15829440527 et 15829015338.

## Jalon #215 — DIV et REM multi-cycles

Le [contrat #215](core-multicycle-division-pr215.md) rapproche vingt transferts du vrai diviseur dans quatre essais du cœur et les valeurs du modèle ISA externe. Les 680 fronts de mesure comprennent 31 à 33 cycles en DIVIDE par transaction. Rejeux Cloud `/workspace/work/resume-audits/local-pr215/pr215/run-9g6gyv7b/summary.json` et `/workspace/work/resume-audits/pr215-isa/run-j0wzauz6/summary.json` réussis. Quarante essais hérités, deux tests ciblés et 3 826 réussites Python, dix ignorés. CI et contre-audit à constater.

Les [#211](https://github.com/Antoine310/scientist_parseur/pull/211#issuecomment-7408181655) et [#212](https://github.com/Antoine310/scientist_parseur/pull/212#issuecomment-7408259151) sont certifiées 50/50 sur les runs [47310301430](https://github.com/Antoine310/scientist_parseur/actions/runs/47310301430) et [47311017209](https://github.com/Antoine310/scientist_parseur/actions/runs/47311017209). La suite peut reproduire une contre-pression réelle à la sortie du diviseur et poursuivre la provenance multi-étages de la retraite.

## Jalon #216 — provenance des cas dans le JSON d'audit

Le [guide du rejeu](audit-archives-pr206.md#provenance-par-expérience-à-partir-de-216) conserve maintenant le numéro de l'expérience et le nom du cas. Huit étiquettes réutilisées dans #212 écrasaient la sérialisation des résultats #204 et #207 malgré le rejeu de leurs comparaisons. L'archive locale assemblée de #215 produit 44 entrées CPU avec le correctif, dont les variations entre campagnes, et conserve huit rapprochements ISA initiaux et deux du diviseur. Ce changement porte sur la provenance de sortie. CI et contre-audit à constater.

## Jalon #217 — contre-pression du diviseur isolé

La reprise part du head certifié #216. [Rapport complet de la campagne précédente](https://github.com/Antoine310/scientist_parseur/blob/662bdc0ee612df0452ed07f92c1f358febce5659/docs/rtlprep-transmission.md)

Le [contrat #217](divider-backpressure-pr217.md) observe quatre transferts, 149 fronts échantillonnés et 17 cycles d'attente en FINISH. La preuve locale SBY/Z3 réussit, avec deux témoins et un contre-exemple de mutant. Source officielle du diviseur sous blob `a7449e01cf1c566838d6e3478c83f34cf66fe892`. Rejeux Cloud `/workspace/work/resume-audits/pr217-0/run-7nnxygiz/summary.json` et `/workspace/work/resume-audits/pr217-formal-final/run-lw6r4khs/summary.json`. Deux tests ciblés réussis. CI et archives à constater. Reprendre par l'expérience de contre-pression intégrée, en distinguant retard de réponse OBI, émission en EX et transfert en FINISH.

## Jalon #218 — contre-pression intégrée déclenchée par OBI

Le [contrat #218](core-divider-obi-backpressure-pr218.md) compare quatre essais à image fixe. Un retard de 64 cycles de la réponse du premier store impose 31 cycles en FINISH dans le profil direct. La réponse relâche WB au même front que le transfert du résultat. Le profil avec attentes constitue un témoin d'exécution qui ne se recouvre pas avec la réponse. Les quatre signatures valent 6. Rejeu Cloud `/workspace/work/resume-audits/pr218-replay-divider-backpressure/run-rhbtc3_t/summary.json` réussi. Les 44 essais hérités, deux tests ciblés et 3 830 tests Python réussissent, dix sont ignorés. CI et archives à constater.

### Jalon #219 en brouillon

Le [contrat #219](core-divider-register-provenance-pr219.md) relie l'admission ID de `DIV x3,x1,x2` au lancement du diviseur et aux écritures physiques sur `x3`. Dans le profil direct avec réponse OBI retardée, `x3` vaut déjà 6 au cycle 47 et le transfert EX intervient au cycle 78. Les trois autres essais ont 32 écritures avant transfert, contre 63 dans cet essai. Les 339 fronts des quatre essais et les 48 essais hérités sont rejoués sur la compilation exacte. Les cinq cas ciblés et 3 835 tests Python réussissent, dix sont ignorés. Campagne Cloud `/workspace/work/resume-audits/pr219-register/run-37cx438h/summary.json`. CI et audit d'archives restent à constater. Reprendre par la priorité locale des deux ports de la banque entière, puis examiner le consommateur immédiat et le retrait sous backpressure/flush.

### Jalon #220 en brouillon

Le [contrat #220](register-file-port-priority-pr220.md) exerce les 64 adresses de la banque de registres FF sous trois élaborations. Les 384 fronts Verilator et les deux resets concordent avec l'oracle des trois ports sur 6 912 lectures. La preuve SBY/Bitwuzla réussit par induction. SBY/Z3 donne trois VCD de couverture et un contre-exemple pour le moniteur à priorité inversée. Deux tests ciblés et 3 837 tests Python réussissent, dix sont ignorés. Rejeux locaux dans `/workspace/work/resume-audits/pr220-sim-final/` et `/workspace/work/resume-audits/pr220-formal-final/`. CI et audit d'archives restent à constater. Reprendre par l'identité et la valeur du consommateur immédiat dans le vrai cœur, en distinguant registres, forwarding, admissibilité ID et retrait.

### Jalon #221 en brouillon

Le [contrat #221](core-divider-consumer-pr221.md) suit huit consommateurs du quotient jusque dans le registre d'opérande EX. Trois reçoivent la valeur via EX dont deux avec lecture brute encore à 3. Dans le troisième, les entrées EX et registre valent déjà 6. Les cinq autres sélectionnent la banque de registres. Les huit signatures valent 13 à `0x44`. Les 52 essais hérités, quatre tests ciblés et 3 841 tests Python réussissent, dix sont ignorés. Rejeu Cloud `/workspace/work/resume-audits/pr221-consumer/run-go8ct4fu/summary.json`. CI et audit d'archives restent à constater. Reprendre par un consommateur de load qui sélectionne WB, puis par les traces PC/mot et les annulations liées au flush.

### Jalon #222 en brouillon

Le [contrat #222](core-load-consumer-pr222.md) réutilise le banc #221 pour huit consommateurs de load. Trois admissions au front de réponse choisissent WB et mémorisent 19 alors que le registre présente 3. Les cinq autres lisent 19 dans la banque. Les huit signatures valent 26 à `0x44`. Les deux essais directs retardés vérifient chacun 63 fronts d'attente de grant. Suite Cloud 3 845 réussites et dix ignorés. Rejeu `/workspace/work/resume-audits/pr222-load-final/run-j22t7yqu/summary.json`. CI et audit d'archives restent à constater. Reprendre par les correspondances simultanées EX/WB, les exceptions au choix selon l'opérande et la trace architecturale.

### Jalon #223 en brouillon

Le [contrat #223](controller-forwarding-priority-pr223.md) réconcilie 1 024 valuations et 3 072 sélections sur le contrôleur épinglé. Une inversion EX/WB modifie au moins une sortie sur 97 valuations. Yosys SAT prouve l'égalité du moniteur avec les sorties et trouve un contre-exemple pour l'inversion. L'atteignabilité CPU reste ouverte. Deux tests ciblés et 3 847 tests Python réussissent, dix sont ignorés. Rejeux `/workspace/work/resume-audits/pr223-sim-final/` et `/workspace/work/resume-audits/pr223-formal-final/run-zc_f9x09/summary.json`. CI et audit d'archives restent à constater.

### Jalon #224 en brouillon

Le [contrat #224](core-load-waw-pr224.md) mesure le hazard WAW sur huit trajectoires. En profil direct sous délai load de 32 fronts, le writer vers la même destination attend les 32 fronts. Avec une destination distincte il entre en EX au grant du load, et le consommateur RAW attend ensuite 31 fronts. Les signatures sont 14 et 26. Les 68 essais hérités, deux tests ciblés et 3 849 tests Python réussissent, dix sont ignorés. Rejeu `/workspace/work/resume-audits/pr224-load-waw-final/run-nnbty04s/summary.json`. CI et audit d'archives restent à constater. Reprendre par les écritures physiques du port A pendant l'attente du load, puis le chemin du retrait et les annulations.

### Jalon #225 en brouillon

Le [contrat #225](core-load-register-provenance-pr225.md) relit 404 fronts dans les huit trajectoires #224 avec les ports physiques tracés. Les quatre essais à délai 32 ont chacun 31 écritures de zéro à `x3` avant réponse, puis une écriture de 19. Les quatre essais à délai 1 écrivent seulement 19 sur le port A. Les huit signatures restent identiques. Deux tests ciblés et 3 851 tests Python réussissent, dix sont ignorés. Rejeu `/workspace/work/resume-audits/pr225-load-register/run-l8hqmv_w/summary.json`. CI et audit d'archives restent à constater. Reprendre par les conditions de sélection de la donnée LSU et les annulations, puis relier les transferts avec un oracle ISA externe.

### Jalon #226 en brouillon

Le [contrat #226](core-branch-load-pr226.md) réconcilie huit trajectoires. Le mot de `0x118` est reçu sur OBI dans les huit. Avec BEQ pris, il est écarté à l'admission et ne produit pas l'écriture physique de 7 observée dans les quatre témoins BNE. Dans le profil direct retardé, l'événement de direction prise arrive 31 fronts avant la réponse du load et l'instruction cible entre au cycle 48. Signatures 26 et 14. Deux tests ciblés et 3 853 tests Python réussissent, dix sont ignorés. Rejeu `/workspace/work/resume-audits/pr226-branch-load-final/run-j59ah5zu/summary.json`. CI et audit d'archives restent à constater. Reprendre par l'identité de la redirection et les annulations côté mémoire, avec une trace d'événements architecturaux explicite.

### Jalon #227 en brouillon

Le [contrat #227](core-branch-store-pr227.md) réconcilie huit trajectoires. Le store de `0x118` est reçu sur OBI instruction dans les huit cas, admis et visible à `0x48` seulement dans les quatre témoins de poursuite séquentielle. En direct avec délai load de 32, le store attend 30 fronts et sa requête est acceptée au front de réponse du load. La signature terminale vaut 26 dans les huit essais. Deux tests ciblés et 3 855 tests Python réussissent, dix sont ignorés. Rejeu `/workspace/work/resume-audits/pr227-final/run-cc_38zv4/summary.json`. CI et audit d'archives restent à constater. Reprendre par la provenance PC/mot à la frontière EX/LSU et par l'observation d'un transfert et de son éventuelle annulation avant le rapprochement ISA externe.

### Jalon #228 en brouillon

Le [contrat #228](core-pipeline-external-isa-pr228.md) confronte 11 images uniques au moteur indépendant épinglé #214. Les 99 pas et 31 opérations de mémoire externes rapprochent 56 profils de bus et 52 traces d'admission, en gardant les empreintes des huit campagnes parentes. Deux tests ciblés et 3 857 tests Python réussissent, dix sont ignorés. Rejeu `/workspace/work/resume-audits/pr228-isa/run-pidfkw72/summary.json`. CI et audit d'archives restent à constater. Reprendre par une trace matérielle PC/mot attribuant l'effet mémoire au transfert EX/LSU, puis par les événements annulés et le retrait.

### Jalon #229 en brouillon

Le [contrat #229](core-memory-provenance-pr229.md) attribue 52 transactions à leur couple PC/mot sur les seize trajectoires #226–227. Le banc compte 869 échantillons EX et 56 fronts d'attente cumulés. Au cycle 47 du témoin direct retardé, la réponse du load à `0x110` coïncide avec le grant du store de `0x118`, qui reçoit sa réponse au cycle 48. Rejeu Cloud `/workspace/work/resume-audits/pr229-memory-final/run-05x808yv/summary.json`. La suite Python donne 3 858 réussites et dix ignorés. CI et audit d'archives restent à constater. Reprendre par l'attribution des opérations de l'oracle ISA externe à leurs PC/mots, puis par la séparation des battements LSU d'un même accès désaligné.

### Jalon #230 en brouillon

Le [contrat #230](core-memory-isa-pr230.md) rapproche les 52 effets alignés des seize trajectoires #229 en rattachant chaque callback de l'oracle externe au pas qui l'a émis. Le rejeu Cloud `/workspace/work/resume-audits/pr230-isa/run-oz_ib9u5/summary.json` et le contre-audit de l'archive locale concordent. La suite compte 3 859 tests réussis et dix ignorés. CI et audit d'archives restent à constater. Reprendre par les accès mot franchissant une limite de mot et les rattacher à plusieurs battements sans compter plusieurs instructions.

### Jalon #231 en brouillon

Le [contrat #231](core-split-word-pr231.md) relie les battements OBI des offsets 0 à 3 à une admission unique par instruction. Huit trajectoires, 84 transactions, 398 échantillons EX et 28 battements pour les seize accès testés. Les trois offsets non alignés retrouvent les masques `e/1`, `c/3` et `8/7` en lecture et en écriture et la même valeur de signature. Rejeu `/workspace/work/resume-audits/pr231-split-final/run-y_a2bktt/summary.json`. Quatre tests ciblés et 3 863 tests Python réussissent, dix sont ignorés. CI et audit d'archives restent à constater. Reprendre par SH/LH/LHU au seuil de mot et ses témoins dans un seul mot.

### Jalon #232 en brouillon

Le [contrat #232](core-split-halfword-pr232.md) distingue l'offset impair 1 à battement unique et l'offset 3 à deux battements. LH et LHU diffèrent quand le bit 15 vaut 1. Seize trajectoires, 188 transactions, 870 échantillons EX et 60 battements pour les 48 accès demi-mot. Rejeu `/workspace/work/resume-audits/pr232-half-final/run-83y6vvpq/summary.json`. La suite donne 3 867 tests réussis et dix ignorés. Rejeu #231 et audit d'archive locale concordants, CI et audit distant à constater. Reprendre par les masques, l'adresse de phase et la rotation des données du LSU au niveau de ses ports.

### Jalon #233 en brouillon

Le [contrat #233](lsu-byte-lanes-formal-pr233.md) prouve l'adresse, les voies et la rotation de données pour les phases valides du LSU et de son adaptateur OBI épinglés. Le contre-exemple du mutant retrouve un masque de première phase `8` contre le masque `1` du second battement. Rejeu avec matérialisation des sources `/workspace/work/resume-audits/pr233-formal-ci-entry/run-34g4ae6y/summary.json`. Huit tests ciblés et 3 875 tests Python réussissent, dix sont ignorés. CI et audit d'archives restent à constater. Reprendre par les latences dissymétriques des deux battements puis par l'origine de la valeur reconstituée.

### Jalon #234 en brouillon

Le [contrat #234](core-split-latency-pr234.md) observe huit trajectoires avec réponses `8/1` et `1/8`, 100 transactions et 482 fronts. Douze accès LW/LH/LHU réconcilient le premier mot conservé et la valeur WB finale. Rejeu Cloud `/workspace/work/resume-audits/pr234-latency-verified/run-9vt71w6q/summary.json`. La suite donne 3 879 tests réussis et dix ignorés, et les 140 essais précédents sont rejoués. CI et audit d'archives restent à constater. Reprendre par une preuve séquentielle sur le LSU isolé avec données symboliques et hypothèses écrites sur les deux réponses, puis revenir à la retraite et aux limites des erreurs mémoire.

### Jalon #235 en brouillon

Le [contrat #235](lsu-split-load-formal-pr235.md) prouve par induction l'assemblage sériel à l'offset 3 sur le LSU et l'adaptateur OBI épinglés. Trois témoins de couverture et un contre-exemple du moniteur mutant sont relus aux ports du module officiel. Rejeu avec matérialisation des sources `/workspace/work/resume-audits/pr235-formal-final/run-eqinc9yg/summary.json`. La suite donne 3 879 tests réussis et dix ignorés. CI et audit d'archives restent à constater. Reprendre par le cas de grant simultané à la première réponse, puis par la trace des événements architecturaux et ses limites.

### Jalon #236 en brouillon

Le [contrat #236](lsu-overlapped-load-formal-pr236.md) prouve l'assemblage à l'offset 3 en incluant le deuxième grant simultané à la première réponse. Les trois couvertures et le mutant ont cette coïncidence. Le compteur LSU vaut un de part et d'autre du front. Le rejeu sériel conserve ses verdicts. Rapports `/workspace/work/resume-audits/pr236-overlap-final/run-s_723xrc/summary.json` et `/workspace/work/resume-audits/pr236-serial-regression/run-wwtqp9u5/summary.json`. Suite Cloud 3 879 tests réussis, dix ignorés. CI et audit d'archives restent à constater. Reprendre par les offsets 1 et 2 de LW.

### Jalon #237 en brouillon

Le [contrat #237](lsu-split-assembly-offsets-pr237.md) prouve l'assemblage de LW à tous ses offsets fractionnés et conserve les deux profils demi-mot à l'offset 3. Cinq couvertures et un mutant sont relus. Rapports `/workspace/work/resume-audits/pr237-offsets-final/run-paq5_c21/summary.json`, `/workspace/work/resume-audits/pr237-overlap-regression/run-s0pzf9ls/summary.json` et `/workspace/work/resume-audits/pr237-serial-regression/run-mrwdzuuz/summary.json`. La suite donne 3 879 tests réussis et dix ignorés. Rejeu #234 réussi, CI et audit d'archives restent à constater. Reprendre par les effets OBI des stores fractionnés au front de chaque grant, puis par le périmètre des erreurs et le retrait.

### Jalon #238 en brouillon

Le [contrat #238](core-split-store-visibility-pr238.md) vérifie la visibilité distincte des deux grants dans la RAM du banc sur douze trajectoires. Huit cas fractionnés donnent 64 fronts intermédiaires avec seul le premier mot modifié et quatre témoins à un seul grant. 134 transactions et 649 fronts sont recoupés. Rejeu Cloud `/workspace/work/resume-audits/pr238-store-verified/run-x0t_y_lb/summary.json`. La suite donne 3 880 tests réussis et dix ignorés. Rejeu des 148 essais hérités et audit d'archive locale réussis, CI et audit d'archives distants à constater. Reprendre par les réponses d'erreur sur le LSU et l'attribution de l'information d'erreur à une instruction, puis la retraite.

### Jalon #239 en brouillon

Le [contrat #239](lsu-error-boundary-pr239.md) vérifie les deux attaches à zéro du cœur épinglé et la qualification locale des diagnostics LSU/OBI sous SAT. Le mutant qui confond fil brut et réponse valide produit un contre-exemple. Rejeu Cloud `/workspace/work/resume-audits/pr239-errors-final/run-16ybwqjh/summary.json`, retour #233 `/workspace/work/resume-audits/pr239-lanes-regression/run-widtn47q/summary.json`. La suite donne 3 882 réussites et dix ignorés. CI et audit d'archives restent à constater. Reprendre par une exception accessible dans ce cœur épinglé, en distinguant code d'exception, prévention d'effets du chemin écarté et événement de retrait.

### Jalon #240 en brouillon

Le [contrat #240](core-illegal-after-load-pr240.md) vérifie huit trajectoires avec opcode réservé ou NOP et load de un ou 32 fronts. Dans le profil direct retardé, l'exception est signalée au cycle 19, le load répond au cycle 51, et le handler est recherché au cycle 53. Cause 2, `mepc=0x118`, reprise `0x120` et quatre témoins positifs de store plus jeune. Rejeu Cloud `/workspace/work/resume-audits/pr240-illegal-final/run-dbsd_40d/summary.json`. La suite donne 3 883 tests réussis et dix ignorés. CI et audit d'archives restent à constater. Reprendre par l'oracle ISA de l'exception et l'attribution des événements et effets aux instructions conservées ou annulées.

### Jalon #241 en brouillon

Le [contrat #241](core-illegal-external-isa-pr241.md) confronte deux images externes, 28 pas ISA, huit trajectoires et 36 effets mémoire issus de #240. L'instruction illégale est attribuée au PC `0x118`, sa cause vaut 2 et MRET reprend à `0x120`. Rejeu Cloud `/workspace/work/resume-audits/pr241-isa-final/run-spv43jf0/summary.json`, retour #228 `/workspace/work/resume-audits/pr241-pipeline-isa-regression/run-dzzsersl/summary.json`. La suite donne 3 884 tests réussis et dix ignorés. CI et audit d'archives restent à constater. Reprendre par les événements architecturaux matériels observables et la comparaison de la retraite avec le moteur ISA sans déduire le retrait d'une observation ID.

### Jalon #242 en brouillon

Le [contrat #242](core-split-load-minstret-pr242.md) relie huit trajectoires au compteur `minstret`. Le load fractionné produit un incrément neuf à onze fronts avant sa dernière réponse lorsque le compteur est activé. Les quatre témoins gardent l'événement ID et un delta de zéro sous inhibition. Rejeu Cloud `/workspace/work/resume-audits/pr242-counter-verified/run-xkh95pyj/summary.json`, retour #213 `/workspace/work/resume-audits/pr242-counter-regression/run-_8f6dgow/summary.json`. La suite donne 3 885 réussites et dix ignorés. CI et audit d'archives restent à constater. Reprendre par les événements matériels de fin d'instruction, avec une file d'attribution qui traite distinctement les opérations en vol et celles annulées.

### Jalon #243 en brouillon

Le [contrat #243](official-rvfi-compatibility-pr243.md) réconcilie 232 entrées, 281 sorties, 159 liaisons et 354 diagnostics de ports manquants du wrapper RVFI officiel. Verilator 5.040 réussit l'analyse, mais la construction du C++ échoue au Cloud pour `__Vfork_2__sync`. Trace RVFI non exécutée. Rejeu Cloud `/workspace/work/resume-audits/pr243-final/run-izeldm8s/summary.json`. La suite donne 3 887 tests réussis et dix ignorés. CI et audit d'archives restent à constater. Reprendre par les connexions nécessaires d'un adaptateur observable et l'attribution d'une fin d'instruction distincte des compteurs ID.

### Jalon #244 en brouillon

Le [contrat #244](official-rvfi-observations-pr244.md) exécute le RVFI amont inchangé en désactivant le découpage du C++ généré. Les huit trajectoires donnent 136 lignes, dont 36 opérations mémoire. Le PC, le mot, l'ordre, le drapeau d'exception et les adresses concordent. Les masques de lecture et d'écriture sont inversés au regard de l'OBI et de l'ISA. Les champs données mémoire, prochain PC et cycle d'arrêt sont nuls dans ce corpus. Rejeu Cloud `/workspace/work/resume-audits/pr244-verified/run-w2c13fnb/summary.json`. La suite donne 3 889 réussites et dix ignorés. CI et audit d'archives restent à constater. Reprendre par l'attribution de provenance d'une trace candidate et par la distinction entre la présentation d'un paquet du moniteur et le retrait réel.

## 8 décembre 2026 — Clôture de la pile et catalogue scientifique MCP

Point de départ `main` à `9a67b7fb15938e166bfd4dec3f7850fe34236bf7`,
arbre `531677ce8ad158132815a0bb45b4b181d4e0cefc` identique au head #244.
La CI push [48037252921](https://github.com/Antoine310/scientist_parseur/actions/runs/48037252921)
a 50/50 jobs réussis. La
[clôture permanente](https://github.com/Antoine310/scientist_parseur/pull/244#issuecomment-7515792085)
couvre les 77 PR #168–244. Le contre-audit exécuté lors de cette reprise produit
13 sections, 176 cas CPU et 136 lignes RVFI sur huit trajectoires, avec le
même SHA-256 `ee8f5d9f022bf8f560c79152306c9460ff6793cca94badf96bb51dbfe7370760`
que la certification. Les 36 inversions de masques RVFI et les champs non
qualifiés restent visibles.

Le [catalogue](mcp-scientific-evidence.md) expose dix reçus pour CV32E40P et
CVA6. La validation ciblée donne 24 tests réussis et le vrai échange MCP
stdio passe. Rejeu du formel CVA6 RAS sur les cinq blobs épinglés sous
OSS CAD Suite 2026-11-18, résumé identique octet pour octet à l'archive
`16158526294`. Trois témoins RAS et le contre-exemple mutant sont conservés.
La CI du brouillon et le contre-audit de ses archives restent à constater.
Les prochaines étapes sont la réservation d'un lot indépendant pour tester
le transfert et le protocole comparatif RTL brut, index, MCP. La preuve
locale, la couverture dirigée et le retrait architectural restent séparés.

## Jalon de transfert et pilote comparatif

Le brouillon [#245](https://github.com/Antoine310/scientist_parseur/pull/245)
est publié au head `708ebb0fd1d690da53fd6822474c62418bb8251c`. La CI
[48055052265](https://github.com/Antoine310/scientist_parseur/actions/runs/48055052265)
était en cours lors de la préparation du jalon suivant.

Le [pilote agent](agent-evaluation-pilot.md) réserve le décodeur compressé
CVA6, distinct du RAS utilisé pour la mise au point. Contre-audit de
l'archive `16156594245`, quatre xUnit gold, quatre contre-exemples mutants
contrôlés par l'oracle ISA. Le rejeu gold Verilator produit 9 216 vecteurs
et un résumé identique à l'archive. Les trois paquets comparatifs
partagent sept questions, une permutation déterministe et les mêmes
plafonds de tokens. 37 tests locaux ciblés réussis. L'échange MCP réel et
le score sur contrôles synthétiques passent. Campagne avec un modèle et
lot indépendant tenu secret encore à exécuter. Le relevé du protocole et
les questions de calibrage sont versionnés pour reprise.

## Jalon hors processeur

Le [contrat AXI-Stream](axis-register-queue-proof.md) réutilise le corpus
`verilog-axis` épinglé et prouve la sûreté ordonnée de `axis_register`
en mode skid 16 bits avec champs annexes actifs. La preuve PDR passe,
trois objectifs de couverture et un contre-exemple de l'oracle perturbé
sont rejoués par un second oracle Python sur les ports. L'induction SMTBMC
initiale restait `UNKNOWN`. Écrivains et analyse structurelle historiques
inchangés. Le job formel existant doit publier les reçus de CI. L'ingestion
MCP de ce bloc reste à faire après vérification de leur provenance exacte.

## Jalon de vérification des références

Le registre AXI-Stream est publié en [#247](https://github.com/Antoine310/scientist_parseur/pull/247)
au head `71316c6d22213b5878697c403ef616f99c434a94`. Le job formel du
[run 48056500037](https://github.com/Antoine310/scientist_parseur/actions/runs/48056500037)
est réussi. Archive `16165579568`, SHA-256
`6852e1b088e683afef9cb0de73d5f6649f2a5b192f1ed6aa4ce990b7a498a2a7`.
Le résumé CI est identique au Cloud. Le contre-audit reconstruit les trois
couvertures et le contre-exemple négatif. La suite Cloud sur ce head donne
3 905 tests réussis, 10 ignorés.

Le jalon suivant expose les deux reçus AXI-Stream via MCP et contrôle les
références d'archives originales avec `rtlprep verify-evidence`. Les
13 références de CV32E40P, CVA6 et verilog-axis sont vérifiées hors ligne.
Les limites des observations RVFI restent celles de #244. La campagne
d'agents reste ouverte. Les CI des brouillons et leurs certifications se
suivent sur GitHub.

## Jalon du premier essai local apparié

Les #245, #246 et #247 sont certifiées pré-fusion, 50/50 jobs sur chaque
paire base/head. Les rapports d'audit historique sont identiques au
main de référence. [#245](https://github.com/Antoine310/scientist_parseur/pull/245#issuecomment-7516586224),
[#246](https://github.com/Antoine310/scientist_parseur/pull/246#issuecomment-7516746010),
[#247](https://github.com/Antoine310/scientist_parseur/pull/247#issuecomment-7516765637).

Le [premier essai apparié](local-agent-pilot-results.md) a exécuté un
Qwen2.5-Coder-0.5B Q4_K_M local sur les trois conditions. Bilan observé,
0/7 dans chaque condition, et chaque réponse est l'entier `1`. Toutes les
réponses et consommations de tokens sont enregistrées. Aucun effet
généralisable estimé pour MCP avec ce pilote. Prochain chantier
d'évaluation, contrôles de capacité en contexte plus court, questions
annotées indépendamment sur plusieurs blocs, répétitions et modèle
suffisamment capable pour comparer l'apport documentaire et le raisonnement.

## Jalon de calibration unitaire des agents

Point de départ `aa5b91e586d0e6066caa468c58b06fd2a9face03`, la
[#249 certifiée](https://github.com/Antoine310/scientist_parseur/pull/249#issuecomment-7517147099).
Le [contrôle de capacité](agent-capability-calibration.md) sépare désormais
les questions courtes et typées de la comparaison des sources. Le Qwen
local de #249 obtient 3/8 et une réponse non soutenue sur un inconnu.
Le reçu brut et le score sont versionnés. Critère exploratoire fixé avant
exécution, 7/8 et abstentions exactes. Modèle non qualifié sur ce lot.

## Jalon de notation appariée

La [notation](agent-paired-campaign.md) distingue faits accessibles dans
le RTL commun, données d'archives et inconnus. Les erreurs d'exécution
restent au dénominateur. Les écarts appariés sont calculés par question et
répétition. Tests sur contrôles synthétiques, sans nouvelle estimation
d'effet MCP. Le premier modèle reste sous le seuil du contrôle de capacité.

## Jalon du codeur de priorité

Le [contrat](priority-encoder-contract.md) couvre huit configurations du
codeur verilog-axis épinglé, quatre largeurs et deux ordres. Le Cloud a
vérifié 600 vecteurs, une preuve SBY positive et le contre-exemple de
l'oracle inversé. Les sorties de charge utile sur zéro restent hors
contrat et leurs observations sont archivées. L'index et le graphe
historiques conservent leur périmètre. CI et contre-audit à constater.

## Jalon de simulation du récepteur UART

Le [banc wbuart32](wbuart32-receiver-observations.md) a exécuté 6 549
échantillons sur deux profils 8N1. Les quatre octets valides par profil,
les défauts de stop et le break sont vérifiés. Les traces montrent aussi
un strobe tardif après stop erroné et au relâchement du break. L'hypothèse
initiale de suppression n'est pas retenue. L'archive doit préserver les
deux flux de stimuli et d'échantillons. CI et contre-audit à constater.

## Jalon MCP et benchmark sur deux blocs externes

Le [lot externe](external-rtl-agent-packets.md) expose quatre résultats de
preuve et simulation depuis l'archive `16169287114` du job formel réussi
de #253. Les quatre références d'archive sont vérifiées. Les lignes UART
d'échantillons concordent octet pour octet. La ligne finale d'Icarus
contient le chemin local du banc et explique seule la différence des
empreintes de logs bruts.

La génération réelle slang/MCP prépare 18 paquets, six questions et six
ordres appariés. La notation des 108 lignes de contrôle synthétiques
passe. Qwen3-0.6B Q4_K_M obtient 3/8, comme le premier modèle, avec les
deux abstentions attendues exactes. Aucun des deux ne passe le seuil
préétabli. L'inférence comparative sur ce lot reste ouverte. Les CI des
cinq brouillons et certifications sont suivies sur GitHub.

## Reprise pilotée vers le cœur CVA6

La [feuille de route de pilotage](roadmap-pilotage-2026-12-08.md) est
importée octet pour octet depuis `212c0433355dfdee41d8cc92e695fdb5a4b73e8a`.
Le [journal CVA6](pilotage-lot-cva6.md) donne l'état A–K contradictoire et
les quatre contrats indicatifs. Les 10 brouillons antérieurs restent
candidats et leurs 500 jobs et certifications pré-fusion ont été
réconciliés via GitHub.

Le [premier import](cva6-core-filelist-import.md) relie les filelists
officielles et quatre checkouts épinglés. 225 sources, sept includes
déclarés et deux listes. Le contrôle négatif garde l'absence de manifeste
si la configuration manque. L'élaboration et les includes transitifs
restent ouverts. La prochaine étape est l'élaboration effective du top
CVA6 avec oracle de hiérarchie. CI du nouveau brouillon à constater.

## Reprise après l'élaboration native CVA6

La [comparaison stricte](cva6-core-native-elaboration.md) conserve les deux
erreurs RV32. Le top officiel RV64 `cv64a6_imafdc_sv39` passe dans slang
12.1 et 11 points d'ancrage sont confirmés. Un export de six corps dépasse
le budget AST de 256 Mio. Le runner coupe la production au premier octet
au-delà de la limite. Index et graphe complets ouverts. Aucune preuve
fonctionnelle ni trace CPU CVA6 produite par ce lot.

La [revue du lot](pilotage-lot-cva6.md) donne l'écart de séquence,
les nouveaux IDs de dette et les prochains contrats. Les drafts de ce
lot gardent leurs résultats de CI et audits en commentaires GitHub.

## Projection hiérarchique conjointe CV32E40P et CVA6

Le [contrat natif](native-cpu-hierarchy.md) produit une projection
versionnée des instances et ports sans exporter les corps AST. La
comparaison locale compte 24 instances et 822 ports sur CV32E40P avec
accord complet sur ces champs, et 404 instances et 4 121 ports sur
CVA6 RV64. Sept ancrages sont vérifiés sur le RV64, avec rejeu
déterministe. Le RV32 demeure refusé. Les preuves et graphes CVA6
complets restent ouverts. CI et certification à constater.

## Deux signatures architecturales partagées

Le [banc CVA6](cva6-shared-architectural-signature.md) réutilise les deux
programmes de #203. Verilator 5.040 et l'adaptateur AXI observent deux
signatures distinctes au même emplacement que l'oracle ISA et le banc
OBI historique. Deux requêtes et quatre beats de lecture par image.
Les contrôles négatifs refusent l'octet falsifié dans chaque copie de
journal. La portée est l'effet mémoire dirigé. Le retrait, les loads,
les variantes de latence et la branche restent ouverts. La revue A–K
et les trois prochains travaux figurent dans le journal de pilotage.

## 9 décembre 2026 — load AXI et attente dirigée (#259)

Le [contrat mémoire du lot CVA6](pilotage-lot-cva6.md#load-externe-et-délai-dirigé)
rejoue les images #204 sur le cœur RV64 officiel. Les deux chemins
donnent 17 et 115 à l'adresse 0x44 après un load en 1 ou 32 cycles.
Les deux images #203 et les six négatifs par mutation de la signature
passent sur Verilator 5.040 en Cloud. Les traces #204 comportent chacune
quatre requêtes AR, sept beats R et trois effets mémoire réconciliés.
La CI et son audit restent à consigner dans la PR. Le prochain jalon
reprend les stores gardés #227 avec le même oracle ISA commun. Les
contrats de retrait et de couverture restent ouverts.

## 9 décembre 2026 — store conditionnel (#260)

Les quatre programmes #227 passent sur le binaire Cloud de la #259,
avec le banc identique. Le nouveau contrôle vérifie que les octets du
SW de `0x80000018` sont visibles dans un beat R et rapproche les
transactions data avec l'oracle ISA. Deux stores conditionnels attendus
sur les quatre cas, exactement deux observés. Quatre perturbations
de la signature sont refusées. Une transaction surnuméraire sur le
chemin pris est aussi refusée par le test. CI et audit à consigner dans
la PR. La suite caractérise un paramètre temporel du transport AXI.

## 9 décembre 2026 — cadence des beats de fetch (#261)

Rejeu complet du banc CVA6 sur Verilator 5.040. Quatorze profils
validés, dont quatre profils de cadence ROM et quatre cas de store
conditionnel. Les deux images de démarrage conservent leurs signatures
avec trois cycles libres entre beats. La fenêtre se termine au cycle
291 au lieu de 288 sur les deux profils retardés. L'oracle refuse un
délai déclaré incompatible avec le journal. CI et audit à consigner
dans la PR. Le prochain lot compare des liaisons de ports fondées sur
les sources épinglées de CV32E40P et CVA6.

## 9 décembre 2026 — jointure exacte de liaisons de ports (#262)

Le backend natif produit un reçu ciblé sur 16 ports dans les mêmes
configurations CV32E40P et CVA6 que la #257. Les annotations gelées
retrouvent six liaisons et deux refus par cœur sur le Cloud, avec
provenance d'usage et de déclaration. Le mode historique du projecteur
est préservé. Le reçu est séparé du graphe et l'audit de son archive CI
reste à consigner. Le prochain volet prépare l'import explicite
d'Ibex sur un périmètre épinglé.

## 9 décembre 2026 — inventaire officiel Ibex (#263)

Le corpus Ibex est épinglé à `743aa1ac58a274d569e91814fc1b53e54ff804dd`.
Le Cloud vérifie 24 sources ordonnées dans trois fichiers CAPI et
17 entrées dans `ibex_core.f`, avec huit sources propres à CAPI et une
propre à la liste historique. Le reçu d'inventaire des entrées
directes est indépendant de l'élaboration. CI et audit à consigner
dans la PR. Le prochain jalon résout les primitives exigées pour la
configuration native RV32 par défaut d'`ibex_core`.

## 9 décembre 2026 — Ibex RV32 natif strict (#264)

Deux projections Cloud déterministes de la configuration par défaut
d'`ibex_core` sur Slang 12.1.0. 32 instances, 813 ports et dix ancres
contre le RTL épinglé. Le retrait d'`ibex_pkg.sv` est refusé avec un
diagnostic de paquet inconnu. Le premier essai, qui retirait
`prim_mubi_pkg.sv`, compile toujours et reste consigné comme une
limite de la notion de dépendance. CI et audit à consigner. La suite
vise la provenance des includes ouverts par le compilateur.

## 9 décembre 2026 — provenance des includes natifs (#265)

Le Cloud rapproche les tampons Slang des blobs Git et des directives
originales sur trois profils. CVA6 RV64 donne 20 ouvertures sur sept
headers. Ibex donne 71 ouvertures à 26 sites sur cinq headers,
incluant des directives imbriquées. Le profil CV32E40P n'a ouvert
aucun header. Le cas de fixture imbriqué, la branche inactive et le
refus par empreinte altérée sont contrôlés par pytest. L'empreinte du
graphe historique conserve son contrat. CI et audit à consigner.

## 9 décembre 2026 — deux signatures ISA sur Ibex (#266)

Verilator 5.040 reproduit les images #203 sur `ibex_core` et la
banque de registres FF officielle. Deux signatures de 4 et 5 à
`0x40`, deux refus de signature mutée et 22 associations
d'instructions entre grant et réponse. Les preuves historiques
restent intactes. CI et audit à consigner. La prochaine extension
porte sur le load aligné et les deux délais de réponse #204.

## 9 décembre 2026 — load Ibex et attente dirigée (#267)

Le banc Ibex rejoue six profils dont quatre délais/branches #204.
Les lectures demandées au cycle 9 répondent au cycle 10 ou 41.
Chacun des quatre cas retrouve les trois effets mémoire de l'oracle
ISA et les signatures 17 ou 115 à `0x44`. Les images #203 sont
conservées et les contrôles négatifs refusent les mutations de
signature, de délai et de données. CI et audit à consigner. Le
prochain jalon prépare la consultation MCP de reçus comparables.

## 9 décembre 2026 — reçus de mémoire alignée via MCP (#268)

Le [catalogue multi-cœurs](shared-cpu-memory-evidence.md) réconcilie
dix profils et 30 effets #204. Cloud, deux profils OBI CV32E40P et
quatre AXI CVA6 recalculés sur archives, quatre profils Ibex recalculés
sur le rejeu local. 20 tests de catalogue, archive et protocole
réussis. Les tests MCP vérifient la consultation typée et le refus
d'exposer une preuve formelle pour ces observations. La production
avec les trois archives GitHub et la certification complète sont
à consigner par commentaire permanent. Les brouillons #259–268
restent empilés. La revue A–K du lot et les prochaines étapes sont
dans [le journal de pilotage](pilotage-lot-cva6.md#revue-après-le-lot-259268).

### Catalogue et recette d'archive publiés

Les dix pointeurs sont vérifiés sur les trois vrais ZIP GitHub.
Les vérifications portent sur 30 effets mémoire et les rapports
retrouvés par leurs empreintes exactes. Catalogue candidat
`evidence/shared-cpu-memory-pr268.json`, SHA-256
`80c7d70f2465e4a22d5c1b19956e2be41bc4c9ae0205970f90c01766007f9df9`.
La suite Cloud au jalon #268 a exécuté 3 957 tests, avec dix
ignorés. Les requêtes stdio du catalogue candidat sont exercées
pour les trois designs. Les CI des heads successifs et leurs
certifications sont consignées dans les PR.

## 9 décembre 2026 — clarification v1.1 et pilote de représentation (#269)

La [feuille de route v1.1](roadmap-pilotage-2026-12-08.md#01-finalité-scientifique--clarification-du-9-décembre-2026)
reprend intégralement le commit mainteneur
`4d9f95997ea5ee225b2579ed0aacc5fbd797abfa`. La section 0.1
explicite l'hypothèse centrale. RTLPrep transforme le RTL en
représentations dont l'efficacité pour les LLM doit être mesurée.
L'analyse, la simulation et les preuves servent à produire et
valider les faits représentés. Les ajouts du dernier lot sont
préservés dans le journal de pilotage et la transmission.

Le [pilote I1/C1](evidence-representation-pilot.md) part de la
[#268 certifiée](https://github.com/Antoine310/scientist_parseur/pull/268#issuecomment-7536990795)
sur `c5930ffab9cb1c37fc5462d0e9da5259b568c743`. Trois
représentations reconstruisent les mêmes faits sur un catalogue
mémoire multi-cœurs et un reçu formel d'une petite IP. Le Cloud
donne 13 795, 8 120 et 8 416 octets pour le premier cas, puis
971, 1 038 et 1 124 octets pour le second. Les quatre contrôles
négatifs sont refusés. Les 23 tests ciblés passent. Le pilote
mesure les octets et la fidélité, sans campagne de modèle.
La CI du nouveau brouillon et le contre-audit de son archive
seront consignés dans la PR. Les autres axes A–K, les preuves
acquises, les refus et les dettes restent au registre.

## 9 décembre 2026 — tâches appariées sur les représentations (#270)

Le [contrat I1/C1](pilotage-representation-opentitan.md#corpus-dentraînement-du-protocole-i1)
gèle huit tâches et le corrigé évaluateur avant implémentation.
Le Cloud a produit 24 paquets. Pour chaque tâche, les instructions
restent identiques et seul le contexte sérialisé varie. Les paquets
contiennent les sources validées de la #269 et la question visible.
Le corrigé et la classe de notation sont réservés au score. Deux
tests vérifient l'appariement et le refus d'une vue altérée. La CI
et le contre-audit restent à consigner. Le prochain contrat fixe
la notation et la vérification des métadonnées des soumissions.

## 9 décembre 2026 — notation appariée (#271)

Le score exige les 24 essais associés aux empreintes des paquets
et à une même déclaration de modèle, révision, paramètres et
budgets. Il distingue exactitude typée, citations complètes,
abstention, affirmation insuffisamment étayée et essais
interrompus. Quatre tests synthétiques Cloud vérifient ces
distinctions et les refus. Les métadonnées sont des déclarations
du runner et les temps ou tokens mesurés devront être vérifiés
avec ses transcriptions. Aucun score de modèle n'est revendiqué.
CI et audit à consigner. La suite mesure la tokenisation des
paquets réels et conserve l'écart avec les tailles en octets.

## 9 décembre 2026 — coût tokenisé des paquets (#272)

Les [comptes de tokens](pilotage-representation-opentitan.md#mesure-du-coût-tokenisé)
sont mesurés sur deux tokenizers épinglés, Qwen2.5 Coder et
TinyLlama. Sur les dix reçus, la factorisation JSON donne
2 437 au lieu de 4 811 et 2 959 au lieu de 5 539 tokens.
Le reçu unique présente un surcoût avec les deux tokenizers.
Le rapport distingue le contexte du contenu complet des
messages. CI et audit à consigner. Le prochain contrat mesure
la sélection explicite du contexte par architecture.

## 9 décembre 2026 — sélection du contexte par architecture (#273)

Le sélecteur traite les noms explicitement présents dans les
questions. Les huit contextes passent de 62 à 38 occurrences de
reçus, avec les 24 omissions identifiées. Les cinq tâches
étayées gardent toutes leurs citations de référence. Les trois
questions insuffisamment étayées restent distinctes du filtre.
Une sélection qui dépasse le budget d'octets est refusée en
entier. Deux tests et le rejeu Cloud réussissent. CI et audit à
consigner. Le prochain jalon rapproche ces sélections de la
consultation MCP en stdio.

## 9 décembre 2026 — parité directe et MCP (#274)

Les huit sélections directes rejoignent les mêmes 38 reçus
via le serveur MCP réel en stdio. Le rejeu Cloud effectue 20
appels utiles par pages de deux et deux requêtes absentes
de contrôle. L'empreinte du catalogue, les identités, les
valeurs et les continuations sont vérifiées. Trois tests
refusent une source différente, une page tronquée et une
continuation qui n'avance pas. Le gain de l'interface pour
un modèle reste à mesurer. CI et audit à consigner. Le lot
passe au transfert OpenTitan des contrats structurels et
temporels sur deux arbitres.

## 9 décembre 2026 — transfert structurel OpenTitan (#275)

Deux arbitres OpenTitan sont épinglés à
`fc1fb41c808f8d22a992c6e6240264126e4af788`. L'élaboration Cloud
retrouve 19 ports de top ancrés, 23 ports dans les deux hiérarchies
et quatre headers réellement ouverts par profil. L'absence de
l'unité de sélection PPC provoque un refus de compilation.
CI et audit à consigner. Le prochain contrat confronte les
sorties de l'arbitre fixe aux configurations et vecteurs gelés.

## 9 décembre 2026 — oracle de priorité fixe OpenTitan (#276)

Verilator 5.040 rejoue l'arbitre fixe officiel sur N=3, 5 et
8, avec un octet de données par voie. Les 595 vecteurs
comprennent chaque masque de requêtes avec les deux valeurs de
ready et les contrôles de reset. L'oracle de priorité de
plus petit indice retrouve 586 sélections valides, dont 293
bloquées et 293 grants. Les neuf cas sans sélection laissent
l'index et le payload hors contrat. Les trois perturbations de
grant sont refusées. La première compilation du banc pointait
une dépendance de paquet manquante. Les unités ont été ajoutées
explicitement dans leur ordre épinglé. CI et audit à consigner.

## 9 décembre 2026 — chronologie PPC OpenTitan (#277)

Les trois profils PPC ajoutent 68 vecteurs. L'oracle de
rotation par position de recherche retrouve 56 sélections,
12 blocages valides et 44 grants. Les traces montrent la
rétention du candidat bloqué quand une requête d'indice plus
faible arrive, la rotation après acceptation, le retour en
début de liste et le reset dirigé. Les 595 vecteurs fixes
sont rejoués dans la même campagne. Les six mutations de
grant sont refusées. Cinq tests ciblés passent. CI et audit à
consigner. La suite formalise la relation entre le masque
physique et la position de recherche.

## 9 décembre 2026 — induction locale sur le PPC (#278)

Trois preuves inductives et trois couvertures SBY/Bitwuzla
passent sur les profils N=3, 5 et 8. Le contrôle négatif ne
fait plus avancer le curseur de référence après le grant.
Le BMC le réfute et conserve une trace VCD. Le contrat porte
sur le masque et les ports du véritable PPC, après le reset
initial échantillonné. La donnée garde la portée des cycles
avec sélection valide. CI et audit à consigner. La fin de lot
revient à l'évaluation appariée du corpus I1.

## 9 décembre 2026 — pilote LLM calibré et publication intermédiaire (#279)

Les deux calibrations Cloud sont conservées. Qwen2.5 Coder
1,5B obtient 6/8 avec une affirmation injustifiée. La version
3B obtient 8/8 et franchit le seuil prédéfini. Le runner apparié
a démarré sur le 3B, avec un paquet par essai et cache désactivé.
À ce jalon, le score des 24 essais et le contre-audit complet
restent en cours. Le corpus public sert au développement et ne
permet pas une conclusion sur du matériel inédit.

### Résultat enregistré du pilote #279

Les 24 sorties brutes du 3B et les deux calibrations sont
versionnées. Les trois vues donnent 4/8, 3/8 et 3/8 réponses
exactes, et 2/8, 1/8 et 0/8 réponses exactes avec toutes leurs
citations. Le modèle donne une réponse aux trois questions
insuffisamment étayées dans chaque vue. Les tokens d'entrée
effectifs sont 30 370, 16 176 et 17 598. Le pilote étaye une
économie d'entrée pour les deux vues factorisées sur ce
corpus. L'incertitude hors corpus et l'abstention restent
ouvertes. Les neuf PR précédentes de ce lot sont certifiées
pré-fusion. Le dernier commit #279 attend la CI et le
contre-audit. La [revue A–K](pilotage-representation-opentitan.md#revue-ak-après-les-dix-brouillons)
conserve tous les axes et leurs dettes.

## 9 décembre 2026 — catalogue OpenTitan qualifié (#280)

Le [catalogue](../evidence/opentitan-arbiters-pr280.json) reconstruit
six observations, trois preuves et trois couvertures sur les ZIP
certifiés #277 et #278. Les 12 pointeurs et les 663 vecteurs ont été
réconciliés hors ligne. Les tests et la consultation MCP distinguent
les trois statuts sur des fiches de même révision. Le modèle muté
reste une preuve de l'efficacité du contrôle négatif. CI et audit à
consigner. La suite confronte les représentations au RTL officiel.

## 9 décembre 2026 — référence RTL du pilote OpenTitan (#281)

Sept tâches ont été préenregistrées avec leurs oracles.
Les 21 paquets portent la même question par groupe. Le
contexte RTL complet livre 252 lignes sur deux fichiers,
la sélection lexicale 164 lignes et la vue de preuves trois
fiches. Les octets de contexte donnent respectivement 9 712,
6 814 et 4 569. Les différences de disponibilité sont annotées
par modalité et les références de citation sont réservées au
juge. Python et préparation Cloud réussis. CI et audit à
consigner. Le prochain jalon mesure les réponses sur les
trois conditions avec le même modèle et les mêmes budgets.

## 9 décembre 2026 — exécution appariée OpenTitan (#282)

Le runner reprend le modèle 3B et la calibration certifiée de
la #279. Trois contrôles de score vérifient les citations
possibles, les oracles par modalité et le refus d'un cache utilisé.
Les 21 essais ont démarré sous les paramètres préenregistrés.
Ce jalon intermédiaire sauvegarde le protocole et le runner.
Les résultats du modèle, la CI finale et son audit restent
en cours.

### Résultats publiés du pilote #282

Les 21 sorties du modèle 3B sont conservées. Les trois modalités
obtiennent 3/4 sur les tâches communes et 0/4 avec le support
complet. Les six questions indisponibles par modalité reçoivent
une réponse injustifiée. Le RTL complet, la recherche lexicale
et les fiches consomment 25 315, 19 204 et 11 448 tokens d'entrée
au total. Le [rapport du lot](pilotage-arbitres-rtl.md#résultat-apparié-du-pilote)
consigne les limites et la méthode de reproduction. La #280
est certifiée après relance du job dont l'installation Verilator
avait échoué. La #281 est certifiée sur son premier run. Le
dernier commit #282 attend son audit CI.

## 9 décembre 2026 — clôture du lot OpenTitan et diagnostic (#283)

La [#282 est certifiée](https://github.com/Antoine310/scientist_parseur/pull/282#issuecomment-7563790554)
sur `71c6dfe24415487ae6847f1c75112fcfae8a18b6`, CI 50/50.
Le [lot I1 suivant](pilotage-citations-abstention.md) commence
par reclassifier 45 sorties archivées. Les 22 références non
résolues y côtoient 19 réponses exactes privées de support
complet. Quinze affirmations portent sur une information
indisponible. Les barèmes historiques sont conservés.
Les deux tests ciblés et le diagnostic Cloud réussissent.
CI et audit du nouveau brouillon à consigner.

## 9 décembre 2026 — paquets factoriels I1 (#284)

Huit nouvelles questions publiques et 32 paquets ont été gelés.
Le contrôle Cloud vérifie l'orthogonalité de l'enum de citations
et de la consigne de portée. Les faits, les distracteurs,
l'ordre et les questions sont identiques dans les quatre
modalités. Les 18 occurrences de fiches gardent leur provenance
dans les reçus de préparation. L'oracle reste à part. CI et
audit à consigner. Le prochain jalon exécute les 32 essais.

## 9 décembre 2026 — lancement du pilote factoriel (#285)

Le modèle 3B calibré de la #279 reprend les 32 paquets. Le
score vérifie budget, absence de cache, identités des entrées
et ordre gelé. Trois contrôles synthétiques distinguent
les citations présentes, partielles ou répétées et les
abstentions correctes. La publication intermédiaire sauvegarde
le runner avant la fin des inférences. Résultats, CI finale
et contre-audit à consigner.

### Résultats publiés du second lot

La #285 conserve les 32 sorties du pilote factoriel.
Chaque modalité donne 2/4 réponses exactes avec support
complet, 4/4 réponses injustifiées sur les informations
indisponibles et zéro ID invalide. Les deux modalités
guidées ajoutent 424 tokens d'entrée sur huit requêtes.
L'enum ne change aucune réponse structurée à instruction
égale. Le [rapport](pilotage-citations-abstention.md#résultat-apparié-du-pilote-factoriel)
décrit les échecs de composition et les limites. La CI et
le contre-audit du commit final restent à consigner.

## 10 décembre 2026 — lecture bornée des métriques (#286)

Le [rapport du lot précédent](pilotage-citations-abstention.md)
reste certifié sur la #285. Le nouveau
[journal des trois lots](pilotage-metriques-filtre.md) commence
par une lecture exacte d'une métrique depuis une fiche. Les
gardes de type, révision RTL et portée sont vérifiées avant de
lire la valeur. Un zéro présent, une fiche absente, un champ
absent et une incompatibilité sont distingués. Le Cloud a
exécuté quatre tests ciblés. CI et audit à consigner. Le prochain
jalon vérifie la même lecture via la CLI et MCP.

## 10 décembre 2026 — parité CLI et MCP du premier lot (#287)

Huit requêtes sur des reçus CV32E40P, CVA6, Ibex et OpenTitan
sont réconciliées entre Python, CLI et MCP stdio. Le Cloud
retrouve quatre valeurs, une mesure absente, deux gardes
incompatibles et une fiche absente. Les références et les
prémisses restent dans la réponse qualifiée. CI et audit à
consigner. Le deuxième lot passe au filtre synchrone OpenTitan.

## 10 décembre 2026 — observations du filtre OpenTitan (#288)

Le RTL amont du filtre est vérifié par révision et blob.
Cloud Verilator 5.040 confirme l'oracle des échantillons
consécutifs sur 1 461 cycles et 2 922 valeurs de port.
Le bypass et la remise à zéro sont exercés pour les trois
fenêtres. Les trois contrôles perturbés sont refusés.
Les résultats sont limités à `AsyncOn=0` et aux tailles
2, 3 et 4. CI et audit à consigner. Le prochain jalon
traite séparément l'induction et les témoins.

## 10 décembre 2026 — induction et témoins du filtre (#289)

Cloud SBY/Bitwuzla clôt trois inductions, sous reset initial,
pour les fenêtres 2, 3 et 4. Trois témoins atteignent la
réactivation après entraînement pendant le bypass. Le
contre-exemple du modèle gelé vise l'assertion de port.
CI et audit à consigner. Le lot suivant reconstruit les
fiches depuis les archives exactes, avec types et limites.

## 10 décembre 2026 — catalogue du filtre (#290)

Neuf fiches sont reconstruites hors ligne depuis les ZIP
GitHub `16352810062` et `16352731538`. La reconstruction
glissante confirme les 2 922 valeurs. Les trois VCD confirment
la réactivation avec une sortie haute et une entrée basse.
Le VCD muté confirme un désaccord au port. Les neuf pointeurs
résolvent dans les deux rapports. SHA-256 du catalogue
`23de71a5001c5d2d9eda64f6059f0f4aebd5cc93b94aee84d558bf1b391383b0`.
CI complète et certifications à consigner. Le prochain
jalon vérifie la portabilité des requêtes typées et des reçus.

## 10 décembre 2026 — transfert et contrôle des reçus (#291)

Le Cloud trouve la parité Python, CLI et MCP pour onze
requêtes de filtre. Les onze reçus sont rejoués hors ligne,
huit avec pointeur dans les ZIP des #288 et #289.
La suite ciblée a réussi 28 tests. Les altérations du nombre,
du type, du pointeur et les clés dupliquées sont refusées.
Les trois lots sont publiés en brouillon. CI et audits finaux
sont suivis dans les commentaires permanents de chaque PR.

La prochaine campagne doit éprouver l'emploi de ces
représentations par un agent interactif et préparer un jeu
indépendant séparé avant les inférences. Conserver les
conditions du pilote factoriel, les dettes d'abstention et
les limites de RVFI. Au-delà des profils étudiés, l'asynchrone
et la généralisation des preuves restent ouverts. La feuille
de route A–K reste la référence pour les autres dettes.

## 10 décembre 2026 — reprise du moteur et conversions (#292)

La [#291 certifiée](https://github.com/Antoine310/scientist_parseur/pull/291#issuecomment-7571048889)
est la base de cette campagne. Le [contrat des trois lots](pilotage-moteur-conversions.md)
réserve deux IP OpenTitan avant adaptation. Les trois entrées
exactes du #180 se réconcilient avec leurs empreintes.
Onze sites littéraux sur 160 reçoivent une caractérisation
par étapes. Treize coordonnées locales dans le cœur et
résidus de 149 sites cœur et 15 ALU. Cinq tests ciblés
réussis. Slang 12.1 extrait quatre admissions et un refus
dans la fixture. Verilator 5.040 observe cinq valeurs de
port conformes aux attendus de la fixture. CI et audit à
consigner. Le prochain jalon compose des positions issues
de sélections, concaténations et conversions.

## 10 décembre 2026 — composition positionnelle (#293)

Le moteur relie les bits d'un RHS aux identités déclarées
à travers sélections fixes, concaténations et conversions.
La fixture compare 768 valeurs sur 256 vecteurs. Le refus
d'identité/type et le refus de sélection dynamique sont
conservés. Un premier rejeu a identifié la mauvaise
normalisation d'une plage ascendante, corrigée avant
publication. Le site 261 de l'ALU est qualifié dans chacun
des deux tops. Résidus 148 cœur et 14 ALU, graphe historique
préservé. CI et audit à consigner. Le prochain lot reprend
la causalité locale et les événements du registre DECODE.

## 10 décembre 2026 — événements et identités d'écriture DECODE (#294)

Le contrôleur épinglé a produit seize événements isolés
pour quatre scénarios sans forcer le registre. Quatre
échantillonnages sont reliés au dernier site modélisé,
avec 26 lectures exactes chacun. Deux sites de `ecall`
distincts donnent le même Q. Les huit maintiens, quatre
resets, refus de simultanéité et refus de prémisse sont
conservés. Les statuts #190 et la portée CPU restent
en suspens. CI et audit à consigner. Le transfert au
CVA6 part désormais des refus d'opcodes de package et de
littéraux dans les concaténations.

## 10 décembre 2026 — transfert des positions au CVA6 (#295)

Les concaténations du décodeur CVA6 épinglé ont motivé
trois règles génériques pour constantes, résolution du
package et répétitions. L'oracle des sources vérifie
50 RHS sur les 51 de la population, 1 600 positions.
Un RHS contenant une inversion reste refusé. Verilator
compare 2 040 mots décompressés à l'encodage ISA et
huit cas d'immédiat nul qualifiés illégaux. CI et audit à
consigner. Le moteur de ce lot est figé avant ouverture
du corpus réservé pour l'essai apparié.

## 10 décembre 2026 — corpus réservé et protocole apparié (#296)

Les huit questions et le barème source sont versionnés
avant inférence. Les 24 paquets partagent les mêmes
questions et plafonds. Le refus d'identité index du
compteur OpenTitan est conservé dans les deux modalités
qui dépendent du moteur. `prim_packer` fournit les trois
vues. Quatre questions par unité, deux questions au total
sur des données physiques absentes. Le moteur reste figé
sur la #295 pour l'essai. Deux tests de protocole et la
préparation Cloud réussissent. CI et audit à consigner.

## 10 décembre 2026 — lancement de l'essai apparié (#297)

Le Qwen Coder 3B local a été lancé après contrôle du SHA-256
des poids et reprend la calibration #285. La campagne
planifie 24 essais à partir des questions figées de la #296.
Le premier jalon distant sauvegarde 3 réponses brutes.
La notation finale, la CI et le contre-audit restent en cours.
La suite Python Cloud a donné 4 022 réussites et dix ignorés.

### Résultats complets du lot d'évaluation

Les 24 inférences sont terminées et leurs sorties sauvegardées
dans `benchmarks/runs/heldout-rtl-pr297/`. Le rejeu du
barème est identique. Le RTL brut, l'index et la vue
sémantique donnent respectivement 4, 2 et 2 réponses
exactes sur huit, dont 0, 1 et 1 avec citations complètes.
Quatre affirmations de timing sans preuve et les huit
abstentions sur les paquets refusés restent visibles.
Les résultats par IP et les coûts figurent dans le
[rapport](pilotage-moteur-conversions.md#résultat-apparié-du-pilote-réservé).
CI et audit du head final à consigner.

Les certificats exacts [#292](https://github.com/Antoine310/scientist_parseur/pull/292#issuecomment-7583113993),
[#293](https://github.com/Antoine310/scientist_parseur/pull/293#issuecomment-7583117458),
[#294](https://github.com/Antoine310/scientist_parseur/pull/294#issuecomment-7583153384),
[#295](https://github.com/Antoine310/scientist_parseur/pull/295#issuecomment-7583295178)
et [#296](https://github.com/Antoine310/scientist_parseur/pull/296#issuecomment-7583365660)
établissent la CI 50/50 et la portée de chaque archive.
La #294 corrige le chemin du test de correspondance
NBA avant le head certifié. La prochaine priorité moteur
proposée est la résolution exacte des instances dans
les scopes generate. Le benchmark indépendant devra
conserver le refus du compteur comme état historique.

## 10 décembre 2026 — identité des instances répétées (#298)

La section 0.1 intègre la directive du mainteneur de la
#297. La [nouvelle campagne](completude-rtl-pr298-303.md)
commence par les boucles nommées contenant une instance
active. Les indices 4, 1 et −2 de la fixture proviennent
des valeurs de genvar élaborées et leurs trois chemins
sont confirmés par Slang natif. Verilator 5.040 concorde
sur 4 096 vecteurs et 12 288 valeurs de port. 31 tests
ciblés réussissent. Le pilote #297 est rejoué avec son
moteur exact pour conserver le refus historique du
compteur. Après correction, l'AST réservé du compteur
donne en diagnostic Cloud deux instances de bascule et
leurs ports. Le transfert séparé reste à valider en CI.
Le prochain jalon pose l'inventaire de référence permanent.

## 10 décembre 2026 — mesure permanente de complétude (#299)

La commande `rtlprep completeness` émet un recensement
de référence indépendant de l'index et du graphe.
Dénominateurs par famille, sources ouvertes avec empreintes,
pointeurs AST, dispositions par occurrence et qualification
sémantique sont versionnés dans des champs distincts.
Le premier contrat évalue la présence dans l'index et le
graphe pour six familles. Les autres familles reconnues,
les budgets, refus et omissions restent visibles.
Cloud réconcilie la fixture, conserve ses six affectations
matérielles et six connexions, et détecte une suppression
artificielle sans déplacer le dénominateur. CI et audit
à consigner. Le prochain jalon transfère la commande à
CVA6 et à la régression du compteur OpenTitan.

## 10 décembre 2026 — transfert et confrontation des frontends (#300)

Cloud réconcilie la hiérarchie AST Slang et XML Verilator
pour les deux instances du décodeur CVA6 et les trois
du compteur OpenTitan. Les deux valeurs de reset du
compteur sont portées par deux spécialisations de la
bascule générique. Les deux mutations de provenance
source sont refusées. Les 93 et 34 affectations
matérielles sont représentées syntaxiquement, avec
six et huit connexions partielles au niveau signal.
La qualification structurelle ne préjuge pas de la
fidélité sémantique. CI et audit à consigner. Le prochain
jalon traite l'inversion imbriquée encore refusée sur
le site CVA6 ligne 708.

## 10 décembre 2026 — complément sous concaténation (#301)

Le moteur compose les origines de bits avec une
polarité binaire. Les 50 cartes antérieures restent
identiques et la nouvelle qualifie le site 708 du
décodeur CVA6, lié à l'identifiant de l'inventaire.
L'oracle ISA compare 2 048 mots C.J. La fixture
exhaustive couvre les deux valeurs du bit inversé,
la double inversion, et des plages ascendantes.
Les 256 sorties concordent, tandis que le mutant
sans polarité diverge sur les 256. CI et audit à
consigner. Le prochain contrat représente les
gardes et les phases d'écriture du registre.

## 10 décembre 2026 — gardes et phases NBA scalaires (#302)

Le nouveau rapprochement lit les chemins `register_flow`.
Slang et Verilator réconcilient 160 paires de phases,
dont 32 fronts montants et huit conflits de gardes
à priorité locale. Les changements à horloge basse,
fronts descendants et relâchements gardent Q. Les
valeurs de port observées et les sites issus du modèle
restent distincts. La simultanéité est refusée et la
mutation de Q détectée. Cinq tests ciblés réussissent.
CI et audit à consigner. Le prochain lot mesure la
contribution des représentations sur un bloc réservé,
avec une condition de recherche textuelle.

## 11 décembre 2026 — lancement des quatre vues (#303)

Le corpus OpenTitan réserve `prim_onehot_mux` (2 bits,
2 entrées) et `prim_edge_detector` (1 bit, synchroniseur
désactivé). Six questions et leurs réponses indépendantes
sont figées avant inférence. Les quatre vues ont les
groupes d'ancres des quatre questions résolubles.
Qwen Coder 3B est lancé localement après contrôle des poids.
Le premier jalon distant sauvegarde 10 réponses brutes.
La notation et le contre-audit restent en cours.

### Résultats complets de la #303

Les 24 sorties et le rejeu strict sont versionnés dans
`benchmarks/runs/reserved-rtl-pr303/`. Le RTL brut,
la recherche textuelle, l'index et la vue sémantique
donnent 2, 2, 1 et 1 bonnes réponses sur six. Aucune
n'a toutes les citations de référence. Les quatre vues
rendent visibles les ancres des quatre questions
résolubles. Huit affirmations de timing sans donnée
et quatorze citations invalides restent au dossier.
La suite Cloud de la campagne donne 4 041 réussites
et dix ignorés. CI et audit final à consigner.

Les certificats exacts [#298](https://github.com/Antoine310/scientist_parseur/pull/298#issuecomment-7603951446),
[#299](https://github.com/Antoine310/scientist_parseur/pull/299#issuecomment-7603955476),
[#300](https://github.com/Antoine310/scientist_parseur/pull/300#issuecomment-7603958908)
et [#301](https://github.com/Antoine310/scientist_parseur/pull/301#issuecomment-7603962230)
sont permanents. La prochaine mesure doit comparer deux
états du moteur sur la même population exacte, puis
qualifier les connexions et les scopes encore partiels.

## 11 décembre 2026 — préparation des lots #304–309

Les [trois lots suivants](completude-lots-304-309.md)
partent des connexions partielles et des familles sans
adaptateur identifiées par la campagne de complétude.
La #304 ouvre le premier lot avec une comparaison
exacte des dispositions sur une même configuration.
Une suppression de reçu apparaît à dénominateur
constant. Un autre profil ou un inventaire modifié
est refusé. Les cinq jalons suivants sont préparés
par contrat. CI et audit de ce comparateur à consigner.

## Reprise après #304 — #305, contrat

Base intégrée 68df7e5675d8c6fa351f06c2bc3c52ee3ae5bb14, arbre
15a3be808349d4f6e9d4d63be2270b71f30e3a67. Les 42 intégrations
sont acquises selon le bilan du mainteneur. Directive [#304](https://github.com/Antoine310/scientist_parseur/pull/304#issuecomment-7625632274)
révisée le 12 décembre intégrée en §0.1 et I1/I2. GPT, Claude et Gemini
restent candidats dans une comparaison par niveaux de capacité sans
priorité fournisseur. Aucun nouvel essai LLM. Oracle des ports gelé dans
completude-lots-304-309.md. Implémentation, tests et CI à venir.

### #305 — résultats locaux après gel db1ee32

`python -m rtlprep completeness MANIFEST --root RACINE --out SORTIE --structural-details`
ajoute rtl_structure.json, indexé par identité v1. Le rapport par défaut reste
inchangé. Slang 12.1 et Verilator 5.040, transfert régénéré puis
`python -m scripts.check_structural_details TRANSFERT structure.json`.
CVA6 6/6, OpenTitan 6/8 liaisons représentées, graphe et index inchangés.
Les deux d_i indexés par le genvar k restent partiels. Fixture 8/9,
sélection dynamique refusée. Domaines binaires de largeur ≤64,
ouverture limitée à l'absence d'expression sérialisée. Ni équivalence,
ni influence, ni preuve de comportement. 9 tests ciblés réussis après
correction d'un accès dictionnaire sur adresse inconnue. CI et certification
différentielle à suivre sur la PR. Prochaine étape, identité des itérations
avec et sans enfant. Dettes et dénominateurs antérieurs conservés.

## #306 — hiérarchie active et indice lexical

Parent #305 a042a2d, oracle aac7b1a. Même option --structural-details.
Comparaison Slang 12.1 et Verilator 5.040 des chemins nommés du top,
9/9 sur la fixture sans enfant, 5/5 sur prim_count. Itérations par valeur
implicite liée à la source, jamais par rang. Deux d_i supplémentaires
sur prim_count, désormais 8/8 structurels contre 6/8 en #305, CVA6 6/6
inchangés. Seul un sélecteur entier concordant avec le symbole lexical
et sa valeur est ajouté. Test initial bloqué par l'avertissement de
dépréciation XML, désactivation ciblée de cet avertissement dans la fixture,
puis 12 tests ciblés réussis et transfert vérifié. Les blocs absents de
l'AST ne sont pas dénombrés. Aucun changement de fidélité ni de graphe.
CI différentielle à suivre. Suite, tableaux d'instances.

## #307 — tableaux directs à découpage scalaire

Parent #306 4135daa, oracle 7d00519. Deux plages [5:3] et [2:4], six
éléments rapprochés avec les six alias d'entrée du XML Verilator aplati.
L'indice est déduit du bit de découpage synthétique depuis la borne droite,
sans dépendre de l'ordre des objets. Rapprochement limité aux tableaux directs
du top à une dimension, entrée logique scalaire unique, bus [N-1:0],
découpage complet bijectif. Aucune admission pour les tableaux imbriqués,
le broadcast sans témoin ou les identités ambiguës. L'index et le graphe
restent indisponibles pour cette fixture, statut partial délibéré.
14 tests ciblés réussis. XML initial groupé insuffisant, avertissement
ASCRANGE conservé dans native.stderr.log et non fatal pour cet essai de
plage croissante. CI et certification à suivre. Prochaine étape, données
de valeur et d'événement rattachées à leurs occurrences exactes.

## #308 — fidélité d'une propriété de valeur

Parent #307 3cb4535, oracle b3ebeba. Rejeu local de run_packed_complement
puis scripts.qualify_value sur la mesure CVA6 épinglée. Les 2 048
observations de C.J concordent sur instr_o[7] avec l'oracle JAL x0
et le complément statique ligne 719. Le modèle sans inversion diverge
2 048 fois, la constante zéro est indiscernable. Une seule transition
de fidélité observed_consistent, présence inchangée. Aucun témoignage
d'exécution interne ou d'influence. Simulation Verilator 5.040 et
fixture de 256 vecteurs de #301 réussies. Contre-exemple observé sur
trace mutée de test uniquement. L'attache générique suppose un adaptateur
de confiance, elle ne certifie pas une trace arbitraire. CI à suivre.
22 tests Python ciblés réussis.

## #309 — observations sur événements isolés et revue A–K

Parent #308 df10d79, oracle abd0459. Slang 12.1, Verilator 5.040.
Rejeu de run_sampled_nba et qualify_events. Sur 32 essais et 160 phases,
32 fronts montants et 32 assertions asynchrones rapprochés séparément
des deux occurrences de la ligne 5. Les 96 phases sans déclenchement
ne sont pas des témoins supplémentaires. 8 conflits de gardes, dernière
écriture locale modélisée, aucune observation directe du writer.
36 tests ciblés réussis, dont rejet des changements simultanés et
détection de Q muté. Aucune nouvelle preuve formelle. Le contrôle
différentiel des archives #305–307 a retrouvé les populations CVA6
(2 629), OpenTitan (293) et tableaux (75). CI et certificats finaux
à vérifier dans les commentaires de chaque PR. Revue, commandes,
dettes et quatre suites dans completude-lots-304-309.md.

| PR | Base | Head | Arbre | Run initial |
|---|---|---|---|---|
| #305 | 68df7e5675d8c6fa351f06c2bc3c52ee3ae5bb14 | a042a2dbe2594d16f8a7afdb73c4947c7c713291 | 8ccb4d16d7e5ddecd185debc043e744ae901f602 | 48994387184 |
| #306 | a042a2dbe2594d16f8a7afdb73c4947c7c713291 | 4135daabab197333e946ca0c68adbbda571f9d35 | 63fe4bdf0dd5a0efdc6c91af2a718f9ea255f4d3 | 48994582040 |
| #307 | 4135daabab197333e946ca0c68adbbda571f9d35 | 3cb4535d02a75b5b01d0fc9452441ada1cb7bb5d | 4513d3e493a518dab755e697f8aa25c40f8958c2 | 48994872422 |
| #308 | 3cb4535d02a75b5b01d0fc9452441ada1cb7bb5d | df10d79b6338aa71289d22bb89d62d4487d43bbc | 41e6d9bce7818882812b7ef50e48b94acb381eed | 48995222565 |

## #310 — Indexer les tableaux résolus et isoler les branches directes refusées

Lot 1, jalons index et isolation réunis sur le même oracle (65e0960).
Option --structural-details. Slang 12.1, XML Verilator 5.040 et 68 tests
ciblés réussis. 37 localisateurs distincts sur 75 occurrences, dont les
7 instances. Après corruption de down, 22 restent consultables, y compris
en présence d'un corps opaque. Les erreurs globales et le statut partial
persistent. Portée limitée aux branches directes, sans garantie de reprise
sous un second défaut imbriqué. PR127-GEN-ARRAY-01 et PR52-HIER-01
restent ouvertes. Suite, mots vectoriels.
Parent f4af1b2271781e784e82cffcbdc624f14ab4f9ac. CI, archives et certificat à suivre sur la PR.

## #311 — Résoudre les mots vectoriels des tableaux dans les deux sens

Lot 1, PR127-GEN-ARRAY-01. Deux configurations élaborées de array_words,
12 chemins et 30 coordonnées confrontés aux sélections et alias XML
Verilator 5.040. Deux découpages désalignés rejetés, leurs voisins conservés.
70 tests ciblés réussis. Une seule entrée logique, mots descendants de
largeur 2 à 64, bus parent depuis zéro. Index local et graphe indisponible
restent distincts. Aucune généralisation aux agrégats. Suite, polarités.
Parent 584b0f014a36ad44d5a83598ebebd18c90311ff0. CI, archives et certificat à suivre sur la PR.

## #312 — Distinguer complément, copie et constantes à entrées appariées

Lot 1, axes B/F. Rejeu Verilator 5.040 de #301 puis check_polarity.
Sur 256 couples, 128 paires ne diffèrent que par a[5]. joined[7]
change 128 fois. Discordances complément 0, copie 256, constantes 128
chacune. Sur C.J bit 15 fixe, aucune paire, ambiguïté conservée.
18 tests ciblés réussis. Une seule propriété de port, sans conclusion
sur les chemins internes. Suite, matrice des dispositions et fidélités.
Parent 868b6a0b752f62a6557c930eb9f128a18f2a284d. CI, archives et certificat à suivre sur la PR.

## #313 — Croiser présence et fidélité par famille et configuration élaborée

Bilan du lot 1. Six configurations séparées, populations 21, 75, 82,
82, 2 629, 293. Matrice des dispositions rapportées, statut partial
conservé. Refus des doubles comptes, des populations modifiées sans
empreinte cohérente et des observations mal rattachées. 35 tests ciblés
réussis. Aucun rejeu implicite des preuves. Suite, composition binaire.
Parent e6cb94f7d95af18adb9bbd989b1035df4f731c17. CI, archives et certificat à suivre sur la PR.

## #314 — Composer les origines binaires entre modules et affectations continues

Lot 2, oracle 32c2918. Slang 12.1 et 4 tests ciblés réussis.
Cinq occurrences liées de source à post.d, inversion vérifiée sur les
deux valeurs, copie de post.q vers result. Modèle combinatoire binaire
limité aux copies et compléments scalaires directs. Les registres sont
des frontières. Rejet des cycles, doubles pilotes et processus concurrents.
Aucune latence inférée. Suite, gardes et priorité PR65-PATH-01.
Parent 6d04891d15ecd29bc1a39b970bcbc62b21f8daa9. CI, archives et certificat à suivre sur la PR.

## #315 — Composer les gardes et la priorité locale des écritures non bloquantes

Lot 2, PR65-PATH-01. Six chemins syntaxiques confrontés à 64 vecteurs
binaires. 24 maintiens, 8 compléments et 32 choix du second writer.
Sur 8 conflits de gardes, 4 distinguent effectivement la priorité inversée.
Sept tests ciblés réussis. Conditions et RHS scalaires, un seul processus,
un front positif, aucune concurrence interprocessus acceptée. Prochaine
étape, confronter les transitions composées aux ports simulés.
Parent 05fdfaefb66eb91a5c9c19fee330e8fa30c36e37. CI, archives et certificat à suivre sur la PR.

## #316 — Vérifier la propagation intermodule sur deux fronts successifs

Lot 2, PR31-EVENT-01. Oracle b9e1e48, Slang 12.1 et Verilator 5.040.
64 essais, 320 observations concordantes dont 128 fronts montants.
Sur 32 paires, 4 différences au premier front. Les 64 maintiens
supplémentaires sont uniquement modélisés. Trois tests ciblés réussis,
dont mutation du second front. Pas de conclusion sur les délais physiques
ni sur le writer exécuté. Suite, contrôle formel local indépendant.
Parent a449c2570b5b163d31ee0f143ddf117e8169fdab. CI, archives et certificat à suivre sur la PR.

| PR | Head | Arbre | Run initial |
|---|---|---|---|
| #310 | 584b0f014a36ad44d5a83598ebebd18c90311ff0 | bc5065688c5fecc597088cbd011f9b3479821bdf | 49004746634 |
| #311 | 868b6a0b752f62a6557c930eb9f128a18f2a284d | a673be706ec26e52bae16254bb58aaf66cdec523 | 49004870386 |
| #312 | e6cb94f7d95af18adb9bbd989b1035df4f731c17 | 7d05281fc071fdea85f07fde9a758df1d92d7eab | 49004982511 |
| #313 | 6d04891d15ecd29bc1a39b970bcbc62b21f8daa9 | 5ce41c7f6619f08ac3d6690f10e0f957a23c1aff | 49005088536 |
| #314 | 05fdfaefb66eb91a5c9c19fee330e8fa30c36e37 | b34cf935230f958468059ee1d28a99ebb1b38845 | 49005267011 |
| #315 | a449c2570b5b163d31ee0f143ddf117e8169fdab | 2222ae9dd284ba5a4ce2db98eef3ff21848a6597 | 49005411717 |
| #316 | 34d44342f2d83a7e7f45b9501a17f5a984a9338d | e694edf715d92f39d6e14590bf94a5e5eb3f530e | 49005574376 |

## #317 — Vérifier deux transitions symboliques et rejouer le contre-exemple de priorité

Lot 2, contrôle 84598f7. Yosys 0.71+50, SAT sur trois états avec
valid initialisé à zéro, Q et contrôles libres. Deux transitions sans
discordance. Oracle inversé réfuté au premier front dans le témoin local.
63 tests ciblés réussis. Preuve locale du RTL de test, aucune preuve
du moteur ou du CPU. Revue A–K et quatre suites dans lots-moteur-310.md.
Les heads et runs ci-dessus sont des identifiants, pas des certificats.
Parent 34d44342f2d83a7e7f45b9501a17f5a984a9338d. CI, archives et certificat à suivre sur la PR.

## #318 — Mesurer les refus globaux et inventorier les processus des deux IP OpenTitan

Oracle 13a6844. Slang 12.1, SYNTHESIS. Sur 293 occurrences de prim_count
et 314 de prim_packer, trois always_ff chacun, 6 et 11 écritures NBA.
Premier refus global unsupported_scalar_member sur les deux IP, sans
inférence d'absence. Six tests ciblés réussis. Suite, isolation des writers.
Parent 4e18ffe40684591150c115aca94c089c7108e905. CI, archives et certificat à suivre sur la PR.

## #319 — Isoler les écritures scalaires dans une population multiprocessus

PR65-PATH-01. Sept cibles rapprochées, six refus de type.
Seul prim_count.err_q satisfait le contrat des affectations et
adaptateurs sérialisés. Premier essai bloqué par $bits et réduction
ET, reconnus comme lectures sans effet de bord. Mutants de concurrence
et de symbole non résolu refusés, 4 tests ciblés réussis. Aucune
garantie sur les mécanismes externes de pilotage ou la valeur de err_d.
Suite, prédicats composés.
Parent 69301249498ebd4abe9cdb3c3cc2a91aa6b7e17c. CI, archives et certificat à suivre sur la PR.

## #320 — Évaluer les gardes booléennes sous frontières scalaires explicites

Lot D/F, 32 vecteurs confrontés aux ports Verilator 5.040 et à la
table indépendante. 20 sélections de d et 12 maintiens. Un processus
voisin indépendant est conservé. Sept tests ciblés réussis. Conditions
ET, OU et négation logiques binaires, profondeur bornée, même une
entrée masquée manquante est refusée. Suite, reset isolé de prim_count.
Parent 02db3318e288f8a69a9ada7189fb4c1efe13e281. CI, archives et certificat à suivre sur la PR.

## #321 — Confronter le reset asynchrone de prim_count aux transitions isolées

PR31-EVENT-01. Table de 32 cas de frontière, y compris hypothétiques,
distincte des 128 observations Verilator sur 16 trajectoires de prim_count.
Entrée err_d toujours nulle aux fronts de capture hors reset. La copie
et une constante zéro restent indiscernables dans ces observations.
Huit tests ciblés réussis. Aucune injection de faute ou conclusion CDC.
Suite, consultation MCP avec prémisses et provenance.
Parent e5008861a86b5c78b95f2c7a3624e59746bc4c7b. CI, archives et certificat à suivre sur la PR.

| PR | Head | Arbre | Run initial |
|---|---|---|---|
| #318 | 69301249498ebd4abe9cdb3c3cc2a91aa6b7e17c | edb7c7ef67d42869a4b903fe2981dc11bfc4a7d6 | 49024576039 |
| #319 | 02db3318e288f8a69a9ada7189fb4c1efe13e281 | af633e0b3987a0675431be594ce781c787d4187b | 49024734038 |
| #320 | e5008861a86b5c78b95f2c7a3624e59746bc4c7b | bd6d5307c9aa7232ece43e729271cba110e64a07 | 49024855516 |
| #321 | a31eab41cd0a100929ca7d0b7bd534bc6a2e4e42 | 161c2532c8f83527df2136804d5677c54588f4ea | 49024990827 |

## #322 — Exposer les résultats locaux et les refus via MCP sous empreinte exacte

Lot C/H/K, SDK 2.3.0 stdio. Sept réponses identiques au contenu direct,
six refus préservés, profil et cible inconnus rejetés. 40 tests locaux
ciblés réussis. L'empreinte doit provenir d'une source de confiance.
Aucun gain LLM mesuré. Revue A–K, limites et trois suites dans
lot-transfert-318.md. Les identifiants précédents ne valent pas certification.
Parent a31eab41cd0a100929ca7d0b7bd534bc6a2e4e42. CI, archives et certificat à suivre sur la PR.

## #323 — Modéliser les transitions locales des mots de prim_packer

Oracle 47c00c1. 564 cas de frontière sur trois mots (7, 64 et 64 bits).
Premier essai refusé faute de portée de pos_d dans le banc, corrigé
après lecture de la déclaration dans g_pos_nodup. 12 tests ciblés et
rejeu du contrat scalaire réussis. Pas de simulation dans ce jalon.
Les deux paramètres de prim_flop restent refusés. Les variables de
boucle int et initialisations de paramètres sont distinguées uniquement
dans la vue vectorielle. Suite, résolution locale des paramètres.
Parent f37082f852ca88259c0e60beff4ddd7499a1e844. CI, archives et certificat à suivre sur la PR.

## #324 — Résoudre les paramètres de reset dans leur instance élaborée

Sur prim_count par défaut, deux déclarations ResetValue distinctes,
valeurs 0 et 3. 16 résultats de mots confrontés aux ports internes des
deux prim_flop (quatre chargements et quatre assertions chacun) sous
Verilator 5.040. Sept tests ciblés réussis. Les déclarations ambiguës,
hors instance et constantes contradictoires sont refusées. Aucune
hypothèse de valeur avant reset. Suite, tranches fixes.
Parent 215a39b1f87649fe3d7d8cb1e2e75cbcf8454af0. CI, archives et certificat à suivre sur la PR.

## #325 — Inventorier les destinations partielles des NBA par coordonnées déclarées

Axes B/D. Cinq sites actifs explicites sur le témoin slice_writers. Quatre destinations localisées, un sélecteur dynamique inconnu avec base conservée. Le mutant sans symbole conserve son occurrence sans cible résolue. Deux tests Slang ciblés réussis et oracle scripts.check_slice_writers validé. Pas de valeur, ordre, faisabilité ni exhaustivité des autres modes d’écriture. Le bilan v1 reste distinct. Suite #326 pour les intersections et l’ordre local.
Parent d40b59459037daeb14ac0f2379ef1b29613995a0. CI, archives et certificat à suivre sur la PR.

## #326 — Distinguer recouvrements potentiels et ordre des NBA dans un processus

Axes B/D/F. Témoin mixte de #325 avec quatre paires pertinentes. Bits 6 et 7 communs dans un processus, 4 et 5 entre processus, une paire disjointe et une inconnue. Aucun arbitrage interprocessus. Budget de 256 sites. Sur le témoin distinct slice_order, à préétat fixé 0x25, les 1 024 combinaisons de gardes et données concordent avec Verilator 5.040 et les masques indépendants. Inverser les mises à jour change 192 résultats. Cinq tests ciblés réussis. Portée limitée à une activation, entrées binaires stables, liste séquentielle directe de if simples. Aucune preuve de simultanéité. Suite #327 pour le transfert des mots entiers.
Parent 2351c9217a25e6442f4bbf15fd18b4a9f449c2d0. CI, archives et certificat à suivre sur la PR.

Références intermédiaires du lot avant #327. Les verdicts définitifs de pré-fusion figurent sur GitHub après contrôle des archives.

| PR | Head | Arbre | Run |
| --- | --- | --- | --- |
| #323 | 215a39b1f87649fe3d7d8cb1e2e75cbcf8454af0 | 488b5a55dfe67269c038718ddbdc4496c6f2ebde | 49028945267 |
| #324 | d40b59459037daeb14ac0f2379ef1b29613995a0 | ec822e67e2703b7ed9ef9701b218059379f98333 | 49029157692 |
| #325 | 2351c9217a25e6442f4bbf15fd18b4a9f449c2d0 | 286cbe8d825b26dcd167370d557faa4b674be1a1 | 49029458227 |
| #326 | a24e56284d14c20270687ac22a28fa374bb5f47a | 8fa0b12e910325a7b7ed73fbe1b62e75b0f50f19 | 49029592818 |

## #327 — Transférer les transitions vectorielles au répartiteur APU du CV32E40P

Axes B/D/F/G/K. Sur b353438ff469c030c89f6804f3b24a2852880e8b, 64 séquences de cinq événements. Les 960 valeurs des trois mots concordent avec Verilator 5.040 et les attentes dirigées. Deux scalaires hors vue. Extension de la négation bit à bit limitée à un signal scalaire direct. Premier essai de mesure externe refusé par la racine du manifeste, corrigé en désignant la racine du corpus. Seize tests ciblés réussis. Revue A–K, limites et suites dans docs/lot-vecteurs-323.md. Aucune nouvelle preuve CPU ni expérience LLM.
Parent a24e56284d14c20270687ac22a28fa374bb5f47a. CI, archives et certificat à suivre sur la PR.

## #328 — Mesurer les destinations NBA sur OpenTitan et la banque FF du CV32E40P

A/B/G. Voir docs/lot-coordonnees-328.md. Rejeu Slang et cinq tests ciblés réussis. Vue #325 sur prim_count et prim_packer avec 6/6 et 9/11 localisés, deux refus enum. Échec Slang du défaut FF à cinq bits conservé sans population. Sous ADDR_WIDTH=6 et FPU=0, 0/95 localisés dans la vue simple, dont 93 sélections non littérales et deux coordonnées imbriquées. Suite #329 pour séparer genvar et sélecteur d'exécution. Aucun changement de couverture historique.
Parent d9a733708905e18216d16545c0e3051dbbee2212. CI, archives et certificat à suivre sur la PR.

## #329 — Séparer les indices élaborés des domaines binaires des sélecteurs

B/D/G. Sur les 95 sites de #328, les 93 références de paramètres locaux et deux littéraux donnent chacun un mot précis de 32 bits. Le statut #325 reste intact. Le mutant de constante contradictoire est refusé. Sur dyn[selector], huit indices possibles, aucun certain. Six tests ciblés réussis et rejeu des deux AST. Hypothèse binaire conditionnelle à l'écriture, au plus huit bits non signés pour les données dynamiques. Pas de conclusion sur les états atteignables. Suite #330 pour les concaténations.
Parent 5fd06983e2770797f24d2059a4a9a5cee69f0004. CI, archives et certificat à suivre sur la PR.

## #330 — Relier les tranches concaténées à une source nommée par site NBA

B/D/F. Réutilisation des coordonnées #109 avec source directe. Une occurrence, six positions sur deux cibles, 64 mots vérifiés en simulation Verilator 5.040 et par permutation indépendante. Collision interne refusée sans perdre le parent. Douze tests ciblés réussis et un ignoré (rxuart externe absent). Hors domaine pour les conversions et imbrications. Aucune priorité ou couverture globale déduite. Suite #331 pour les gardes.
Parent 6c6abd611811acfe8b74f45706b0a75a10120095. CI, archives et certificat à suivre sur la PR.

## #331 — Qualifier la conjonction de gardes directes sur des écritures qui se recouvrent

D/F. Six paires sur le témoin. Une exclusion, deux conjonctions satisfaisables et trois non évaluées dont une disjointe. Contrôle du symbole absent. Sur #325, b=c=1 satisfait les deux gardes de processus distincts sans établir leur activation. Dix tests ciblés réussis et 64 simulations sur les deux bits définis du témoin. Garde composée conservée hors contrat, aucune inférence d’atteignabilité ni priorité entre processus. Suite #332 pour MCP.
Parent c2ddd042e17e350ac164a9acff825c63f1266840. CI, archives et certificat à suivre sur la PR.

Références intermédiaires avant #332. Verdicts après audit dans les certificats des PR.

| PR | Head | Arbre | Run |
| --- | --- | --- | --- |
| #328 | 5fd06983e2770797f24d2059a4a9a5cee69f0004 | bfd058644ae320cd6ca8a07bfdefa4c7bbc65d1e | 49040848909 |
| #329 | 6c6abd611811acfe8b74f45706b0a75a10120095 | 9b317f4b08d326e051a412167a9c8fe675184612 | 49040939558 |
| #330 | c2ddd042e17e350ac164a9acff825c63f1266840 | 7de0371a05327a635593c18e687873d2f5308a18 | 49041041575 |
| #331 | 2cf24ea5ae0fe177c709efb2ee37c55c5ae01e00 | 9f8b5993070c123608bac9f79a2bf458d43e656c | 49041150366 |

## #332 — Exposer les destinations NBA et les limites des gardes par site via MCP

C/H/K. 122 reçus sur six configurations lus sur 16 pages stdio, requête exacte du refus enum et trois erreurs attendues. Seize tests ciblés réussis. Chaque site conserve son statut simple et les résultats complémentaires séparés. Aucune exécution déduite ni évaluation LLM. Revue A–K, limites et quatre suites dans docs/lot-coordonnees-328.md.
Parent 2cf24ea5ae0fe177c709efb2ee37c55c5ae01e00. CI, archives et certificat à suivre sur la PR.

## #333 — Séparer conservation, fidélité des champs et accès au RTL dans RQ1

A/K. Contrat et oracles du lot dans docs/rq1-333-340.md. Un test local réussi, y compris rejet des doublons et absence de promotion par accès source. Deux mentions anciennes de priorité fournisseur corrigées conformément à #304 révisée. Aucun essai agent. Suite #334 sur les populations v1.
Parent 637f45ca1af0bc8917757ee003624ffb763716f1. CI, archives et certificat à suivre sur la PR.

## #334 — Reconstituer les populations v1 et contrôler les fichiers ouverts sur trois configurations

A/B/G. Rejeu du recensement Slang v1 indépendant des projections. Prim_count 293, prim_packer 314, répartiteur APU 351 occurrences, empreintes et classes non mappées conservées. Deux tests locaux réussis dont altération de source refusée. La référence reste bornée aux AST sérialisés. Suite #335 sur les champs des vues.
Parent 5fa9c18c12b249e8cc9709549f1c7d30a6d5185d. CI, archives et certificat à suivre sur la PR.

## #335 — Mesurer les discordances de provenance entre AST et vues livrées

B/C. Anomalie RQ1-LOC-01. Sur 165 affectations représentées, 163 désaccords cible ou origine, répartis en 34, 60 et 69. Les 196 autres entrées concordent sur les champs testés. Trois tests locaux réussis dont un type altéré. Résultat négatif conservé avant correction. Ne pas utiliser les pointeurs affectés pour justifier une conclusion. Priorité #336 à la réparation du tri puis à l'audit inverse.
Parent 7fc107ee69fd7f2e4742b9eadb87f213c5d39093. CI, archives et certificat à suivre sur la PR.

## #336 — Rattacher les pointeurs après tri et vérifier la couverture inverse des vues

A/B. RQ1-LOC-01. Le test de deux écritures de même clé et d'une troisième cible échouait avant correction. Les 32 tests locaux de conservation et complétude passent après correction. Reprojection des trois AST identiques, contenu des graphes, index et dénominateurs inchangés. Les 165 cibles et origines concordent désormais. Zéro entrée orpheline dans les quatre collections étudiées. Quatre omissions et huit connexions partielles v1 demeurent. Les anciens reçus ne sont pas corrigés rétroactivement. Suite #337 pour l’accès au RTL.
Parent 24f5a0b7af13b3693618f0ed9fbe7205e8822271. CI, archives et certificat à suivre sur la PR.

## #337 — Vérifier le retour aux lignes RTL autorisées indépendamment de la couverture

C/H. Les 281, 284 et 343 occurrences dans le périmètre reviennent à 81, 129 et 115 lignes distinctes respectivement. Les quatre omissions restent omises malgré les extraits exacts. Six tests ciblés réussis dont fichiers homonymes refusés. Contrôle du contenu et du manifeste, sans inférer la suffisance du contexte. Suite #338 via MCP.
Parent 395bee1cb4de16079b3fb797a66c485f9b19622b. CI, archives et certificat à suivre sur la PR.

## #338 — Mesurer par MCP stdio la restitution exacte des lignes RTL

H/K. Trois serveurs locaux et 325 lectures uniques exactes pour 908 occurrences, six requêtes négatives refusées. 21 tests ciblés réussis. Le statut serveur reste unverifiable car ces index v1 ne portent pas de source_fingerprint. Le contrôle externe par SHA-256 des fichiers et des lignes est distinct. Mesure de transport avec ancre connue, aucune démonstration de découverte autonome. Suite #339 pour le tableau par famille.
Parent 428daf51dc9a42cc454d6119cb2cd37f1ecf2aed. CI, archives et certificat à suivre sur la PR.

## #339 — Publier les partitions RQ1 par configuration et famille de constructions

G/K. 63 lignes de bilan par configuration et famille dans families.csv. Huit tests réussis, contrôle de toutes les partitions sur les trois unités. Aucune mesure de couverture globale. Tableau et définition des champs dans docs/rq1-333-340.md. Suite #340 pour les quatre omissions du packer.
Parent 341de107f81aecdec5699e333636e43a9171d7e3. CI, archives et certificat à suivre sur la PR.

Références intermédiaires RQ1 avant #340. Les certificats différentiels des PR portent les verdicts après audit.

| PR | Head | Arbre | Run |
| --- | --- | --- | --- |
| #333 | 5fa9c18c12b249e8cc9709549f1c7d30a6d5185d | 99157a9b7b2b3773b3ab280a7487540393983eb2 | 49044517120 |
| #334 | 7fc107ee69fd7f2e4742b9eadb87f213c5d39093 | a7dbca7228b7609dc2a1ecaf194b397b74329970 | 49044568635 |
| #335 | 24f5a0b7af13b3693618f0ed9fbe7205e8822271 | bc238dd550b0d7eba7d7ecfd6d57d8dd6fed90e2 | 49044684348 |
| #336 | 395bee1cb4de16079b3fb797a66c485f9b19622b | 978ad9170e1d6cb85c8f5bab9ecad04f60b6809e | 49044764744 |
| #337 | 428daf51dc9a42cc454d6119cb2cd37f1ecf2aed | 66590902379205c2051564ac4001d62a9fbff81f | 49044840227 |
| #338 | 341de107f81aecdec5699e333636e43a9171d7e3 | 566ae8d50450c79d3fbe3e5221b658aa1cd513bc | 49044888713 |
| #339 | 2aed49c86351508b6cb4bab8e62407665b73afb2 | f56a58ad7fb03eef0c71745ddf6a4afdb48673ee | 49044960739 |

## #340 — Restituer les déclarations et écritures locales de boucles omises en v1

B/D/K. Les quatre omissions de prim_packer sont reliées séparément aux deux itérateurs, aux bornes, à la garde et aux écritures bloquantes. Contrôle de portée par substitution d'un itérateur homonyme refusé. Neuf tests ciblés réussis et rejeu des trois configurations avec MCP. Domaines d'en-tête uniquement, sans preuve de valeur finale. La vue v1 conserve quatre omissions. Revue A–K et suites dans docs/rq1-333-340.md.
Parent 2aed49c86351508b6cb4bab8e62407665b73afb2. CI, archives et certificat à suivre sur la PR.

## #341 — Isoler les 535 occurrences non évaluées de RQ1 par configuration et famille

A/B. Partition réconciliée par identité dans les trois configurations. Les 152 opérateurs binaires motivent #342. Test Slang de substitution à effectif inchangé réussi. Contrat et critères dans docs/rq1-341-348.md. Aucun changement de v1.
Parent cf912e8845e872afa5acb32c10f8b17fcad294dc. CI, archives et certificat à suivre sur la PR.

## #342 — Vérifier opérateurs et ordre des opérandes dans les expressions livrées

B. Sur 535 identifiants, 85 concordances syntaxiques, 178 partielles et 272 non vérifiés. Les conversions sans type cible et les références constantes sans identité suffisante limitent le rapprochement. Deux tests réussis, dont permutation des opérandes détectée. Aucune équivalence fonctionnelle. Suite #343 sur conditions et conversions.
Parent 6fa321bbfc58e3de22bc2388c2e03accfa087d9f. CI, archives et certificat à suivre sur la PR.

## #343 — Confronter les branches des conditions et conserver les limites des conversions

B/D. Bilan cumulé des champs syntaxiques sur les 535 sites, 108 concordances, 249 partielles et 178 non vérifiés. Les conversions sans type cible livré ne reçoivent pas de validation intégrale. Trois tests réussis, inversion de branche détectée. Suite #344 sur les processus et les fronts.
Parent 6b91d922953f568a77672746e5018682ac0c882f. CI, archives et certificat à suivre sur la PR.

## #344 — Comparer les événements et les métadonnées des processus sur chaque écriture

D. Les 16 événements étudiés concordent sur front et signal, et 13 des 15 processus sur genre et caractère bloquant ou non. Deux processus partiels. Quatre tests ciblés réussis dont une seule réplique de front altérée. Cumul 137 concordances de champs, 251 partiels, 147 non vérifiés sur 535. Aucun résultat de causalité. Suite #345 depuis un nom de cible.
Parent 0d0e28c532ae95568614c6eb1ccdf24e29d1d3ce. CI, archives et certificat à suivre sur la PR.

## #345 — Retrouver les écritures depuis un nom de cible via MCP sans fournir de ligne

H. Trois cibles exactes, sept écritures retrouvées via rtl_expressions puis lignes vérifiées via rtl_source. Trois signaux inexistants refusés, cinq tests ciblés réussis dont troncature de page rejetée. Accès déterministe depuis un nom qualifié connu. Identité source contrôlée côté client. Suite #346 sur le contexte englobant.
Parent af7ca6e28ceee2ac2617d8a94e2a5badd118b569. CI, archives et certificat à suivre sur la PR.

## #346 — Mesurer les lignes manquantes du processus et retrouver les déclarations via MCP

H/C. Quatre processus et neuf écritures depuis des noms qualifiés. Le rayon trois manque la ligne 102 de addr_inflight. Le rayon dix restitue les quatre blocs de référence par union, déclarations lues séparément. Six tests ciblés réussis. Les bornes attendues servent au juge seulement. Ni complétude transitive ni suffisance sémantique. Suite #347 sur CVA6.
Parent 360bf32f5a78c86105e52df2b2e69accb63e3d20. CI, archives et certificat à suivre sur la PR.

## #347 — Transférer les contrôles de syntaxe et de processus au décodeur CVA6

G. 474 non évalués sur 2 629 occurrences v1, dont 87 concordances de champs, 266 partielles et 121 non vérifiées dans la vue complémentaire. Aucun événement de signal dans ce périmètre. Sept tests ciblés réussis. Pas de transfert implicite de l’expérience de découverte MCP. Suite #348 pour le delta à population fixe.
Parent 27aa24b2b00cc96d704ebdf442ab401d2d72d27a. CI, archives et certificat à suivre sur la PR.

Références intermédiaires RQ1 avant #348. Verdicts après audit dans les certificats des PR.

| PR | Head | Arbre | Run |
| --- | --- | --- | --- |
| #341 | 6fa321bbfc58e3de22bc2388c2e03accfa087d9f | 07ee5dc4565c5678d670b1c45ba09c0136c16437 | 49097805547 |
| #342 | 6b91d922953f568a77672746e5018682ac0c882f | 52c9f8784db62e2aa4938013a7b547512f4848d0 | 49097883315 |
| #343 | 0d0e28c532ae95568614c6eb1ccdf24e29d1d3ce | 697191bcf48b67aaf80e4d819124bc6ae57a9958 | 49097947436 |
| #344 | af7ca6e28ceee2ac2617d8a94e2a5badd118b569 | 8716cede3ed809c30d28d034a8a2f3aa25f9230b | 49098005507 |
| #345 | 360bf32f5a78c86105e52df2b2e69accb63e3d20 | 35f3055bda550e0c6e451a180024c162cdc190e5 | 49098086910 |
| #346 | 27aa24b2b00cc96d704ebdf442ab401d2d72d27a | 7b4885e5509d9c1a310324263ebca97b908a572c | 49098151641 |
| #347 | aac8a260eadbfd96bb10c9ec4452ca3b7adce051 | d9a2bc69bd71d5654c928e71dbd5750e1083c93a | 49098215571 |

## #348 — Réconcilier les changements de qualification par identifiant sur quatre configurations

A/K. Delta complémentaire sur la même population. Sur 535 sites, 137 concordances de champs et 251 partiels, 147 non vérifiés. Sur 474 sites CVA6 distincts, 87 concordances, 266 partiels, 121 non vérifiés. Huit tests ciblés réussis. Revue A–K, limites et suites dans docs/rq1-341-348.md. Aucun gain fonctionnel ou LLM déduit.
Parent aac8a260eadbfd96bb10c9ec4452ca3b7adce051. CI, archives et certificat à suivre sur la PR.

## #349 — RQ1 — Localiser les causes des comparaisons partielles

251/251 partiels expliqués sur les trois configurations. 90 références, 51 conversions, 10 sélections et 3 contrôles distincts. Deux tests et rejeu local réussis. Contrats dans docs/rq1-349-356.md. Aucun changement de statut v1.
Parent e4b1ab2e2587b473f5e50735be5dfd28aa81655c. CI, archives et certificat à suivre sur la PR.

## #350 — RQ1 — Restituer les deux types de chaque conversion

51/51 couples Slang compacts décodés sur les trois configurations. Trois tests et rejeu réussis. Divergence historique à instruire séparément dans integral_conversion_chains.shape qui classe int en quatre états. Ce complément suit bit_widths.integral_shape (int deux états, integer quatre). Aucun oracle antérieur modifié.
Parent 6d7fba84206cb2ae1fb5f5e0884ee034c60ffdb5. CI, archives et certificat à suivre sur la PR.

## #351 — RQ1 — Qualifier les origines binaires des conversions

Rejeu local et quatre tests réussis. 39 maintiens de largeur, 5 extensions par zéro, 3 troncatures, 4 extensions de signe ambigu refusées. Banc Verilator 5.040 réussi pour 16 mots × 3 sorties, extension signée incluse sur fixture seulement. Aucun engagement X/Z.
Parent 7cf0cc20468be0def81f9c9ef9ff2b631ea65e29. CI, archives et certificat à suivre sur la PR.

## #352 — RQ1 — Reconstruire les indices des sélections compactées

10/10 sélections fixes OpenTitan rejouées. Dix tests réussis, dont six combinaisons de direction et mode sur exemples synthétiques. Les sélecteurs dynamiques restent ouverts. Indices déclarés ordonnés depuis le bit faible.
Parent c77dc28c64771e447834b88308ebb03fc97f2cbd. CI, archives et certificat à suivre sur la PR.

## #353 — RQ1 — Relier les paramètres aux déclarations lexicales

88/90 références liées et valeurs vérifiées par rejeu local. Deux ResetValues multidimensionnels refusés. Onze tests réussis, avec mutations de portée, adresse, nom, type et valeur. Aucun appariement par nom seul.
Parent ede28469051f30188c045276f849cbe7b21b4591. CI, archives et certificat à suivre sur la PR.

## #354 — RQ1 — Vérifier les déclarations accessibles autour des processus

Quatre blocs relus dans les sources épinglées. 24 couples bloc–signal liés, dont seulement 2 lignes de déclaration dans les fenêtres larges du bloc. 12 tests et rejeu réussis. Une ligne trouvée ne garantit ni déclaration complète ni cône amont. Les autres ancres sont consultables séparément.
Parent 0b5d03773ffe4cf22d170bc4f83245720215a32c. CI, archives et certificat à suivre sur la PR.

## #355 — RQ1 — Transférer les compléments au décodeur CVA6

266 partiels distincts. Rejeu local et 12 tests réussis. 136 plages fixes, 37 conversions de largeur inchangée et 3 troncatures. Les 51 références hors identité locale et 37 contrôles restent ouverts. Aucune fenêtre MCP CVA6 dans la référence.
Parent 192bee6cf456212b6609827b37568858a8922934. CI, archives et certificat à suivre sur la PR.

## #356 — RQ1 — Mesurer les champs récupérés à population constante

Voir docs/rq1-349-356.md. Suppléments sur 228/251 et séparément 178/266 partiels. 23 et 88 résidus, 147 et 121 non examinés. Verrou vérifié, 13 tests ciblés, rejeu des quatre configurations et suite complète sur copie isolée du code du lot, 4 142 réussis et 10 ignorés (checkouts externes absents). Aucun gain LLM mesuré. Les résultats restent pré-fusion.
Parent c082a98de76c8c1876378ba38358a6926bfc7dae. CI, archives et certificat à suivre sur la PR.

## #357 — RQ1 — Relier les constantes de paquet à leurs usages imbriqués

51 références CVA6 reliées à 12 déclarations de riscv et aux littéraux épinglés. Restent 37 contrôles CVA6. Rejeu des quatre configurations et test de mutations réussis. Contrats et limites dans docs/rq1-357-359.md. Aucun changement de la v1.
Parent 14643a56ed1661c39ebe807239eb54fddfc8931b. CI, archives et certificat à suivre sur la PR.

## #358 — RQ1 — Vérifier les lignes compactées et les casts int explicites

Deux sélections de paramètres et quatre casts confirmés sur RTL épinglé, sous hypothèse binaire. Les six compléments concernent 20 occurrences imbriquées. Trois tests et rejeu réussis, microbanc Verilator 5.040 validé sur 256 couples. Aucune généralisation aux X/Z ni aux conversions implicites.
Parent 0c6a1dd5fb7b1368c9545e1e946b9243d04bff9a. CI, archives et certificat à suivre sur la PR.

## #359 — RQ1 — Retrouver les déclarations par MCP et mesurer les résidus

24 ancres bloc–signal obtenues via stdio et comparées au RTL épinglé, dont 22 hors fenêtres. 36 usages classés. Sur les 111 partiels de #356, 71 complétés et 40 contrôles ouverts. 268 non examinés inchangés. Quatre tests ciblés et rejeu réussis, verrou vérifié, 4 146 tests réussis et 10 ignorés (checkouts externes absents de la copie isolée). Voir docs/rq1-357-359.md. Aucun gain agent évalué.
Parent 61ea91d3bc26e1368cc2dc5830d72a1ab8d4c298. CI, archives et certificat à suivre sur la PR.

## #360 — RQ1 — Vérifier les champs des gardes sur le décodeur CVA6

37 conditions et 105 projections reliées à 54 sites de champ. Verilator 5.040 lit 001000 sur les six membres de l’instance réelle. Deux tests et rejeu réussis. L’identité de membre dépend des métadonnées sérialisées, sans preuve d’offset ni de faisabilité des branches. Voir docs/rq1-360-362.md.
Parent 1ed046ad767681efc2339b748e7f5a381a0d646f. CI, archives et certificat à suivre sur la PR.

## #361 — RQ1 — Reconstruire l’ordre potentiel des écritures de boucle

Deux processus always_comb de prim_packer, parcours 0 à 31 et 31 à 0. Trois tests et rejeu réussis. Première compilation Verilator en échec, dépendance prim_count_pkg ajoutée explicitement au banc. 530 masques sur le module épinglé concordent avec les oracles de population et d’indice minimal. Les deux écritures restent omises du graphe, aucune conclusion générale sur les priorités.
Parent 1f06895d80f8f16afb5d245961fe6f012dc95a17. CI, archives et certificat à suivre sur la PR.

## #362 — RQ1 — Inventorier les 268 sites non examinés par contexte

268 identités réconciliées. 54 liens de garde et deux ordres potentiels de boucle, 212 sans lien dans le lot. Aucun reclassement historique. Quatre tests ciblés et rejeu réussis, verrou vérifié, suite locale isolée 4 150 réussis et 10 ignorés faute de checkouts externes. Résultats, limites et suite dans docs/rq1-360-362.md.
Parent c967c36cc41c438123f5c4cf69886c9384306ae8. CI, archives et certificat à suivre sur la PR.

## #363 — RQ1 — Relier les alternatives case aux écritures projetées

11 case ordinaires unique, 272 liens de garde dont 246 CVA6 et 26 OpenTitan. Test des permutations, troncatures et défauts et rejeu des quatre configurations réussis. Une écriture imbriquée peut avoir plusieurs liens. Qualification syntaxique, valeurs et atteignabilité distinctes. Voir docs/rq1-363-365.md.
Parent 999e1929f05dc4f41301f7688c48b60cf2e85f85. CI, archives et certificat à suivre sur la PR.

## #364 — RQ1 — Calculer les tables binaires des sélecteurs case

11 tables sur OpenTitan et CVA6. Microbanc Verilator 5.040 et paquet riscv épinglé, 65 536 mots × 8 sélecteurs concordants. Aucun test de faisabilité des chemins ou de X/Z. Premier test synthétique en échec sur un pointeur racine invalide, fixture replacée sous /inst. Trois tests et rejeu réussis.
Parent 86e61ee8bc320430898ab8773ea8cf0735317974. CI, archives et certificat à suivre sur la PR.

## #365 — RQ1 — Vérifier les copies des conditions if et réconcilier les 89 sites

89 sites et quatre case racines séparés. 17 tests de garde concordants en syntaxe, 20 partiels avec compléments, trois sites sans projection. Restent 122 identités sans lien exploitable dans les deux lots. Quatre tests ciblés et rejeu réussis, verrou vérifié, suite locale isolée 4 154 réussis et 10 ignorés faute de checkouts externes. Voir docs/rq1-363-365.md.
Parent 04109d8fc94e8a9cee15814c02212383490cf017. CI, archives et certificat à suivre sur la PR.

## #366 — Lot 1 — Réconcilier les 122 identités et vérifier les paramètres

Sept lots et oracles dans docs/rq1-lot1-366.md. Les 29 déclarations ont un reçu de valeur élaborée, sans preuve générale des initialiseurs. Verilator 5.040 concorde avec Slang pour les 17 270 positions de SelectedCfg et CVA6Cfg. Deux tests et rejeu réussis, 93 sites restants. Aucun changement de la v1.
Parent 82c84ea647963e7e85b5df98fd745b30170bc73a. CI, archives et certificat à suivre sur la PR.

## #367 — Lot 1 — Lier les sélections et les portées générées

25 indices élaborés, deux parcours potentiels, 17 sites de génération reliés. Le premier essai refusait 13 sites car Slang distingue le symbole de contrôle du genvar déclaré. Réutilisation des ancres et paramètres implicites de generate_iteration_labels et vérification des deux symboles séparément. Quatre tests et rejeu réussis, 49 sites restants. Aucun ordre exécuté inféré.
Parent 86f0c3d6ba2fe3cdc6e0779f003bf6164f4c5e9f. CI, archives et certificat à suivre sur la PR.

## #368 — Lot 1 — Qualifier les 49 derniers sites par résultats locaux

35 résultats binaires recalculés, 10 expressions sur 4 448 vecteurs, deux résultats d’appels, un cast de résultat et un alias. 122/122 sites avec un résultat de portée explicite. Les inconnues temporelles, omissions du graphe et statuts historiques sont conservés. Six tests ciblés et rejeu réussis, verrou vérifié, 4 160 tests réussis et 10 ignorés faute de checkouts externes dans la copie isolée. Voir docs/rq1-lot1-366.md.
Parent 311abc76c473c58b1c7c14ba0fbf3b50f02a3f7f. CI, archives et certificat à suivre sur la PR.

## #369 — RQ1 — Réconcilier les 2 080 exclusions avec leurs propriétaires AST

Lot 2, voir docs/rq1-lot2-369.md. Sur les quatre mesures locales, 2 061 sites de packages en attente de qualification, 12 contrôles d’élaboration et 7 adaptateurs. Chaque site a une ancre avec empreinte de fichier. 3 tests ciblés réussis et oracle des quatre mesures conforme. Aucune promotion v1. Suite complète prévue en fin de lot, simulation et formel non sollicités pour cet inventaire structurel.
Parent 6240252a0eacf09d5ed97133d4cf7c8a6365af34. CI, archives et certificat à suivre sur la PR.

## #370 — RQ1 — Relier les instances aux membres de packages par identité Slang

Lot 2, 115 témoins directs pour 45 déclarations, 939 sites à l’intérieur de ces déclarations et 1 077 indéterminés. Les liens ne démontrent ni exécution ni fidélité. 4 tests ciblés réussis, quatre mesures locales conformes à docs/rq1-lot2-369.md. Suite complète prévue en fin de lot. Aucun changement de comportement RTL à simuler.
Parent 350806335dc1a9fcdcd87ec823366f165201ee58. CI, archives et certificat à suivre sur la PR.

## #371 — RQ1 — Distinguer les chemins indirects du contexte lexical des packages

Lot 2. Les chemins explicites ajoutent 48 déclarations et 66 descendants sur CVA6. Bilan local des 2 080 exclusions dans docs/rq1-lot2-369.md, avec 963 indéterminées maintenues. Les 5 tests ciblés et les 4 mesures passent. Dépendances verrouillées vérifiées, 4 165 tests réussis, 10 ignorés dans l’arbre isolé sans checkouts externes. Aucune nouvelle simulation ou preuve pour cette analyse de structure. Lot 3 à venir pour le périmètre actif et ses dépendances.
Parent 08222da45d85ed6b714b13bb8957354081206096. CI, archives et certificat à suivre sur la PR.

## #372 — RQ1 — Calculer le périmètre structurel et les références transitives par configuration

Lot 3, docs/rq1-lot3-372.md. Calcul réutilisable sur un dossier de complétude, avec distances, témoins et partition par famille. Les 2 624 identifiants retenus incluent 1 005 descendants lexicaux. Les six valeurs enum CVA6 confirment des chemins sans réduire les 963 cas indéterminés. Deux configurations Slang opposées conformes, quatre relectures locales conformes. Une relance sur sortie existante refusée, reprise réussie en dossier neuf. 13 tests ciblés, suite isolée 4 173 réussis et 10 ignorés faute de checkouts. Verrou vérifié. Ni simulation ni preuve fonctionnelle pour ce contrat structurel. Prochaine étape prévue sur le cœur CV32E40P complet.
Parent cd6a4b33c57278e56154994c043d39307e65e018. CI, archives et certificat à suivre sur la PR.

## #373 — RQ1 sur le CV32E40P entier

Lot 4 depuis d3baca37b42c6aaae17d34256b84e10b9d8f9c46, voir docs/rq1-lot4-373.md.
Slang 12.1, 28 sources épinglées, 24 instances et 23 818 sites. 74 sites
indéterminés dans la fermeture, 8 omissions conservées avec témoins locaux.
725 connexions comparées sur 4 816 bits après correction du champ stages de
l'oracle. 18 tests ciblés et 4 178 réussites en suite isolée, 10 ignorés
faute de checkouts. Verrou vérifié. Pas de simulation ni preuve fonctionnelle
nouvelle pour ce contrôle structurel. CI et certification à suivre sur la PR.
Prochaine étape prévue sur CVA6 en conservant les limites de budget et les refus.

## #374 — RQ1 — Auditer les champs des 15 617 occurrences du cœur

Lots 4A et 4B, docs/rq1-lot4b-374.md. 24 caches de compilation nettoyés. Contrôle sur archive #373 et sources épinglées, 7 tests ciblés réussis. 1 506 accords, 10 662 partiels, 3 divergences case sur 58 copies tronquées et 3 446 sans comparaison. Première tentative historique arrêtée sur MemberAccess, refus isolés dans le nouveau contrôle. Vérification des champs locaux et suite intégrale prévues au jalon suivant. Ni fusion ni promotion des résultats.
Parent 7126f300048a33ecb6212d5b679096e1640e5a31. CI, archives et certification à suivre sur la PR.

## #375 — RQ1 — Distinguer les fragments RTL et les faits locaux des verdicts de vue

Lot 4B, docs/rq1-lot4b-374.md. 13 970 extraits et 8 498 faits locaux non additifs. 7 119 refus conservés. Une première tentative a rencontré une référence sans type, désormais refusée avant évaluation. 11 tests ciblés, suite isolée 4 184 réussis et 10 ignorés faute de checkouts. Verrou vérifié. Contrat structurel, sans nouvelle simulation ni preuve CPU. Le lot 4C devra traiter les listes tronquées, les refus et les champs manquants sans effacer ces résultats.
Parent 30bf21191e146b6ef2e3f317ff82171bd75fd893. CI, archives et certification à suivre sur la PR.

## #376 — RQ1 — Restituer les listes de case tronquées par une table partagée

Lot 4C, docs/rq1-lot4c-376.md. Oracle sur RTL brut conforme pour 359 positions dont 247 au-delà du préfixe. 58 gardes liées à 7 listes complètes, soit 1 093 positions manquantes avec répétitions. 5 tests ciblés réussis. Vue historique et trois divergences #374 préservées. Pas de preuve d’exécution. Suite complète prévue à la fin du lot.
Parent 171f4fffa4af624cccba217fbece35b2a16b243f. CI, archives et certification à suivre sur la PR.

## #377 — RQ1 — Résoudre les types de packages et les indices constants du cœur

Lot 4C, docs/rq1-lot4c-376.md. 987 nouveaux faits locaux sur les 1 189 refus de conversions et sélections. 202 refus conservés, dont les 32 extensions ambiguës. Contrôle indépendant des largeurs et des positions conforme sur l’archive locale. 9 tests ciblés réussis. Pas de nouvelle simulation ni preuve globale. Suite complète au jalon MCP.
Parent e8907be0770a1a201028d82e004a055bd6b2059e. CI, archives et certification à suivre sur la PR.

## #378 — RQ1 — Livrer les faits, extraits et listes de case au serveur MCP

Lot 4C, docs/rq1-lot4c-376.md. Rejeu local du serveur MCP officiel sur les 15 617 identifiants, 7 listes et 58 références. 9 485 faits locaux et 6 132 refus, sans changement des verdicts #374. Identifiant inconnu refusé comme attendu. 21 tests ciblés, suite isolée 4 191 réussites et 10 ignorés faute de checkouts. Verrou vérifié. Livraison en lecture seule sur empreinte opérateur, sans nouvelle simulation ni mesure LLM.
Parent 6f4ff64876993d64039aafd6f9660316cc803c97. CI, archives et certification à suivre sur la PR.

## #379 — RQ1 — Inventorier le cœur CVA6 RV64 par instance sans export AST géant

Lot 5, docs/rq1-lot5-379.md. Calibration des 23 145 sites CV32E40P par instance, famille et ancre. 273 155 visites classées sur CVA6 RV64, deux mesures identiques, 404 instances, 4 121 ports. 8 tests ciblés réussis. Format natif distinct de v1, sans extrapolation de couverture, sans assouplissement du refus RV32. Suite intégrale prévue en fin de lot.
Parent 7a56c2b9284bc8fd60d0a9e0ec4589c0789b24f8. CI, archives et certification à suivre sur la PR.

## #380 — RQ1 — Vérifier les liaisons directes des ports sur deux cœurs

Lot 5, docs/rq1-lot5-379.md. Deux lectures natives des connexions, comparaison des ports à la hiérarchie, des ancrages #258 et des 4 816 positions CV32E40P #373. 3 165 liaisons directes RV64 et 943 refus. 9 tests ciblés réussis. Pas de preuve de valeur ou de temporalité. Suite complète prévue en fin de lot.
Parent ebb3f9478c80cc396bbee441dc4d6901cf792252. CI, archives et certification à suivre sur la PR.

## #381 — CVA6 — Vérifier les positions binaires locales des conversions et sélections

Lot 5, voir docs/rq1-lot5-379.md. 105422/109026 positions locales RV64 et 7797/7956 CV32E40P. 3604 refus RV64 dont gppn_i[28:0] sur [26:0] sous garde RVH. Aucun crédit de conservation globale ni d’exécution. Essai initial avec indice X refusé par Slang strict, conservé en test négatif. 9 tests ciblés réussis. Suite isolée 4200 réussis, 10 ignorés (corpus externes). Aucun essai LLM, simulation ou preuve formelle supplémentaire.
Parent fd001cb678711bfc2b147305955b47d13462766b. CI, archives et certification à suivre sur la PR.

## #382 — RQ1 — Relier les sélections et champs de ports aux signaux parents

Lot 5B, docs/rq1-lot5b-382.md. 499 nouvelles liaisons CVA6 RV64 sur 943 refus, 444 résiduelles. 5 gains CV32E40P. Contrôle indépendant des positions et des champs, 10 tests ciblés réussis. Aucun crédit de valeur. Suite complète prévue en fin de lot.
Parent 52653bb35c6fc35d51a8434b624709ee119c9c17. CI, archives et certification à suivre sur la PR.

## #383 — RQ1 — Distinguer indices littéraux et fenêtres conditionnelles

Lot 5C, docs/rq1-lot5b-382.md. 2949 indices CVA6 réconciliés, 204 positions fixes, 65 refus hors plage, 2680 relations conditionnelles vérifiées par énumération. CV32E40P 110 fixes et 17 conditionnelles. 12 tests ciblés réussis. Aucune exécution inférée.
Parent abd7b9d0ee4fcec59e8fdad6e0364992c5d5f750. CI, archives et certification à suivre sur la PR.

## #384 — RQ1 — Suivre les symboles de packages et leurs références transitives

Lot 5C, docs/rq1-lot5b-382.md. 898 déclarations directes et 95 transitives RV64, 493 directes CV32E40P. Contrôle lexical de 1486 déclarations. 237 usages RV64 sans ancre. Fermeture limitée aux propriétés visitées. 13 tests ciblés réussis, suite isolée 4204 réussis et 10 ignorés (corpus externes). Aucun essai LLM, simulation ni preuve formelle supplémentaire.
Parent a08c940ff2653746e389ee23720bf94b567e59a8. CI, archives et certification à suivre sur la PR.

## #385 — RQ1 — Réconcilier les ports résiduels par contrat de bits et de constantes

Lot 5D, docs/rq1-lot5d-385.md. 444 refus RV64 répartis entre 191 correspondances binaires, 55 constantes, 88 sorties sans expression et 110 refus maintenus. 3 tests ciblés réussis et 256 vecteurs Verilator 5.040 sur fixture. Aucun changement de la vue stricte #382.
Parent 39b51de6917fe2722b97e84d7bc0ece972cd7871. CI, archives et certification à suivre sur la PR.

## #386 — RQ1 — Reconstruire les types empaquetés et les chemins entre alias de packages

Lot 5D, docs/rq1-lot5d-385.md. Contrôle de 72 alias et 441 champs RV64, 12 alias et 21 champs CV32E40P. 39 chemins RV64 et 2 CV32E40P sans crédit de déclaration additionnelle. Deux tests ciblés réussis, avec mutation et fermeture inter-package.
Parent e7e9f7f17e10a61516b4405c4e4092ed4290552a. CI, archives et certification à suivre sur la PR.

## #387 — RQ1 — Réconcilier les dénominateurs natifs et les statuts par famille

Lot 5D, docs/rq1-lot5d-385.md. Partitions exactes sur 273155 visites RV64 et 23145 CV32E40P. Huit rapports par configuration, aucun score global. 27 tests ciblés réussis. Suite isolée 4212 réussis, 10 ignorés faute de corpus. Les limites de #385 et #386 restent ouvertes. Aucun essai LLM ni preuve CPU.
Parent a7fb62b76acd236b6456fe26e639d19417e2a0eb. CI, archives et certification à suivre sur la PR.

## #388 — RQ1 — Mesurer les ancres natives face aux tokens du RTL physique

Lot 6A, docs/rq1-lot6-388.md. Jointure bidirectionnelle avec les sources sans prétraitement. 270616 visites RV64 ancrées dont 184145 en collision dans une même instance et famille. 23140 visites CV32E40P ancrées. Trois tests ciblés réussis. Aucun score de conservation globale.
Parent 7106e68363952d66a60aa3027d63639a514cc65d. CI, archives et certification à suivre sur la PR.

## #389 — RQ1 — Vérifier l’identité des opérateurs élaborés contre le RTL brut

Lot 6B, docs/rq1-lot6-388.md. Identité locale de 80229 opérateurs sur 80764 RV64 et 4380 sur 4380 CV32E40P. 535 cas RV64 non qualifiés. Cinq tests ciblés réussis. Aucun crédit de fidélité des valeurs, opérandes ou comportements.
Parent 1eb06e8296caa1074a119bbd76570ea96bdca578. CI, archives et certification à suivre sur la PR.

## #390 — RQ1 — Mesurer l’accès aux opérateurs par ligne, colonne et ordinal

Lot 6C, docs/rq1-lot6-388.md. Consultation déterministe hors ligne. Sur RV64 4344 questions ambiguës par ligne, aucune par colonne parmi les opérateurs qualifiés. 4554 consensus ne distinguent pas les occurrences. 535 abstentions par ordinal. 32 tests ciblés et 4217 tests isolés réussis, 10 ignorés faute de corpus. Aucun appel LLM ni nouvelle preuve CPU.
Parent 38aad0344a0086b6b76cc974c40dd45d5d1e3865. CI, archives et certification à suivre sur la PR.

## #391 — RQ1 — Vérifier les affectations et les bornes des opérandes sur le RTL physique

Lot 6D, docs/rq1-lot6d-391.md. 19644/21771 correspondances syntaxiques RV64 et 3800/4169 CV32E40P. Quatre tests ciblés réussis. Valeurs et exécution hors contrat.
Parent 988a7cad815b22a52f1dee23737f587f833f2f51. CI, archives et certification à suivre sur la PR.

## #392 — RQ1 — Vérifier les gardes et l’ordre des branches sur les sources physiques

Lot 6E, docs/rq1-lot6d-391.md. 6445/6778 alternatives RV64 et 1103/1113 CV32E40P. Quatre tests ciblés réussis. Les qualificatifs et l’ordre lexical ne prouvent ni exclusivité ni priorité globale.
Parent d6de7a5da886cd9cf2dd20b77431a6c8b38c8366. CI, archives et certification à suivre sur la PR.

## #393 — RQ1 — Relier les événements et les affectations aux processus élaborés

Lot 6F, docs/rq1-lot6d-391.md. 733 processus et 704 événements RV64 qualifiés, 126 et 120 CV32E40P. Contrôle séparé des inclusions physiques. Cinq tests ciblés et sept observations Verilator sur fixture réussis. Aucune preuve temporelle globale.
Parent 6b2c5512400ca6ef01d838906171f13e65a75ec6. CI, archives et certification à suivre sur la PR.

## #394 — RQ1 — Consolider la fidélité locale et dédupliquer les plages physiques

Lot 6G, docs/rq1-lot6d-391.md. 111457 visites examinées RV64 et 9909 CV32E40P. Union de 126396 et 37591 positions lexicales distinctes. Ni perte ni score global déduit. 36 tests ciblés réussis. Suite isolée 4221 réussis, 10 ignorés faute de corpus. Aucun appel LLM ni nouvelle preuve CPU.
Parent 8dc5705130971390cc43bb3d0da215b563ceafaf. CI, archives et certification à suivre sur la PR.

## #395 — RQ1 — Vérifier les identifiants et les déclarations des champs accédés

Lot 6H, docs/rq1-lot6h-395.md. 25671 identifiants contrôlés RV64, 2639 CV32E40P. Paramètres implicites séparés. Trois tests ciblés réussis. Aucune valeur déduite des noms.
Parent da5d84f99b8ae54808f82607413f443265534e36. CI, archives et certification à suivre sur la PR.

## #396 — RQ1 — Relier les paramètres implicites aux itérations et vérifier les constructions restantes

Lot 6I, docs/rq1-lot6h-395.md. 5800 et 546 associations vérifiées par identité et indice. Plages de 15074 constructions RV64 et 1312 CV32E40P vérifiées indépendamment du lien. Cinq tests ciblés réussis.
Parent bcc2421ef6abb2b7588f9b9e764dee4214e8a062. CI, archives et certification à suivre sur la PR.

## #397 — RQ1 — Retrouver les fronts issus de macros et isoler les assertions concurrentes

Lot 6J, docs/rq1-lot6h-395.md. 278 événements RV64 avec provenance de macro, 140 en-têtes partiels, 268 assertions contrôlées syntaxiquement. Six tests ciblés réussis. Aucun nouveau crédit de corps complet ou de preuve formelle.
Parent 711be6411e21473317049541098ab53db4d55e84. CI, archives et certification à suivre sur la PR.

## #398 — RQ1 — Publier les pourcentages par famille et les limites avant essais LLM

Lot 6K, docs/rq1-lot6h-395.md. Réconciliation des 23145 visites CV32E40P et 273155 RV64 en 27 et 29 familles. Pourcentages par contrat et statut, sans score global. 42 tests ciblés réussis. Suite isolée 4227 réussis et 10 ignorés faute de corpus. Les prérequis RQ1 à RQ3 restent documentés. Aucune inférence ni dépense.
Parent 79775b0dea6c9e5a784ab2233c60c13f6adb3126. CI, archives et certification à suivre sur la PR.

## #399 — RQ1 — Relier les accès membres résiduels à leur déclaration physique

Lot 6L, docs/rq1-lot6l-399.md. 1773 liens directs et 123 via macros, soit 1896/1896 résidus RV64. Aucun ajout CV32E40P. Cinq tests ciblés réussis. Portée nominale uniquement.
Parent 0af7930fe4c44e901a4dc7b8a323f87f927a17ad. CI, archives et certification à suivre sur la PR.

## #400 — RQ1 — Reconstruire les corps de macros de registres et leurs affectations

Lot 6M, docs/rq1-lot6l-399.md. 140 expansions et 278 écritures RV64 comparées aux tokens élaborés. Cinq tests ciblés réussis. Aucun candidat CV32E40P. Conservation des statuts physiques historiques.
Parent c7e260919302c13bc09bd4e65d1adab920e15344. CI, archives et certification à suivre sur la PR.

## #401 — RQ1 — Exposer les champs et opérandes par MCP natif en lecture seule

Lot 6N, docs/rq1-lot6l-399.md. 569 pages rejouées sur stdio MCP 2.3.0, 36246 visites dont 2218 refus. 15 tests ciblés réussis. Pas de modèle ni d’accès aux sources pendant la consultation.
Parent 7513340814eb4792750b4db4c75756731515eab5. CI, archives et certification à suivre sur la PR.

## #402 — RQ2 — Mesurer le coût du contexte sur des affectations à adresse connue

Lot 6O, docs/rq1-lot6l-399.md. Régression conservée sur 23444 paires. +2,53 % de tokens structurés CV32E40P et +5,41 % RV64 selon cl100k_base à provenance identique. Deux passages locaux concordants. Trois tests ciblés et 4234 tests isolés réussis, 10 ignorés faute de corpus. Aucun appel LLM ni coût API.
Parent 5513c3dad93b108405db186392c647bc8196d9e7. CI, archives et certification à suivre sur la PR.

## #403 — RQ2 — Compacter les réponses MCP et le témoin RTL à provenance constante

6P · docs/rq2-lot6p-403.md. Six tests ciblés réussis, SDK stdio 569 pages, 36 246 sites réversibles. Sur 23 444 paires le surcoût agrégé par configuration reste positif (+1,22 % CV32, +1,79 % RV64). Suite complète locale différée en fin de lot. Ni inférence ni nouvelle preuve RTL.
Parent 57fdec907604694330648dab82e18f1401ae9ec4. CI, archives et certification à suivre sur la PR.

## #404 — RQ2 — Mesurer la recherche de déclarations entre fichiers RTL

6Q · docs/rq2-lot6q-404.md. Test ciblé réussi et deux mesures identiques hors timings. Suite isolée 4241 réussites, 10 ignorés (corpus absents). CV32E40P 37/37 cibles externes uniques après filtre. CVA6 7332/8813 recherches encore ambiguës. Coût des lignes candidates uniquement. Aucune campagne LLM ni nouvelle preuve CPU.
Parent 081e86a4dd25e2202626c53291ec22457d8c017a. CI, archives et certification à suivre sur la PR.

Correctif #404 · CI 49307779083 sur 5dfa2a3 en échec. Le test lexical nécessitait pyslang absent du job sans EDA. Fixture intégrale déplacée dans scripts/integration_native_search.py et explicitement obligatoire dans le job CVA6 avec la dépendance hierarchy. Test de coordonnées sans lexer ajouté. Un test local avec PYTHONPATH réduit puis les deux avec le lexer réussis. Aucune modification du calcul. Nouvelle CI et certification à suivre.

## #405 — RQ2 · Chaînes locales et branches d'écriture

6R sur #404 (989ade8). Voir docs/rq2-lot6r-405.md. Quatre tests réussis dont une fixture Slang 12.1.0, deux relectures CPU identiques après correction de la dernière instance. 2115 et 26402 chemins simples à deux arcs. 114 et 6 désaccords de branches isolés. Aucune conclusion fonctionnelle, temporelle ou LLM. Suite complète, CI, contre-audit et certification à suivre sur la PR. Prochaine dette ciblée, distinguer les branches répétées par portée élaborée.

## #406 — RQ2 · Branches répétées et processus élaborés

Parent #405 27b88f9 certifié pré-fusion, CI 49325020052 (50/50), quatre archives, commentaire 7717614859. Suite locale 4244 réussites, 10 ignorés.

6S · docs/rq2-lot6s-406.md. Les 114 et 6 désaccords historiques restent intacts dans #405. Résolution séparée de 243 liens sur ces 120 écritures par processus. Premier test en mémoire en échec sur tuples et listes après sérialisation, corrigé et testé sous les deux formes. Cinq tests ciblés réussis et deux rapports CPU identiques avant et après correction. Suite finale, CI et certification à suivre. Prochaine mesure envisagée sur le contexte des chaînes et prédicats, sans inférence ni hypothèse de priorité.

## #407 — RQ2 — Mesurer le contexte des chaînes locales avec prédicats

6T · docs/rq2-lot6t-407.md. #406 certifiée, CI 49421401478 à 50/50, commentaire 7717938832. Trois tests ciblés réussis. 3633 requêtes appariées, 28517 chemins résolus. Gain de contexte nul sur CV32E40P et 0,86 % sur RV64 face au témoin lexical dans la même instance. Aucune inférence. Suite complète locale prévue en fin de lot.
Parent 9147d3b484b671298be83ab72889d532f63e6cb6. CI, archives et certification à suivre sur la PR.

## #408 — RQ2 — Franchir les ports directs entre écritures et lectures locales

6U · docs/rq2-lot6u-408.md. Deux tests dont fixture Slang et deux parcours CPU identiques. 2814 paires structurelles via 598 connexions, 965 exclusions documentées. Aucune priorité ou influence prouvée. Suite complète locale en fin de lot.
Parent 82fbc6ed92d7b6e62a0c1dd56761f90a1852a458. CI, archives et certification à suivre sur la PR.

## #409 — RQ1 — Distinguer les adaptateurs de sortie des refus du corps RTL

6V · docs/rq1-lot6v-409.md. 1642 racines de sortie sur 2218 refus. Restent 11 et 565 refus du corps. Aucun changement de dénominateur historique ni de statut #401. Deux tests dont une fixture Slang et deux parcours CPU concordants. Suite complète locale en fin de lot.
Parent d6422694a9f7f3dc29c57ff676e7f7fdb5e1f09a. CI, archives et certification à suivre sur la PR.

## #410 — RQ1 — Consolider les bilans par famille sans confondre les niveaux de preuve

6W · docs/rq1-lot6w-410.md. 23145 visites sur 27 familles et 273155 sur 29. Deux tests locaux et réconciliation des deux CPU réussis. Pas de score global. Suite complète locale en fin de lot.
Parent 0b5fa2728d6bf1bb5f49a377eebebcdab6b82e99. CI, archives et certification à suivre sur la PR.

## #411 — RQ2 — Rejouer les chemins et prédicats locaux via MCP en lecture seule

6X · docs/rq2-lot6x-411.md. Deux rejeux SDK identiques, 3633 adresses et 28517 chemins locaux. Test du verrou SHA et des adresses réussi. Aucune inférence. Validation complète et bilan des CI dans les certifications.
Parent 4044f53a10fed4fb4f7298fcdb5a9f2e6252e75d. CI, archives et certification à suivre sur la PR.

## #412 — RQ1 — Vérifier les tokens écrits des 576 affectations résiduelles

6Y · docs/rq1-lot6y-412.md. Comparer les tokens physiques individuels au flux lexical contigu. Conserver les refus et les divergences d’origine sans modifier #401.

Parent 1cb627b83d9047442e2bbce125872a69bd497a05. Terminal Cloud indisponible (502). Aucun résultat local annoncé. CI, archives et certification à suivre. Aucune fusion ni inférence.

## #413 — RQ2 — Composer deux ports par symbole commun ou affectation locale

6Z · docs/rq2-lot6z-413.md. Contrôle croisé par jointure inverse, alternatives et retours conservés. Indices first et second dans le tableau #408 lié par empreinte.

Parent 0bac007680779b36f41ee7c16553d8234dde73e5. Terminal Cloud indisponible (502). Aucun résultat local annoncé. CI, archives et certification à suivre. Aucune fusion ni inférence.

## #414 — RQ2 — Borner les priorités locales et conserver les ordres inconnus

6Z · docs/rq2-lot6z-priorites-414.md. Paires de cibles entières dans un processus. Oracle synthétique Slang et dénominateur indépendant par groupes.

Parent 86c8f6812440e1b1244d913fd8cf7983e832a76b. Terminal Cloud indisponible (502). Aucun résultat local annoncé. CI, archives et certification à suivre. Aucune fusion ni inférence.

## #415 — RQ3 — Préparer un pilote de développement avec oracle de transition et Verilator

7A · docs/rq3-pilot-415.md. Quatre variantes publiques réservées au développement et exclues de l’évaluation finale. Questions de valeur, priorité, maintien et abstention. Contrôle prévu de 132 observations.

Parent 86b40907419fa3372e87d6c78545b2fb2e3aedbc. Terminal Cloud indisponible (502). Aucun résultat local annoncé. CI, archives et certification à suivre. Aucune fusion ni inférence.

## #416 — RQ3 — Séparer les conditions RTL, index et MCP du pilote

7B · docs/rq3-conditions-416.md. Même RTL et mêmes questions, dossiers distincts, contrôle des contenus partagés et rejeu des deux serveurs MCP. Aucun modèle lancé.

Parent 9cebf43a4fd5f358284b65c5fccbf9a2131535d0. Terminal Cloud indisponible (502). Aucun résultat local annoncé. CI, archives et certification à suivre. Aucune fusion ni inférence.

## #417 — Contre-auditer les ZIP de la campagne 6Y à 7B

Reprise depuis #411. Les 50 jobs de chacune des #412 à #414 ont réussi. #412 (49432611715) retrouve les tokens sur 574/576 refus du corps, dont 142 flux exacts et 432 contrôles individuels. Deux sites RV64 restent sans syntaxe. Aucune promotion vers #401. #413 (49432814573) recense 693 et 2191 chemins à deux ports, 128 et 354 avec extrémités. #414 (49433076773) distingue 1435 et 1790 alternatives opposées, 47332 et 32823 ordres inconnus, aucune priorité adjacente admise sur les CPU. #415 (49433444730) et #416 (49433738430) ont produit quatre séries de 33 observations Verilator et les quatre rejeux MCP du pilote. Statuts finaux dans les commentaires de certification.

Audit ponctuel séparé de la CI historique. Voir docs/audit-412-416.md. Script indépendant, manifeste épinglé, lecture seule. Ne pas utiliser le pilote public pour une évaluation indépendante. Restent le corpus réservé, les priorités non établies, les refus et dettes A–K. Aucune inférence autorisée.

Parent 9fd06c72f6af9f9c022a010deaf2965e24cae222. Terminal Cloud indisponible (502). Aucun résultat local annoncé. CI, archives et certification à suivre. Aucune fusion ni inférence.

### Bilan #412 à #417

Les #412 à #416 ont chacune réussi 50/50 jobs sur leur head. Certifications pré-fusion [#412](https://github.com/Antoine310/scientist_parseur/pull/412#issuecomment-7719656686), [#413](https://github.com/Antoine310/scientist_parseur/pull/413#issuecomment-7719659660), [#414](https://github.com/Antoine310/scientist_parseur/pull/414#issuecomment-7719662495), [#415](https://github.com/Antoine310/scientist_parseur/pull/415#issuecomment-7719664338), [#416](https://github.com/Antoine310/scientist_parseur/pull/416#issuecomment-7719671186).

Le [contre-audit](https://github.com/Antoine310/scientist_parseur/actions/runs/49435876075) sur 62c3ba655d11b5a772081429f65f19c55e8f86fb confirme les dix ZIP, les partitions et les 132 observations. Aucun modèle lancé. La CI historique de cette première version #417 (49435875981) a refusé la présence d'un workflow indépendant dans deux tests d'orchestration. Le lanceur ponctuel est retiré après usage, sans modifier les tests ni le graphe CI. Script et manifeste identiques au contrôle exécuté. Validation du nouveau head à suivre. Terminal Cloud toujours indisponible.
