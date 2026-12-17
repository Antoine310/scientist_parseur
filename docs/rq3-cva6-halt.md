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

## Résultats hors ligne et budget prévisionnel

Tarifs standard courts en USD par million de tokens, [source](https://developers.openai.com/api/docs/pricing/).
Sol 2 en entrée et 10 en sortie, Terra 1 et 5. Estimation cl100k_base
épinglée #407 sur les messages sérialisés. Les compteurs réels peuvent
différer selon le tokenizer et l'enveloppe API. Hors change, taxes,
comptages éventuels et construction de l'index. Le raisonnement est
inclus dans la sortie. Les données suivantes sont des scénarios.

| Niveau, deux questions | Entrée F par modèle | Entrée V | Entrée R |
|---|---:|---:|---:|
| 1 | 60 496 | 1 544 | 684 |
| 2 | 7 484 | 762 | 636 |
| 3 | 192 606 | 4 446 | 2 184 |
| 4 | 192 616 | 4 456 | 2 194 |
| 5 | 192 836 | 6 164 | 3 016 |
| 6 | 192 878 | 6 206 | 3 058 |
| Ensemble | 838 916 | 23 578 | 11 772 |

| Deux modèles | Appels | Entrée | Sortie | Total | USD |
|---|---:|---:|---:|---:|---:|
| V + R, 256 en sortie | 48 | 70 700 | 12 288 | 82 988 | 0,198210 |
| V + R, 2 048 | 48 | 70 700 | 98 304 | 169 004 | 0,843330 |
| F + V + R, 256 | 72 | 1 748 532 | 18 432 | 1 766 964 | 2,761038 |
| F + V + R, 2 048 | 72 | 1 748 532 | 147 456 | 1 895 988 | 3,728718 |

Le plus long message F est estimé à 96 439 tokens, V à 3 103 et R à
1 529. Le profil de transport 7O limité à 2 048 en entrée ne convient
donc pas à tous les bras. Aucun changement de plafond ni déclenchement
API dans cette PR. Revalider fenêtres, paliers de prix, compteurs
fournisseur, débit et plafond en euros avant une campagne payante.

## Reproduire et corriger

Dans le job CVA6 de la CI, reprendre le checkout et les rapports de
#436 et les rangs de #407. La commande suivante crée 36 fichiers à
soumettre séparément, sans le corrigé. Installer tiktoken 0.12.0.

```bash
inputs=(upstream_cva6_core reports/rq-native-delivery/cva6-rv64.json reports/rq3-cross-module.json)
python -m scripts.rq3_halt "${inputs[@]}" js-tiktoken-1.0.21.tgz --export messages > cost.json
python -m scripts.check_rq3_halt "${inputs[@]}" > traces.json
python -m scripts.score_rq3_halt 5a messages/5a-R.txt reponse.json
```

Le contrôleur de correction attend le texte de la réponse JSON. Garder
une conversation isolée par message, sans accès au dépôt, à ce document
ou au corrigé public. Comparer à l'intérieur d'une même question. Garder
les refus et dépassements de budget dans le dénominateur de campagne.
Le critère fonctionnel exige answer et mechanism. Les témoins intermédiaires
ne mesurent pas la chaîne de pensée. Les citations supplémentaires
présentes dans le message sont signalées, leur pertinence reste à auditer.
La visibilité des lignes varie selon la vue.

Contrôle local par Verilator 5.040 sur un banc dérivé de lignes épinglées.
Les raccordements sont contrôlés textuellement puis modélisés par des fils.
Le banc conserve les affectations utiles, remplace des champs par des
constantes et fixe des branches inactives. Douze observations simulées,
incluant les deux initialisations possibles pour chaque cas du niveau 6.
Les niveaux 2 et 3 partagent deux observations, les quatre premiers
tests combinatoires incluent aussi le niveau 4. Le niveau 1 est vérifié
sur les ports physiques. Aucune simulation du CPU entier. Les variantes
locales et la sélection manuelle des gardes limitent la validité externe.
Les timings et les dépenses réelles des modèles restent inconnus.
