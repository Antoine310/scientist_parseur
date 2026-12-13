# Coordonnées des écritures après #327

Base d9a733708905e18216d16545c0e3051dbbee2212. A/B/C/D/F/G/H/K.
Référence indépendante v1, sites NBA explicites actifs uniquement.
Conserver les inconnues, PR65-PATH-01 et PR31-EVENT-01. Aucun changement
du graphe historique, des dénominateurs ou des 50 jobs. Un reçu JSON
par étape dans le job CVA6. Comparer les ensembles par identifiant,
conserver le lien configuration, AST, population et processus.

1. Mesurer avant extension. Rejouer les 6 et 11 sites OpenTitan de #318.
   Sur le fichier FF CV32E40P de la révision #327, Slang refuse le défaut
   ADDR_WIDTH=5 (lecture du bit 5). Archiver ce refus sans dénominateur.
   Avec ADDR_WIDTH=6 comme dans id_stage ligne 932 et FPU=0, attendre
   deux sites mem[0], trois sites par registre 1 à 31, aucun site FP actif.
2. Séparer indice élaboré et donnée dynamique. Le résidu mesuré impose
   d'abord de vérifier la déclaration du genvar local. Exiger 95 mots
   de 32 bits aux coordonnées exactes, refuser une constante contradictoire.
   Pour dyn[selector] de #325 énumérer les huit valeurs binaires, aucune
   coordonnée certaine. Tester également une plage non alignée, conserver
   les valeurs hors bornes. Maximum 256 choix par site.
3. Décomposer une concaténation simple de tranches disjointes par décalage
   depuis la droite. Vérifier les 64 valeurs de six bits en simulation,
   refuser toute collision interne. Un seul site parent par affectation.
4. Filtrer les paires statiques par gardes directes. Témoin a et !a
   impossible ensemble, a et b possibles. Énumérer les quatre valuations
   et garder inconnus les cas indirects. Aucune priorité entre processus.
5. Rendre ces résultats consultables en lecture seule par MCP, y compris
   les refus. Vérifier l'identité de l'instantané, les réponses stdio et
   les erreurs. Aucun score agent déduit du transport.

## Consultation et revue de lot

Produire les mesures via les étapes Validate du workflow puis lancer
`python -m scripts.check_coordinate_mcp reports reports/coordinate-mcp`.
Après vérification indépendante de l'archive, fournir le fichier et son
empreinte SHA-256 de confiance à `python -m rtlprep mcp --coordinate-snapshot FILE SHA256`.
L'outil `rtl_nba_coordinates` accepte offset et limit (8 par défaut,
16 maximum), configuration_id et site_id. Sans filtre, parcourir jusqu'à
total. Le digest authentifie le fichier relativement à la référence
fournie par l'opérateur. Le serveur ne refait aucune analyse.

Le champ status décrit uniquement la localisation simple #325. Une
extension peut fournir index_domain ou copy_lsb_first pour un site
inconnu de cette vue. possible et certain portent sur l'indice externe
si l'affectation a lieu, inner_lsb_first sur le mot interne éventuel.
Les paires sont répétées aux deux extrémités pour la navigation.
Dédupliquer par configuration et couple non ordonné d'identifiants.
Une absence de champ pairs indique une analyse non demandée. Les 122
sites de six configurations servent au test de transport. Ne pas en
dériver un taux global ni les mélanger avec les sites du défaut refusé.

| Axe | État après le lot |
| --- | --- |
| A | Réconciliation v1 par site. Échec de la configuration à cinq bits conservé. |
| B | Sélections simples, indices générés et copie concaténée directe. Refus enum inchangés. |
| C | Reçus par configuration, processus, pointeur et ligne, sans promotion historique. |
| D | Conjonctions binaires à échantillon commun. PR65-PATH-01 et PR31-EVENT-01 ouvertes. |
| E | Banque FF isolée, pas de nouveau résultat ISA, CPU ou RVFI. |
| F | Deux témoins simulés à 64 vecteurs chacun. Aucune nouvelle preuve formelle. |
| G | OpenTitan et CV32E40P. Le cas dynamique reste synthétique. |
| H | Lecture paginée stdio par site. La provenance du digest incombe à l'opérateur. |
| I | Pas de score agent. Réserver des cas non diffusés pour les trois niveaux de capacité sans priorité fournisseur. |
| J | Contrôles négatifs de cohérence, aucune conclusion de sécurité. |
| K | Rejeu par scripts. Certificats différentiels et détails Git sur les PR. |

Écart motivé par #328, les 93 indices non littéraux étaient élaborés.
Leur traitement précède la généralisation des données dynamiques.
Après revue de la pile, proposer les quatre sorties suivantes.

1. Comparer les 95 mots entre eux en distinguant indice externe et bits
   internes. Attendre 94 paires de même mot et aucune collision entre mots.
2. Relier les conditions de reset, décodage et priorité des ports A/B
   aux sites réels. Reprendre les oracles #220 sans extrapoler leur preuve.
3. Vérifier les intersections dynamiques par énumération indépendante,
   y compris deux sélecteurs corrélés et des indices hors bornes.
4. Transférer sur une autre IP et réserver un jeu inédit avant diffusion
   pour comparer RTL brut, index et MCP avec citations et abstentions.
