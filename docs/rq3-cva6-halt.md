# 7S — Suivre un arrêt de CVA6 entre modules

## Préenregistrement public avant mesure

CVA6 cv64a6_imafdc_sv39, empreinte de configuration 24fbbcee0d7cf4e1d7d60bf227fdbef5c2b79a54a914e5942cafdeced381420d.
Douze questions appariées, six niveaux de composition proposés. Le rang
de difficulté est une hypothèse. Les douze cas appartiennent à une même
famille, sans prétention de généralisation. Pas de nouvelle inférence.

| Niveau | Deux situations | Oracle fixé avant génération des messages |
|---|---|---|
| 1. Câblage | Relier la sortie d'arrêt du contrôleur au frontend, puis remonter l'entrée CSR du contrôleur | halt_ctrl → halt_i et halt_csr_ctrl ← halt_csr_o |
| 2. Deux arrêts | Avec les deux drapeaux de fence actifs et les deux options de vidage à zéro, puis CSR seul | (halt_o, halt_frontend_o) vaut (0,1) puis (1,0) |
| 3. Propagation | Redirection de commit à 256 avec wfi_q égal à 0 puis 1 | (halt_i, npc_d) vaut (0,260) puis (1,256) |
| 4. Priorités | Flush CSR à 256 et retour à 512, sans puis avec exception vers 768 | (set_pc_commit_o, npc_d) vaut (0,512) puis (0,768) |
| 5. Deux fronts | WFI depuis zéro puis IRQ, ou WFI et IRQ simultanées puis repos | (wfi_q, npc_q) après chaque front vaut (1,260),(0,256) puis dans le second cas (0,260),(0,260) |
| 6. Information partielle | wfi_q initial inconnu, IRQ, avec redirection de commit, puis même cas avec retour à 512 | (wfi_q, npc_q) après le front vaut (0,inconnu) puis (0,512) |

Hypothèses locales binaires aux interfaces. Une entrée inconnue désigne
deux états initiaux possibles, pas une valeur X simulée. Injection des
stimuli aux frontières des blocs. On n'affirme ni leur atteignabilité ISA,
ni un arrêt général du processeur, ni une preuve temporelle globale.

Trois vues des mêmes questions. F = fichiers RTL complets numérotés
pertinents. V = extraits bruts avec deux lignes voisines de chaque côté
des sites nécessaires. R = lignes exactes, dont les deux liaisons issues
de #436, complétées manuellement par les gardes et frontières temporelles
utiles. V et R bénéficient des mêmes adresses connues. Comparer R à V
pour isoler la sélection de contexte, et à F comme référence coûteuse.
R est hybride et ne mesure pas une découverte autonome des dépendances.
Les témoins complets ne présument pas que les modèles acceptent leur taille.

Séparer résultat, mécanisme et localisation. Évaluer les localisations par
couverture des ancres requises et validité des lignes, sans exiger un
ensemble minimal unique. Compter séparément les inférences invalides et
les abstentions. Conserver les échecs et les coûts même sans bonne réponse.
Mesurer par question, modèle et vue entrée, sortie incluant raisonnement,
total et coût. Estimer sans cache, moyen de planification de 256 tokens
de sortie et limite de 2048. Prévoir un comptage fournisseur avant envoi.
