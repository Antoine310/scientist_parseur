# Objectif 8 — Rendre les connaissances RTL accessibles et intelligibles

[Plan actuel, critères de sortie et journal des objectifs 8 et 9](roadmap-objectifs-8-9.md)


Prolongement de la [proposition Q0–Q7](https://github.com/Antoine310/scientist_parseur/blob/280c58206b105bce2db1bf2b8127ec690d75dc64/docs/roadmap-consultation-llm-2026-12-15.md)
et de son [état de l'art](https://github.com/Antoine310/scientist_parseur/blob/280c58206b105bce2db1bf2b8127ec690d75dc64/docs/etat-art-2026-12-15.md).
La PR #418 reste distincte. Aucune reproduction de hdl-kgraph revendiquée.

## Critères et expériences

1. Accessibilité. Retrouver les candidats depuis un nom sans connaître
   fichier, ligne ou ordinal. Mesurer rappel des faits nécessaires,
   ambiguïtés, refus et étapes de consultation.
2. Intelligibilité. Comparer à faits constants les lignes et les relations
   explicites avec leur provenance. Puis isoler l'apport des gardes, des
   priorités qualifiées et des transitions. Garder la distinction entre
   présence, fidélité, influence, observation et preuve.
3. Efficacité. À qualité comparable mesurer entrée, sortie, total,
   raisonnement déclaré inclus dans la sortie, latence, coût de construction
   amorti et coût de tous les appels, y compris les échecs. Rapporter aussi
   les pertes par question et les dispersions sur répétitions.

[7T](https://github.com/Antoine310/scientist_parseur/pull/438#issuecomment-7805445353)
donne 50 795 tokens totaux en V et 28 128 en R hybride. La sortie passe
de 4 457 à 5 302. Sur Terra 6b seul, le compteur de raisonnement passe de
218 à 597. Ces observations motivent une expérience. Elles ne démontrent
ni une reconstruction mentale particulière ni un effet causal du format.
Les questions 7S restent un jeu public de développement. Préenregistrer
une réplication sur cas indépendants avant toute conclusion scientifique.

## Premier contrat Q1–Q2, avant implémentation

Une vue commune en lecture seule sur les six rapports ports, crossings,
delivery, chains, branches et scopes de même configuration et population.
Deux entrées, nom exact du signal parent ou nom de port enfant. Rendre les
homonymes et les refus, puis tous les sites d'écriture et lecture connus
à une traversée de port. Lier les gardes if qualifiées à chaque site,
avec polarité et source. Retourner une page bornée, identité de l'instantané,
nombre connu, suite et limites. Même résultat logique Python, CLI et MCP.

Oracle CVA6 manuel dans core/cva6.sv. halt_ctrl relie controller_i.halt_o
ligne 1410 à i_frontend.halt_i ligne 719 et commit_stage_i.halt_i ligne
1161. Ne pas joindre halt_frontend. Le consommateur npc_d du frontend
ligne 406 a une garde positive set_pc_commit_i ligne 405. Tester aussi
des homonymes, un port refusé, les pages et les dérives de population.
Réconcilier toutes les connexions #408 sur les deux configurations.
Aucune relation temporelle ou priorité déduite du seul opérateur.

## Consultation reproductible

Dans l'archive CI `rtlprep-rq-signal-context`, vérifier le digest du ZIP
contre GitHub et le SHA-256 du fichier de configuration contre le certificat.
Le fichier voisin `*-audit.json` fournit aussi cette empreinte, sans
constituer à lui seul une racine de confiance.

```sh
python -m rtlprep.signal_context cva6-rv64.json "$SHA256" --name halt_ctrl --detail
python -m rtlprep.signal_context cva6-rv64.json "$SHA256" --kind port --name halt_i --instance cva6.i_frontend
python -m rtlprep.signal_context cva6-rv64.json "$SHA256" --stdio
```

L'outil MCP `rtl_signal_context` et la méthode Python
`SignalContext(path, sha256).query` acceptent les mêmes paramètres.
Nom complet ou dernier segment exact pour le signal. Le filtre instance
désigne l'enfant. Les ports exclus restent consultables par nom de port.
`matched` qualifie l'identité recherchée, même pour un port exclu.
`ambiguous` conserve les candidats. `not_in_view` ne prouve aucune absence.
Suivre `next_offset` jusqu'à la fin. Si `page_status=budget`, un élément
seul dépasse le plafond de 256 Kio en JSON canonique. Revenir au résumé.
Ce plafond ne mesure ni les tokens ni l'enveloppe de transport MCP.

Les ports donnent le raccordement et sa source physique quand disponible.
Les traversées et les chaînes relient les symboles aux sites candidats.
En détail chaque paire [instance, slot] renvoie dans `facts` à l'affectation
de delivery. Les branches et les portées fournissent les conditions if
avec bras yes/no, coordonnées et lignes originales. Les lignes peuvent
inclure du texte hors du prédicat. Les indices de fichiers renvoient à
`files` et `checksums`. Les identifiants internes restent locaux à cet
instantané. `unresolved` signale une portée non résolue, `if_view_only`
reste limité aux if qualifiés. Aucune complétude des conditions case,
des événements, des priorités ni des chemins transitifs revendiquée.

| Configuration | Ports dont exclus | Exclus | Noms complets | Sites distincts | Avec garde if |
|---|---:|---:|---:|---:|---:|
| CV32E40P | 782 | 22 | 528 | 2 310 | 1 293 |
| CVA6 RV64 | 4 108 | 943 | 2 268 | 3 582 | 1 072 |

Le contrôle Python interroge chaque port par instance et chaque nom complet
par pages contre les rapports natifs. Il compare les gardes aux sources
épinglées. Le rejeu de transport porte sur huit demandes MCP et deux CLI.
Ces rapprochements mesurent la conservation des rapports. Seul l'exemple
manuel ci-dessus fournit ici un oracle RTL ciblé indépendant. Pour
commit_stage_i.halt_i aucune lecture qualifiée ne ressort de cette vue.
Il reste à qualifier les transitions, puis à mesurer l'effort de consultation
et les coûts à contenu égal sur des questions indépendantes.
