# 7J — Comparaison exploratoire A, N et P

## Protocole figé avant génération

Base #426 dfc7605. Pilote public de développement, quatre variantes
corrélées et quatre questions par variante. [Paquets 7I](rq3-grammar-compact.md)
inchangés. N ajoute les numéros au RTL brut A. P ajoute à N deux chemins
structurels exprimés en lignes. Ni consultation interactive ni réserve 7E.

- Reprendre les 16 réponses A de [7G](rq3-local.md) après contrôle des
  requêtes, de la calibration, des empreintes et du profil. A est un témoin
  historique connu. Les temps ne seront pas interprétés causalement.
- 32 générations locales au maximum, sans dépense API. Ordre des variantes
  w4-0, w4-1, w8-0, w8-1 puis questions A à D. N avant P si la somme
  des indices de variante et question à partir de zéro est paire, sinon P
  avant N. Serveur neuf par essai, mêmes restrictions et limites que 7G.
  Qwen2.5-Coder-3B-Instruct Q4_K_M, llama.cpp b13072, CPU deux threads,
  graine 250, température 0, contexte 8 192, entrée 6 000, sortie 192,
  délai de génération 120 s. Aucun renvoi de requête incertaine.
- Critère principal inchangé 7D, valeur, justification et citations exactes
  ensemble sur 16 essais prévus par bras. Contrastes appariés N contre A
  et P contre N. Conserver les troncatures dans les dénominateurs sans
  noter le préfixe. Publier les composantes, abstentions, lignes inexistantes,
  coûts d'entrée et sortie et temps du serveur. Aucun ajustement du
  correcteur selon les réponses.
- Paquets adaptés après examen de 7G. Aucun test de supériorité ni
  extrapolation à un autre modèle ou processeur. La longueur varie avec
  le contenu et la génération contrainte reste celle de 7G. Dette de
  contrôle des identifiants remappés à faits constants.

## Résultats après gel f92cf6a et lanceur 75449e9

[32 reçus publiés](https://github.com/Antoine310/scientist_parseur/pull/427#issuecomment-7767470690).
Qualification 7G réutilisée après contrôle de la calibration, du profil,
des paquets et des 16 réponses historiques. Aucun réessai, aucune
troncature ni erreur de transport. Les succès sont rapportés sur 16,
même en cas de réponse invalide.

| Condition | Évaluables | Valeur | Justification | Citations | Conjoint | Abstentions attendues réussies |
|---|---:|---:|---:|---:|---:|---:|
| A historique | 16 | 4 | 8 | 0 | 0 | 0/4 |
| N numéros | 8 | 4 | 8 | 0 | 0 | 0/4 |
| P numéros et chemins | 16 | 4 | 8 | 0 | 0 | 0/4 |

Les quatre mêmes questions de maintien connu réussissent en valeur
dans chaque bras. Les contrastes A/N et N/P donnent chacun quatre
succès communs, zéro gain exclusif et zéro perte exclusive en valeur.
Aucun succès conjoint. Les douze cas avec historique inconnu associent
la cause unknown_history à la valeur 2. Les erreurs ne disparaissent
donc pas avec les références physiques.

Les huit sorties N de chargement simple ou simultané recopient 1 à 14
dans citations et dans load_trace. La sonde native de 7I accepte les
32 sorties N/P au niveau caractère. La grammaire autorise une liste
d'entiers de longueur variable alors que le correcteur 7D impose trois
valeurs ou null. Les huit refus invalid_schema sont conservés sans
notation partielle. En P les huit cas deviennent évaluables et les huit
valeurs restent fausses. Aucune ligne hors fichier parmi les 40 réponses
évaluables. En P, 10/16 listes incluent toutes les lignes requises avec
des lignes superflues. Aucune citation strictement exacte.

| Condition | Tokens entrée | Sortie | Médiane génération (s) | Cumul génération (s) |
|---|---:|---:|---:|---:|
| A historique | 11 780 | 843 | 18,96 | 302,90 |
| N | 12 308 | 1 712 | 27,00 | 433,47 |
| P | 12 836 | 1 224 | 24,79 | 401,22 |

Chaque étape ajoute 528 tokens d'entrée au total. P utilise 488 tokens
de sortie de moins que N. Les deux nouveaux bras totalisent 28 080
tokens. Ces chiffres excluent construction, contrôle, démarrage et
tokenisation préalable. Aucun gain d'exactitude établi. Étudier ensuite
l'écart entre grammaire et contrat, avec des témoins à faits constants
et un nouveau protocole distinct si les contraintes changent. Préserver
les erreurs observées et la comparaison aux modèles plus capables.

## Relecture sans modèle

Depuis la racine du dépôt, OLD pointe vers le paquet 7G vérifié et NEW
vers le paquet 7J décompressé. Le script réutilise le correcteur 7D
sans renommer les conditions historiques. Le recomptage fourni dans
le paquet reconstruit les lignes et les valeurs depuis le RTL et les
observations Verilator, vérifie les reçus et conserve les refus.

```sh
(cd "$NEW" && sha256sum -c SHA256SUMS)
python -m scripts.audit_rq3_numbered "$OLD/run" "$OLD/conditions" "$OLD/oracle" "$NEW/run" > /tmp/rtlprep-7j.json
cmp /tmp/rtlprep-7j.json "$NEW/scores.json"
python "$NEW/recount.py" "$OLD/oracle" "$OLD/conditions" "$OLD"
```

Le lanceur scripts.run_rq3_numbered prend dans l'ordre poids, archive
b13072, dossier run de 7G, conditions publiques et sortie. Toute nouvelle
campagne doit être distinguée de la présente. Sur le même dossier la
reprise exige un préfixe complet et vérifié. Toute demande sans reçu
bloque la reprise automatique.
