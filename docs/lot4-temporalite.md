# Lot 4 après H17 · Conditions d'écriture et temps local

## Contrat et oracles préalables

Base [#548](https://github.com/Antoine310/scientist_parseur/pull/548).
Conserver G, ses périmètres, refus et dénominateurs. Construire une annexe
temporelle séparée H, sans utiliser les questions, notes ou réponses pour
la sélectionner. Deux témoins de développement, pas de mesure sur corpus
réservé. Les relations à vérifier sont fixées avant comparaison.

- [CVA6 O536–547](https://github.com/openhwgroup/cva6/blob/742dc82a0c706e0a3bfb98b709fd3ee06d50d12a/core/issue_read_operands.sv#L536-L547).
  Lire la paire O543–544 avec ses valeurs par défaut O538–539. Pour chaque
  entrée, prendre le plus grand indice de port valide sans exception dont
  l'identifiant correspond. En l'absence de gagnant, conserver la donnée
  du scoreboard et masquer sa validité par son exception. Un retour avec
  exception ne doit pas annuler un retour admissible de rang inférieur.
  Oracle indépendant par multiplexage descendant. Mutant qui inverse
  la priorité. Huit entrées, cinq ports, donnée 64 bits, index trois bits,
  contrôle binaire. Les collisions ne sont pas présumées atteignables.
- [CV32E40P](lot3-hybride.md). Partir des quinze écritures de DECISION
  absentes de FACT, puis inclure toutes les alternatives de leurs treize
  cibles et les six blocs always_ff entiers. Référence indépendante écrite
  à partir des sources, avant compilation des chemins. Contrôler le reset
  actif bas, les non-écritures locales, les masques, la tranche 31:16,
  la priorité de update_state sur la sauvegarde de l'adresse de boucle
  et la lecture de l'ancien data_we_q par le second processus LSU.
  Mutant qui lit la valeur entrante à la place. Refuser les conflits entre
  processus pour une même cible, les routes ambiguës et les types incompatibles.

Deux environnements réduits. Extraire uniquement les blocs authentifiés,
sans éditer les sources. Contrôler les entrées et valeurs antérieures
binaires sans supposer la faisabilité des chemins dans le processeur.
Séparer simulation événementielle, preuve des relations projetées, temps
de construction et coût d'entrée estimé. Aucune inférence.

## Résultat pour la représentation

La vue H prolonge exactement G par une annexe, sans nouvelle sélection
d'extraits. Le [moteur](../rtlprep/temporal_contracts.py) vérifie une forme
bornée de mise à jour indexée et des partitions de chemins d'écritures non
bloquantes (NBA). Le [pilote](../scripts/lot4_temporal.py) impose le profil,
réélabore les deux configurations et recoupe les bornes, symboles, largeurs
et processus avec les reçus natifs. Les conditions sont liées aux ordinaux
de la même population. Le JSON garde les emplacements et les chemins,
le texte en donne une lecture compacte. Les verdicts du
[banc local](../scripts/lot4_check.py) restent dans un reçu séparé qui
référence les SHA-256 des deux contrats. Produire H ne vaut pas exécuter
ces validations.

### CVA6 RV64

Dans issue_read_operands, processus 792, la valeur et sa validité forment
une paire. Sur huit entrées de 64 bits, les écritures bloquantes 797 et
802 initialisent chaque paire depuis le scoreboard, avec invalidation en
cas d'exception. Les sites 826 (O543) et 834 (O544) la remplacent ensemble.
Pour une entrée k, le dernier port admissible dans la boucle ascendante
gagne, donc le plus grand indice de 0 à 4 satisfaisant simultanément valid,
absence de ex_valid et trans_id de trois bits égal à k. Un retour ultérieur
en exception ne remplace rien. Aucun front d'horloge dans ce calcul.
Le modèle ne dit pas si deux retours concurrents sont réellement possibles
dans le processeur, ni si l'opérande sera ensuite consommé.

Le moteur exige le bloc complet, les deux boucles, l'ordre, les mêmes
destinations, le même indice et la garde entière. Les bornes proviennent
de Slang, le style de boucle et les champs acceptés restent spécialisés.
Une écriture additionnelle, une autre garde ou une autre forme d'indexation
interrompt ce contrat.

### CV32E40P

Les 15 sites de DECISION hors FACT du lot 3 servent de départ. Le pilote
reprend les six corps entiers, recalcule les chemins par le
[parseur NBA](../rtlprep/nba_decisions.py), et exige l'identité avec les
décisions publiées. Les 13 registres totalisent 128 bits, 28 sites et
39 chemins projetés, dont 11 sans écriture locale. Les issues abstraites
des tests forment une partition disjointe. La faisabilité globale de chaque
chemin reste inconnue.

| Fichier RTL et lignes | Cibles | Ordinaux supplémentaires | Vérification locale |
|---|---:|---|---|
| cv32e40p_ex_stage.sv 452–469 | 2 | 335, 336, 347 | Validation EX avant vidage, adresse écrite sous autorisation sans erreur |
| cv32e40p_controller.sv 1433–1463 | 2 | 1235, 1237 | jump_done_q et data_err_q |
| cv32e40p_int_controller.sv 59–67 | 2 | 38, 39 | Masque IRQ 0xffff0888 et bit sécurisé |
| cv32e40p_aligner.sv 66–89 | 2 | 51, 52 | Tranche 31:16, update_state empêche l'écriture de hwlp_addr_q |
| cv32e40p_load_store_unit.sv 184–200 | 4 | 192, 194, 195, 197 | Chargement sous ctrl_update |
| cv32e40p_load_store_unit.sv 299–313 | 1 | 410, 421 | Réponse mémoire, ancienne direction et sélection des données |

Chaque bloc est sensible au front montant de clk ou descendant de rst_n.
Le reset actif bas impose zéro aux treize cibles. Au même front local,
le [test LSU de la ligne 303](https://github.com/openhwfoundation/cv32e40p/blob/b353438ff469c030c89f6804f3b24a2852880e8b/rtl/cv32e40p_load_store_unit.sv#L299-L313)
du processus 404 lit **l'ancien data_we_q** du processus 186. Dans le banc,
une réponse de lecture et la prise en compte d'un store au même front
permettent simultanément rdata_q = 0xcafe1234 et data_we_q = 1 après les
NBA. Dans la situation inverse, la nouvelle donnée 0x12345678 n'est pas
capturée. La conservation locale suppose ici une bascule isolée sans autre
pilote. Le moteur rejette les doubles écrivains de la sélection, sans
certifier l'absence de pilotes étrangers dans tout le design.

## Observations, preuves et contre-exemples

- **CVA6.** Verilator 5.040, 8 192 vecteurs, toutes les combinaisons
  valid/ex_valid des cinq ports visant chacune des huit entrées. Yosys SAT
  avec frontend slang vérifie les huit sorties données et validités pour
  les 873 bits d'entrée binaires libres du bloc projeté, y compris les
  destinations distinctes. Les structures réduites gardent les champs
  lus. L'[oracle](../scripts/lot4_oracles.py) donne directement priorité
  au plus grand indice. Le mutant inverse cet ordre. Exemple de témoin SAT,
  ports 0 et 4 admissibles à l'entrée 5 avec respectivement les données
  0x0a76384e45d8be2d et 0x0a76385e45d8be2d. Le port 4 doit gagner.
- **CV32E40P.** Icarus Verilog 14.0, 4 100 fronts montants comparés
  après stabilisation et deux assertions asynchrones du reset. Yosys SAT
  vérifie un pas binaire sur les six blocs extraits, face aux équations
  de référence écrites indépendamment et aux expressions compilées depuis
  les chemins. État antérieur libre, reset échantillonné libre au premier
  pas, désactivé au second pour observer le résultat. Après async2sync,
  sat -seq 2 avec preuve au second pas ne vérifie pas les instants
  intermédiaires du reset. Le mutant qui substitue la nouvelle valeur de
  data_we_q à l'ancienne donne un contre-exemple.
- Les sources officielles restent inchangées. Les entrées amont sont
  libres, les sorties annexes sans influence sur les cibles sont isolées.
  L'horloge commune du banc sert à juxtaposer les relations locales.
  Aucun synchronisme intermodule, effet de gating, X/Z, priorité entre
  processus concurrents ou propriété globale du CPU n'en découle.

### Coût local, cl100k_base

| Comparaison | RTL numéroté | Sans numéros | G | H | Supplément H |
|---|---:|---:|---:|---:|---:|
| CVA6, corps | 23 828 | 21 788 | 22 018 | 22 242 | 224 |
| CVA6, 12 entrées H13 | 289 440 | 264 960 | 267 720 | 270 408 | 2 688 |
| CV32E40P, corps entier | 197 206 | 174 408 | 231 828 | 232 722 | 894 |

H augmente G de 1,00 % sur les douze entrées et de 0,39 % sur le corps
CV32E40P. Face au RTL numéroté, −6,58 % et +18,01 %. Face au témoin sans
numéros, +2,06 % et +33,44 %. Même limite de citation que dans le lot 3.
Le coût compte le texte complet transmis en hypothèse, sans le JSON
d'audit, les outils, l'élaboration ni les preuves. Aucun envoi, aucune
mesure de sortie, de latence fournisseur ou de qualité de réponse.

## Rejeu et limites d'audit

Reprendre P, R, C et K du [lot 3](lot3-hybride.md#contre-audit-et-rejeu)
avec les cinq [archives de la #548](https://github.com/Antoine310/scientist_parseur/actions/runs/50420808215).
Utiliser l'environnement épinglé, dont pyslang 12.1.0, Yosys 0.71+50
(583f380c6) et OSS CAD Suite 2026-11-18.

```bash
OUT=$(mktemp -d)
timeout 90 python -m scripts.lot4_temporal "$P" "$R" "$K" cva6-rv64 "$OUT/cva" > "$OUT/cva.json"
timeout 90 python -m scripts.lot4_temporal "$P" "$C" "$K" cv32e40p "$OUT/cv32" > "$OUT/cv32.json"
timeout 520 python -m scripts.lot4_check "$P" "$C" "$R" "$OUT/check"
sha256sum "$OUT"/*/H.txt "$OUT"/*/contract.json "$OUT/check/evidence.json"
python -m pytest -q tests/test_lot4_temporal.py tests/test_nba_decisions.py tests/test_lot3_hybrid.py
```

| Fichier | SHA-256 |
|---|---|
| cva/H.txt | `692afa233e5bddf46a79e1103cf20f8a6f847bd96223db3fc505d4929ac4c626` |
| cva/contract.json | `3f431a6dda24030e9fb0aa5952060f0bacc3212e4372f0454602e5aee63c1464` |
| cv32/H.txt | `ddf3d081cb23de3799c3e0b9a0a3714695650ab041ed2b77bd54771bcbdf4fbd` |
| cv32/contract.json | `44673a4ab262ad99ecb92a0fe023afc6424e3ccd6f4737926f38d0c360c7bacb` |
| check/evidence.json | `bb9af2e926d81b3b86785811d0a5169acd9f8396bec89039b117c4254ea6c342` |

Écarts résolus lors de la mise au point. Une commande Yosys mal séparée
n'a pas lancé la première preuve. Le premier oracle CVA6 consommait son
itérateur avant la construction du multiplexeur de données. Le solveur a
réfuté cette version. Après correction, un test exige les cinq termes et
leur ordre dans les deux sens. La lecture initiale du sens des tableaux
et des noms de champs Slang a échoué. Les contrôles utilisent désormais
les bornes et symboles natifs. Aucun oracle historique remplacé.

**Suite au lot 5.** Tester la recherche hiérarchique face aux témoins
lexical et syntaxique, les renommages et les effets après le récepteur.
Garder les 39 références externes de H16 comme cas de contrôle, en
distinguant un lien retrouvé d'une influence qualifiée.
