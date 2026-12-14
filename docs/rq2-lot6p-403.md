# 6P — Transport réversible

Avant mesure, fixer les paires physiques de #402 et conserver les mêmes lignes, adresses et métadonnées des deux côtés. Encoder les fichiers sous forme de couples chemin et empreinte. Pour les opérandes, joindre uniquement les listes dont les frontières sont récupérables par séparation sur espace ASCII. Conserver les listes ambiguës. Comparer les octets JSON canoniques après inversion, refus et pages inclus. Contrôler aussi les pages via le SDK.

L'unité est le contenu JSON structuré, sans enveloppe réseau, description d'outil ou inférence. Publier séparément le coût de la légende, les deux témoins originaux et les deux variantes compactes. Ne jamais déduire d'un gain de transport une amélioration de compréhension.

## Résultats locaux cl100k_base

| Configuration | Paires | Brut initial → compact | Structuré initial → compact | Surcoût compact |
|---|---:|---:|---:|---:|
| CV32E40P | 3800 | 1093882 → 1041989 | 1121550 → 1054711 | +1,22 % |
| CVA6 RV64 | 19644 | 6134395 → 5838046 | 6466241 → 5942628 | +1,79 % |

Légende additionnelle de rtl_native_compact mesurée à 29 tokens hors tableau. Les pages de 64 sites maximum utilisent le même sélecteur que rtl_native_sites. La réversibilité porte sur la réponse #401, sans récupération des commentaires ou espaces perdus en amont. Pour une ligne connue, garder le brut si le seul critère est le coût moyen. Les corps de macros et refus restent exclus du coût apparié.
