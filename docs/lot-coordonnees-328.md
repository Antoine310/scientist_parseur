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
