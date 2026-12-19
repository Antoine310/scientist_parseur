# H19 · Retrouver les conditions des écritures

## Contrat et référence du premier jalon

Le [pilote H18](h18-cva6.md) a mis en évidence une perte entre une
affectation bien localisée et les conditions qui la gouvernent. Conserver
les messages A, B, G et H, les notes et les résultats antérieurs intacts.
Les nouveaux contrôles portent sur les données de développement. Aucune
inférence, aucune consultation de la réserve, aucune sélection par question.

1. Identifier chaque affectation par la configuration, l'empreinte de
   population, l'instance élaborée et l'ordinal du recensement. Partir de
   toutes les affectations physiques du périmètre de G. Isoler les refus et
   les affectations continues, y compris les instances générées. Comparer
   la descente depuis les processus à une remontée indépendante depuis
   chaque écriture. Vérifier type de processus, coordonnées physiques et
   liste ordonnée des branches et des boucles. Conserver les cas sans garde.
2. Restituer les conditions vérifiées avec leurs branches, les alternatives
   de case et les en-têtes de boucle. Mesurer les absences et le coût de
   consultation. Un chemin lexical ne garantit ni activation ni exécution.
3. Déduire une priorité locale pour des processus complets sous hypothèses
   explicites, par construction générique. Vérifier les bornes, le sens de
   parcours et les refus. Vérifier le transfert et des mutants avant de
   proposer des comparaisons de modèles.

## Oracle figé avant le producteur

[Référence syntaxique](../scripts/h19_oracle.py) par remontée des parents
du texte analysé par slang 12.1.0. Les clés des sites et le frontal sont
communs aux deux méthodes. Elles séparent le calcul des chemins, sans
indépendance vis-à-vis d'une erreur commune du frontal ou du corpus.

| Périmètre G | Physiques | Refus | Continues | Processus | then | else | item | défaut | for |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CVA6 RV64, trois instances | 374 | 91 | 135 | 239 | 224 | 54 | 44 | 11 | 56 |
| CV32E40P, cœur élaboré | 3 800 | 369 | 1 042 | 2 758 | 2 583 | 2 341 | 3 424 | 107 | 0 |

La colonne Processus dénombre les écritures procédurales. À droite,
chaque couple écriture / ancêtre compte une fois, même si plusieurs
écritures partagent un ancêtre. Le zéro de CV32E40P concerne les boucles
procédurales des écritures physiques étudiées. Les boucles generate
restent distinctes.

Témoins manuels relevés sur les sources épinglées avant implémentation.

- CVA6 scoreboard S257, branche positive S254 puis boucle S255. Le retour
  de S201 est sous S195, S198, S199 et S200, dans cet ordre.
- CVA6 issue_read_operands O543 et O544, processus combinatoire O536,
  boucle O541 puis condition positive O542.
- CV32E40P LSU L124, premier item de L120, branche positive L122,
  premier item de L123. L194 est dans le else de L185 puis le then de
  L192 sous always_ff. L237 appartient au premier item de L233 puis aux
  deux branches négatives de L235 et L236.

Conserver les témoins d'inversion de polarité, de boucle déplacée, de
numéro d'item et d'instance. Rejeter les identités incohérentes et
signaler les formes non qualifiées. Aucune promotion vers le graphe
historique ni modification de l'oracle des questions.
