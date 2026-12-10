# Trois lots sur les métriques et le transfert au filtre OpenTitan

La base est la [#285 certifiée](https://github.com/Antoine310/scientist_parseur/pull/285#issuecomment-7564690777)
sur `fd7da6f09dbe451faea98cc90b4b4996c2741543`.
Le pilote a obtenu zéro identifiant invalide et quatre
réponses injustifiées par condition. Il motive une consultation
déterministe de candidats explicitement identifiés. La
[finalité v1.1](roadmap-pilotage-2026-12-08.md#01-finalité-scientifique--clarification-du-9-décembre-2026)
guide les trois lots.

| Lot | Axe et dette | Porte de sortie |
| --- | --- | --- |
| Métriques bornées | C1/H1/I1, `FUT-AGENT-01`, `FUT-MCP-01` | Lire un champ numérique exact avec révision, type et scope. Préserver la distinction entre zéro, fiche absente, mesure absente et portée incompatible. Contrôler la même réponse via l'API, la CLI et MCP. |
| Transfert au filtre OpenTitan | A1/D1/F1/G4/J1, `FUT-OT-01` | Comparer un filtre synchrone réel à une référence par suite d'échantillons. Ancrer les profils et le reset, vérifier par simulation et par induction avec mutant. |
| Exploitation et transfert des reçus | C1/F1/H1/K1, `FUT-EVIDENCE-BRIDGE-01` | Projeter les observations et preuves avec leurs prémisses et vérifier les nouveaux pointeurs. Tester la lecture typée sur ce corpus distinct des arbitres et des CPU. |

Les lots avancent en brouillon empilé, avec les 50 jobs
existants. Les preuves et résultats acquis sont référencés.
Le corpus final indépendant et l'évaluation de l'agent
interactif restent des jalons distincts de la feuille de route.

## Premier contrat de lecture

Un identifiant de fiche, un nom de métrique et les trois
champs de garde exacts sont nécessaires. Le type et la portée
sont des chaînes du catalogue. La révision désigne le RTL
amont. La réponse positive contient l'hypothèse, les limites
et le pointeur d'archive de la fiche. Une discordance de garde
refuse la valeur même si le champ existe. Les résultats
d'absence portent sur le catalogue chargé et sur cette
requête exacte. Le service ne déduit aucune nouvelle mesure.

## Parité de consultation

L'outil `rtl_evidence_metric` est enregistré si l'opérateur
charge explicitement un catalogue. La CLI équivalente est
`rtlprep evidence-metric`. Les cinq arguments sont
`item-id`, `metric`, `kind`, `revision` et `scope`.
Consulter d'abord le catalogue si les gardes sont inconnues.

Huit requêtes avec attendu indépendant sont rejouées sur les
trois transports. Elles comprennent quatre valeurs observées
ou archivées, une mesure absente, deux gardes incompatibles
et une fiche absente. La lecture de quatre valeurs ne mesure
pas la capacité d'un modèle à choisir l'ID ou la métrique.
