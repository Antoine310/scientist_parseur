# Transfert des chemins locaux après #317

Base 4e18ffe40684591150c115aca94c089c7108e905. Axes A/B/C/D/F/G/H/K.
Budget de l'inventaire v1, mêmes 50 jobs. OpenTitan fc1fb41c808f8d22a992c6e6240264126e4af788,
profils par défaut et SYNTHESIS de #296. Les deux IP sont désormais exposées
au développement. Ne plus les présenter comme tâches inédites pour ce modèle.
Les pilotes acquis restent inchangés.

1. Inventaire de référence des always_ff et écritures NBA par identité
   élaborée avant tout rapprochement avec le graphe. Dans prim_count,
   prim_flop:15 apparaît deux fois avec lignes 17,19 et prim_count:151 une
   fois avec lignes 153,155. Dans prim_packer, trois processus aux lignes
   89 (91,93,95), 213 (215,216,218,219,221,222), 234 (236,238).
   Attendre respectivement 3 et 4 cibles. Conserver le premier refus global
   du modèle #314 et les écarts locaux. Une cible vectorielle ou énumérée
   reste hors contrat. Refuser toute perte, addition ou duplication de site.
2. PR65-PATH-01. Isoler seulement les writers scalaires dont la provenance
   est complète. err_q sur prim_count est attendu seul. Une écriture rivale
   ou une cible ambiguë doit empêcher cette admission. Couper à err_d,
   sans prétendre reconstruire son calcul.
3. Gardes. Sur une fixture à deux processus indépendants, tester les 32
   combinaisons de q, a, b, c et d pour la loi q' = d si (a && !b) || c,
   sinon maintien. Refuser une expression inconnue et détecter une inversion.
4. PR31-EVENT-01. Sur prim_count, reset bas force zéro, sinon front montant
   copie err_d, sinon maintien. Tester les quatre couples (q,err_d) pour
   chaque transition isolée et refuser les changements simultanés.
   Confronter au RTL épinglé, en distinguant états atteints et hypothétiques.
5. MCP en lecture seule. Lier chaque résultat à sa configuration, source,
   domaine et limites. Refuser profil incompatible et reçu altéré.
   Aucun gain LLM déduit. Les dettes historiques restent ouvertes.

### Oracle de simulation du reset

16 trajectoires, toutes les paires (valeur chargée, pas) de deux bits.
Huit transitions par trajectoire. Désassertion, chargement, descente,
incrément saturé, assertion asynchrone horloge haute, descente,
montée sous reset, descente. Compteur attendu après incrément
min(3, valeur + pas). Relever err_d avant front et err_o stabilisé.
Sans injection de faute, une trace constamment nulle ne différencie
pas la copie d'une constante. La table de frontière reste distincte.

## Reproduction et consultation en lecture seule

Depuis la racine, utiliser OpenTitan épinglé, Slang 12.1, Verilator
5.040 et le SDK MCP 2.3.0 du dépôt. Choisir une sortie R neuve.

```bash
python -m scripts.check_process_census "$OT" "$R/census"
python -m scripts.check_local_writers "$R/census" "$R/writers"
python -m scripts.check_compound_guards "$R/guards"
python -m scripts.check_count_edges "$OT" "$R/census" "$R/edges"
python -m scripts.check_process_mcp "$R/census" "$R/writers" "$R/edges" "$R/mcp"
python -m rtlprep mcp --process-snapshot "$R/mcp/processes.json" "$SHA256"
```

SHA256 est l'empreinte obtenue d'une source de confiance pour le fichier
processes.json, distincte de celle du ZIP. L'opérateur choisit cet artefact.
L'outil rtl_process_receipt demande configuration_id et target exacts.
Il ne peut ouvrir un nouveau fichier. Une requête inconnue donne une erreur,
sans conclusion sur l'existence de la cible. Le serveur vérifie l'intégrité
du fichier sélectionné, sans authentifier son producteur ni rejouer l'EDA.
Les sept réponses concernent les IP réelles. Le test de garde composé
reste une expérience séparée.

## Revue A–K

| Axe | Bilan et limites |
| --- | --- |
| A | Contrôle d'identité et mutants de population. Les symboles de cible non résolus bloquent l'isolation. |
| B | Refus global conservé. Un scalaire isolé sur sept cibles, six refus de type. |
| C | Reçus par configuration, cible et occurrence sérialisée avec ancrage source. |
| D | Gardes binaires sur fixture et événements isolés sur IP. PR65-PATH-01 et PR31-EVENT-01 restent ouvertes. |
| E | Aucun nouveau résultat CPU, limites ISA et RVFI inchangées. |
| F | 32 vecteurs de garde et 128 phases nominales. Pas de nouvelle preuve formelle. |
| G | Deux IP OpenTitan sur une même révision, aucune extrapolation à un autre CPU. |
| H | Sept réponses en lecture seule, y compris les refus. Les clients doivent connaître les identifiants. |
| I | Aucun essai LLM. Conserver les pilotes de #296, réserver de nouvelles tâches indépendantes. |
| J | Aucune faute injectée dans le RTL, aucune conclusion de sécurité. |
| K | Rejeu scripté et archives séparées. CI et certifications sur les PR respectives. |

Le modèle de #319 recense les affectations et les adaptateurs de sortie
sérialisés. Les écrivains externes, mécanismes de force et alias non
modélisés restent hors contrat. Les 32 cas de frontière de #321 ne sont
pas des états déclarés atteignables. Aux captures nominales, err_d vaut
toujours zéro. La copie et la constante zéro restent indiscernables.

Après revue de la pile, proposer trois suites. D'abord traiter le type
vectoriel de prim_flop avec un oracle par bit et ResetValue résolu. Puis
étendre le recensement des pilotes aux sous-plages qui se recouvrent.
Enfin confronter les transitions sur une autre architecture épinglée et
geler des questions réellement inédites pour la comparaison des agents.
Aucune clôture de dette historique ni promotion vers le graphe global.
