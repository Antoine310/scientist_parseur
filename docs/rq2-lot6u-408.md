# 6U — Premiers chemins entre instances

Contrat fixé avant mesure. Conserver les 782 et 4108 connexions du recensement. Revisiter les 760 et 3165 liaisons directes intégrales sans conversion. Pour chaque port, identifier par objet élaboré les deux déclarations internes aux instances, puis orienter le lien selon In ou Out. Refuser les expressions internes complexes. Joindre toutes les écritures de cible entière en amont et toutes les références de droite en aval de #405. Compter une paire par port et par couple de sites. Des extrémités manquantes ne démontrent aucune absence de pilote.

Oracle. Une entrée et une sortie traversées entre trois écritures doivent rendre deux paires dans des directions opposées. Une sélection parentale reste exclue. Deux producteurs sur une entrée doivent tous deux persister. Aucune priorité ou influence fonctionnelle déduite, aucun passage implicite entre cycles.

## Résultats locaux

| Configuration | Exclus | Sans extrémité #405 | Écriture seule | Lecture seule | Deux extrémités | Paires |
|---|---:|---:|---:|---:|---:|---:|
| CV32E40P | 22 | 220 | 252 | 180 | 108 | 1583 |
| CVA6 RV64 | 943 | 1334 | 469 | 872 | 490 | 1231 |

Les 3925 ports directs ont deux déclarations identifiées. Les colonnes d'extrémités indiquent uniquement la disponibilité de sites #405 sur ces déclarations. Le rapport native_port_crossings_v1 conserve par connexion les ordres des déclarations et les listes de sites à croiser. Le même site peut participer à plusieurs paires. Les sélections, adaptateurs non directs et autres refus historiques sont exclus avec leur motif. Les chaînes multiports et les priorités d'écriture restent ouvertes.
