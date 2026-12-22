# O8-D — Consultation progressive

## Contrat du lot avant implémentation

Bases [C1–C4](objectif-8-valeurs.md) et [Q6](objectif-8-fidelite.md).
Distinguer ce que le moteur sait, ce que le client demande, ce qu'il
reçoit et ce qu'il peut en déduire. Aucun appel de modèle, aucun changement
des témoins historiques. Les identifiants de reprise ne sont pas des secrets.

1. D1, relier le résumé d'une cible exacte aux alternatives de la même
   décision. Test de retour à la vue C2 et de refus de mélange de profils,
   de cibles et d'instantanés. Garder les inconnues explicites.
2. D2, retrouver les lignes RTL de processus, écriture, déclaration et
   initialisation dans des sources autorisées et figées. Aucun chemin
   fourni par le client. Refuser les dérives et signaler les ancres manquantes.
3. D3, borner la consultation et reprendre à la première unité non livrée.
   Vérifier égalité exacte après concaténation, y compris au seuil,
   sans interpréter une limite comme un résultat vide.
4. D4, mesurer hors ligne le coût cumulatif des requêtes et réponses
   complètes, puis le rappel des informations requises. Séparer le panel
   local et les 12 questions intermodules Q6. Reprendre V6 avec le contrôle
   indépendant de la lecture terminale et conserver les résultats initiaux.
5. D5, comparer l'API Python et un serveur MCP stdio en lecture seule.
   Tester erreurs, limites, instantané différent et accès hors périmètre.

## Oracles indépendants

Le panel public comporte sept cibles positives, trois cibles absentes et
18 alternatives. Les quatre puis six chemins des deux profils audit_top
comprennent une écriture ligne 4 ou aucune. Les deux lanes ont chacune
quatre chemins dont un avec les deux écritures lignes 4 puis 5.
Les lignes d'intérêt sont 1, 3, 4 et 8 pour les deux cell_i, 1, 3, 4
pour spare, 1, 3, 4 et 5 pour lanes.a et en plus 12 pour lanes.b.
Une ligne peut porter plusieurs rôles. Une ligne seule ne prouve ni
la résolution d'un symbole ni l'exécution d'un chemin.

Sur Q6, attendre 11/12 questions intégrales complètes et 45/46 faits.
Le complément V6 historique coûte 680 tokens requête et réponse comprises.
Mesurer toute nouvelle stratégie avec les coûts des tentatives, sans
supposer que le client sait quel fait manque. Les bras ciblés à l'aide
de l'oracle doivent être identifiés comme tels. Reporter les surcoûts.

## #459 · O8-D1 — Liens de décision

Base #458 ed2a9a6ed9a8aebca7b067a14fa91469fe3be3a6. Sur trois profils, sept résumés retrouvent les sept décisions C2 et leurs 18 chemins à l’identique. Trois absences locales sans référence. Le condensat lie cible, profil, manifeste et rapport. Il ne garantit ni autorisation ni exhaustivité du rapport.

