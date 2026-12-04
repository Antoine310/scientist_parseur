# Admission d'une seconde écriture après un load

Huit essais sur le cœur épinglé comparent `LW x3,0(x7)` suivi de `ADDI x3,x0,7` ou `ADDI x4,x0,7`. Dans les deux images, le consommateur `ADDI x5,x3,7` lit ensuite `x3` et le store écrit `x5` à `0x44`. Le load lit 19 à `0x40` et répond un ou 32 fronts après le grant. Les autres transactions conservent leur délai. Le banc observe à chaque front les instructions valides en décodage, `load_stall`, la disponibilité WB, les identités de destination et les admissions, puis l'opérande choisi et mémorisé par EX. L'interpréteur RV32I #204 produit respectivement les signatures 14 et 26.

| Destination ADDI | Délai load | Profil | Réponse load | Admission ADDI | Admission consommateur | Fronts de stall du writer | Fronts de stall du consommateur |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| `x3` | 1 | Direct | 16 | 16 | 17 | 1 | 0 |
| `x3` | 32 | Direct | 47 | 47 | 48 | 32 | 0 |
| `x4` | 1 | Direct | 16 | 15 | 16 | 0 | 0 |
| `x4` | 32 | Direct | 47 | 15 | 47 | 0 | 31 |
| `x3` ou `x4` | 1 | Avec attentes | 30 | 31 | 35 | 0 | 0 |
| `x3` ou `x4` | 32 | Avec attentes | 61 | 62 | 63 | 0 | 0 |

Le writer indépendant entre en EX pendant que le load est accepté dans les deux essais directs. Si le load prend 32 fronts, le consommateur RAW attend ensuite 31 fronts avec `load_stall`. À la réponse, EX et WB sont tous deux actifs mais offrent des destinations distinctes. Le consommateur choisit WB, qui fournit 19 alors que le registre présente 0 dans cet essai. Si la destination est `x3`, le writer reste bloqué jusqu'à la réponse et le consommateur choisit EX au front suivant, avec 7 choisi et une lecture brute de 19. Dans les deux profils avec attentes, l'identité de la destination seule ne prédit pas un blocage. Le writer n'est présenté pour admission qu'après la réponse dans ces quatre traces.

Le contrôleur épinglé `d1c86d6c849e0cc4f41899f0db091866a1ed69ff` qualifie le `load_stall` aux lignes 1352–1361. L'instance ID raccorde l'autorisation du writer et son adresse aux lignes 1238–1240 de `cv32e40p_id_stage.sv` (`f323cbe5fdb9b2280be5d7e8a0273f1b4d8a03dd`) et la sélection est détaillée en #223. Le contre-audit reconstruit les fronts de rejet, les admissions et les huit signatures. Ces trajectoires illustrent le hazard WAW et son contraste RAW. La faisabilité globale d'un conflit EX/WB vers le même registre, l'origine de chaque écriture WB intermédiaire et le retrait dans d'autres trajectoires restent ouverts.
