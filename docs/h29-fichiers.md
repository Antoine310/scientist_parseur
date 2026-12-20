# H29 · Comparer à fichiers entiers

Départ [#582 certifiée](https://github.com/Antoine310/scientist_parseur/pull/582#issuecomment-7885644801)
à `211f071ee13b5eba2bc85f6247aadb14d4b156a5`, CI 50616388567.
La campagne H28a est close. Aucune réutilisation de son autorisation.

## Protocole avant mesure

Reprendre les 17 questions publiques H28a, leurs consignes, stimuli, clés et
fichiers sans correction rétrospective. Deux passages, inverser l’ordre dans
chaque paire au second et alterner le premier format par question. Zéro
historique ni outil, même modèle et même budget de sortie dans chaque paire
si un lancement ultérieur est autorisé. Geler les deux contextes avant
génération. La réserve de 72 questions reste fermée. Les prix de H28a
servent uniquement au devis. Les comptages locaux ne sont pas une facture.

- **A, RTL-Fichiers.** Reproduire les 17 messages A à l’octet près.
- **I, RTLPrep-Fichiers.** Transformer chaque fichier sans consulter les
  questions ni les réponses. Numéro décimal par ligne, identité de fichier
  en tête pour les chaînes. Conserver le texte physique, commentaires,
  blancs, processus secondaires, macros et code hors configuration compris.
  Intégrer un index compact des écritures et chemins de contrôle de tous
  les `always_comb` physiques via le moteur H23. Vérifier la correspondance
  avec les reçus H27 par instance. Les autres constructions restent
  consultables dans le texte. Les refus sémantiques restent refusés.
  Cette vue hybride est nouvelle. F et Q de H28a étaient des vues de blocs.
- **N, témoin de numérotation hors ligne.** Même présentation des fichiers
  que I sans index. Décomposer exactement les écarts de tokens d’entrée
  par message complet, légendes incluses. Sans essai N auprès du modèle,
  un écart de qualité entre A et I ne peut être attribué au seul index.

Périmètre primaire, huit circuits publics puis trois fichiers locaux CVA6,
trois questions LSU–OBI et trois SRAM. Ne pas agréger les répétitions comme
des problèmes indépendants. Distinguer le texte physique des occurrences
élaborées, les chemins syntaxiques de la priorité effective et les chaînes
isolées de l’exécution du CPU. Le coût de trouver les fichiers reste hors
mesure. La sélection des blocs B de H28a reste un témoin secondaire.

## Conditions bloquantes

Vérifier toutes les sources, les relations par une seconde lecture et les
coordonnées en remontant des écritures. Restaurer les fichiers depuis le
message sans accès implicite. Vérifier l’égalité des contextes pour les
questions partageant les mêmes fichiers. Refuser toute altération de
ligne, de garde, d’ordre, de format, de grille ou de budget. Ne supprimer
aucun cas pour rentrer dans une fenêtre. Distinguer les blocs physiques
sans correspondance H27, sans les déduire inactifs dans toute configuration.

Tout nouvel essai facturé nécessite un plafond propre et le comptage des
entrées. Conserver valeurs, lignes, justification relue séparément, cas
indéterminés, désaccords, refus, erreurs, troncatures, entrées, sorties
dont raisonnement, coût total et latence. Conserver les résultats négatifs
et distinguer les dépenses de construction et d’inférence. Aucun gain
présumé. Les questions connues et les témoins au plafond de H28a limitent
la portée de ce diagnostic.

## Référence avant construction de I

[Contrôle indépendant](../scripts/h29_reference.py) après 83a6813. Les 17
messages A sont identiques aux références de H28. Les 16 sources distinctes
comprennent huit circuits, trois fichiers locaux et cinq fichiers des
chaînes. Référence physique par remontée depuis les affectations avec
slang 12.1.0, à partir des intervalles du catalogue H27, des circuits et
d’un bloc complémentaire de ex_stage.sv aux lignes 332–338. Ce bloc sous
`CVA6Cfg.SuperscalarEn` ne possède pas de correspondant dans le catalogue
élaboré considéré. L'index de I devra le retrouver sans ces intervalles.

La première remontée limitée aux affectations simples a manqué les deux
`&=` aux lignes 1465 et 1466 de cva6.sv. L’écart a été détecté par H27.
La référence corrigée inclut les expressions d’affectation composées.
Au total 42 blocs et 179 écritures physiques attendus, dont 16 blocs
et 30 écritures sur les petits circuits. Pour les deux CPU, 25 des 26
blocs correspondent à 77 occurrences et 387 écritures après élaboration.
Les 30 refus H26 de cet échantillon sont conservés. Comparer les cibles,
opérateurs, expressions, coordonnées, ancêtres, clauses et étiquettes.
Le frontal est partagé, les parcours sont distincts. Empreinte de la
référence `b6c10c68498cc614b06b2481f05aa0cc13fa8991bdffd8ba9ec6da5edf719057`.