Validation locale, actionlint et pytest (4664 passed, 10 skipped in 17.40s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Vérifier les lignes RTL et les ancres refusées.

## #460 · O8-D2 — Retour au RTL

Base #459 7e2cf22207daac8f65723e4563cae2400e105082. Les 28 lignes attendues sur sept consultations concordent avec les octets épinglés, après retrait des fins de ligne. Les rôles partagés sont regroupés par coordonnée. Une ancre indisponible est signalée. Aucune lecture de chemin client, aucune garantie de contexte syntaxique complet.

Validation locale, actionlint et pytest (4665 passed, 10 skipped in 15.59s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Borner les réponses avec reprise exacte.

## #461 · O8-D3 — Reprise par curseur

Base #460 e0aadb0a3e29bfc1b375d6143a075bba7695a392. Sur sept cibles, 7 pages de résumé, 11 de détail et 14 de RTL restituent les données sans perte. Limites respectives de 4096, 4096 et 640 octets de JSON canonique par appel. Un chemin est indivisible. Le statut budget exige une limite supérieure, une enveloppe impossible est refusée. Le curseur détecte la dérive, il ne sert pas au contrôle des droits.

Validation locale, actionlint et pytest (4666 passed, 10 skipped in 16.20s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Mesurer le coût cumulé et le rappel intermodule.

### D4 · Règle de sélection avant mesure

Pour chaque question Q6 et chaque mode, partir des pages livrées par Q6.
Interroger une fois par couple instance et port les extrémités finales
des chemins visibles, dans l'ordre lexical. Aucun arrêt sur succès.
Ne réunir que des séquences complètes attestées chacune sur un chemin.
Comparer le total au budget initial, sans prétendre respecter ce budget
après supplément. Pour le panel local, cumuler les trois étapes de D3.
Compter séparément requêtes et réponses JSON canoniques hors transport.

Comptage cl100k_base hors transport et génération. Les colonnes de tokens
représentent requête / réponse / total cumulés sur le panel.

| Parcours local | Tokens |
|---|---|
| Résumé | 137 / 2744 / 2881 |
| Puis détail | 944 / 12664 / 13608 |
| Puis lignes RTL | 2054 / 15245 / 17299 |

| Q6 initial | Avant | Après | Requêtes ajoutées | Questions complètes avant → après | Dépassements |
|---|---|---|---:|---|---|
| Intégral | 3638 / 233159 / 236797 | 5950 / 360250 / 366200 | 88 | 11 → 12 | sans plafond |
| 2048 | 498 / 16771 / 17269 | 1789 / 75292 / 77081 | 49 | 7 → 8 | 12/12 |
| 8192 | 554 / 45099 / 45653 | 2536 / 148964 / 151500 | 76 | 11 → 12 | 6/12 |

V6 retrouve le complément historique de 680 tokens parmi trois sondages.
Quatre appels au total, 2621 tokens en intégral ou 2618 dans les deux autres
modes. À 2048 avant supplément, conserver après extension les refus F6
(pc_ex), V4 (commit_csr), V5 (commit_fe) et V3 (faits présents mais deux
séquences non liées). Un rappel de 43/46 ne garantit donc pas les liens.
Ces résultats mesurent la restitution de témoins structurels.

## #462 · O8-D4 — Coût des compléments

Base #461 e6adfa275d49053e758f3759c8431d629f47c06c. Les 12 questions Q6 intégrales passent de 45 à 46 faits sur 46 et de 11 à 12 questions complètes au prix de 88 appels supplémentaires et de 129403 tokens en plus. Les 12 parcours initialement limités à 2048 dépassent ce plafond après complément. Aucun gain de raisonnement démontré.

Validation locale, actionlint et pytest (4667 passed, 10 skipped in 16.67s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Vérifier la parité MCP et conserver les cas négatifs.

### D5 · Mode opératoire

Serveur optionnel dédié avec le SDK MCP épinglé, un profil et un fichier
autorisés au démarrage. Fournir l’empreinte du rapport vérifié hors bande.
Exemple avec le rapport C2 publié et la source du dépôt.

    python -m rtlprep.decision_mcp decisions.json "$SHA256_C2" lanes lanes.sv benchmarks/o8c/lanes.sv

Appeler rtl_decision avec target=lanes.a.q. Lire rows[0].detail_ref puis
passer cette valeur comme ref avec stage=detail ou stage=rtl. Conserver
les arguments et ajouter cursor lors des reprises. Le plafond max_bytes
exclut le transport MCP. Les entrées de démarrage relèvent de l’opérateur.
Une erreur d’empreinte interdit le démarrage. Le service ne lance aucun
outil EDA et ne modifie pas les outils historiques.

## #463 · O8-D5 — Consultation MCP progressive

Base #462 5e04e0920dc766805fa16352712f38f35ea4e091. Sur trois profils stdio, 38 réponses structurées identiques à Python et 18 refus attendus. La signature initiale non sérialisable a été corrigée et la raison du refus de référence vérifiée. Le serveur dédié lit un rapport C2 figé et une source autorisée. Ni preuve à la demande ni mesure du transport.

Validation locale, actionlint et pytest (4668 passed, 10 skipped in 16.79s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — O8-E, mesurer et réduire la redondance sans perdre les alternatives.
