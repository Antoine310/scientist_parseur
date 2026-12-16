# 7G — Pilote local public, protocole avant génération

Base #423, axes I et K, FUT-AGENT-01 et PR16-BENCH-01. Une question
opérationnelle précède toute généralisation. À budget égal, ajouter l'index
ou les réponses MCP préchargées change-t-il les réponses justifiées sur le
pilote 7A ? L'effet peut être nul ou négatif. Aucun essai sur la réserve 7E.

## Critères et limites fixés

- Candidat CPU local Qwen2.5-Coder-3B-Instruct Q4_K_M et llama.cpp
  b13072 de #279, révision, empreintes et configuration vérifiées. Retenu
  avant observation pour la calibration historique 8/8. Le 0,5B a déjà
  échoué à 3/8 en #250 et reste exclu, comme le deuxième échec de #254.
  Aucun remplacement si la nouvelle calibration échoue.
- Rejouer les huit contrôles #250 sans modifier prompts, ordre, graine 250,
  seuil 7/8 et zéro erreur sur les deux inconnues. Limites 384 tokens
  d'entrée et 48 de sortie. Le changement de transport et le redémarrage
  complet du serveur justifient ce contrôle.
- Après qualification seulement, un bloc public de 48 essais. Ordre BCA
  (bloc 3 de 7F) fixé avant les réponses. Quatre familles de questions sur
  quatre variantes corrélées. Même message utilisateur JSON compact que
  7F avec la consigne 7D et un seul exercice. A donne le RTL, B ajoute
  l'index et C les trois réponses MCP préchargées. Aucun outil interactif.
  Même schéma JSON de sortie pour tous les bras, sans valeur attendue.
- Décodage glouton, graine 250, CPU deux threads, contexte 8 192.
  Limites de 6 000 tokens d'entrée et 192 de sortie par essai, 120 s par
  demande de génération. Maximum 56 demandes locales calibration incluse.
  Aucun appel à un fournisseur, aucune dépense API. Aucune relance
  automatique d'une demande incertaine. Conserver les échecs et troncatures.
- Serveur de confiance neuf par question, répertoire privé temporaire,
  environnement minimal, socket Unix locale, contrôle de restriction réseau,
  aucun outil ou accès au dépôt donné au modèle, aucun partage de cache
  de dialogue. Refuser avant génération si l'identité, le transport ou le
  budget ne sont pas vérifiables. L'exécutable natif doit lire ses poids et
  bibliothèques. Le protocole ne constitue pas un bac à sable pour du code
  arbitraire ou un agent autonome.
- Critère principal conjoint 7D sur 16 cases par condition. Publier aussi
  exactitude finale, cause, écritures, calcul, citations, abstentions,
  erreurs d'intégration, latences et compteurs de tokens. Comparer les
  résultats appariés par question. Le décodage contraint aide à produire
  le format et fait partie du protocole. Aucune inférence de supériorité
  ou d'indépendance statistique sur ce bloc de développement.

## Résultat observé après gel du protocole 8591121

Lanceur f55bf35. Calibration 8/8, dont deux inconnues correctes.
[Reçus publics des 56 générations](https://github.com/Antoine310/scientist_parseur/pull/424#issuecomment-7754383938).
Les nombres suivants portent sur les 16 essais prévus de chaque condition.
La justification regroupe cause, écritures et trace du calcul. Le score
conjoint exige aussi réponse et citations exactes.

| Condition | Réponse | Cause | Écritures | Calcul | Justification | Citations | Conjoint | Tronquées |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A RTL | 4 | 14 | 8 | 8 | 8 | 0 | 0 | 0 |
| B RTL et index | 0 | 10 | 4 | 4 | 4 | 0 | 0 | 0 |
| C RTL, index et MCP préchargé | 2 | 8 | 2 | 2 | 2 | 0 | 0 | 2 |

Sur les 16 triplets, quatre réponses exactes uniquement avec A (maintien),
deux uniquement avec C (débordement w4-0 et w8-0), dix sans réponse
exacte. Aucun succès sur la priorité simultanée. Pour les douze cas exigeant
une abstention, dix valeurs injustifiées et deux sorties interrompues à
192 tokens (w4-1-D-C et w8-1-D-C). Ces dernières restent hors correction
et dans le dénominateur prévu. C obtient 2/14 sur les sorties évaluables.
Aucune erreur de transport observée.

Le recomptage des lignes montre que B inclut les ancres requises 16 fois
sur 16 et cite aussi une ligne inexistante 16 fois. Pour C, ces fréquences
sont 2/14 et 14/14, pour A 0/16 et 0/16. Examiner en 7H la convention
de numérotation et le rattachement au fichier avant toute nouvelle campagne.
Conserver ce score strict et le résultat négatif initial.

| Condition | Tokens entrée | Sortie | Médiane génération (s) | Cumul génération (s) | Démarrages cumulés (s) |
|---|---:|---:|---:|---:|---:|
| A | 11 780 | 843 | 18,96 | 302,90 | 29,88 |
| B | 17 908 | 1 724 | 31,93 | 513,99 | 29,47 |
| C | 43 876 | 1 420 | 70,02 | 1 162,56 | 29,72 |

77 551 tokens hors calibration. C consomme 3,72 fois les entrées de A.
Ces temps locaux excluent notamment acquisition, construction des
représentations et tokenisation préalable. Aucun gain démontré sur ce
bloc public. Ni estimation du coût total, ni comparaison intermodèle,
ni conclusion sur une consultation MCP adaptative.

Le serveur a signalé une correction interne du type du jeton de contrôle
128247 (</s>). Espaces de noms indisponibles et Landlock indisponible
dans cet environnement. Filtre seccomp réseau et socket Unix pour le
serveur de confiance. La lecture de fichiers par le binaire natif reste
possible. Les poids temporaires ne sont pas distribués.

### Vérification hors ligne depuis la racine du dépôt

Avec PACK pointant sur le dossier décompressé du lot 7G, vérifier les
empreintes, les paquets reconstruits, les budgets et les scores avec
le correcteur 7D puis recompter séparément depuis les réponses publiées
et les observations Verilator. Aucun poids requis.

```sh
(cd "$PACK" && sha256sum -c SHA256SUMS)
python -m scripts.audit_rq3_local "$PACK/run" "$PACK/conditions" "$PACK/oracle" > /tmp/rtlprep-7g-scores.json
cmp "$PACK/scores.json" /tmp/rtlprep-7g-scores.json
python "$PACK/recount.py" "$PACK/oracle" "$PACK/conditions"
```

Une nouvelle expérience autorisée utiliserait un dossier neuf et les
phases check, calibrate puis pilot de scripts.run_rq3_local avec les
mêmes quatre arguments (poids, archive du moteur, conditions, dossier).
Conserver tout état interrompu sans réémettre les demandes incertaines.
