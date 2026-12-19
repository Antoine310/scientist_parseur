# Lot 2 après H17 · Traçabilité des affectations

## Contrat et témoins avant rejeu

Geler les trois propriétaires H14 sur CVA6 RV64 cv64a6_imafdc_sv39.
La référence est l'ensemble des nœuds assignment de ces instances dans
le recensement natif, y compris les expressions des connexions côté parent.
Le [constat #545](apres-h17-affectations.md) prédit respectivement
42, 108 et 315 sites dans I, S et O. Exiger une partition exacte et
contrôler l'identité par configuration, population, instance et ordinal.
Une ligne, un nom de signal ou un total identique ne suffit pas.

Témoins de lecture indépendants du rendu, choisis sur les sources épinglées.

- O543 et O544 écrivent des éléments indexés. Le premier lit fwd_i à droite.
  Le second lit fwd_i dans l'indice à gauche et écrit une constante.
  Le contrat des chaînes ne suit que les lectures de droite et les cibles
  nommées entières. Attendre la donnée dans FACT et la validité hors FACT.
- En S174, conserver +=. En O272, O468, O469 et O470, conserver les
  parenthèses écrites et vérifier l'origine élaborée séparément.
  Un reçu lexical #412 ne lève pas un refus #401.
- Une sortie reliée à un signal parent reçoit un adaptateur syntaxiquement
  vide dans l'AST. Chercher son port par instance et ordinal de connexion,
  puis vérifier le périmètre du parent dans les tables.

Contre-épreuves obligatoires sur la jointure, la polarité lecture/écriture,
les homonymes, les doublons, les refus et les messages modifiés. Les nombres
374, 138, 236 et 91 sont des contrôles de régression, jamais des règles
de sélection. Ne lire ni les réponses ni le barème pour construire la trace.

## Premier écart observé

**Les 236 affectations manquantes sont déjà absentes de la vue de signal
avant la compression.** Les 374 sites physiques figurent tous dans les
chaînes locales. La jointure avec les extrémités des ports directs en
référence 138 (36,90 %). L'ensemble de ces 138 sites et leurs champs
sont conservés dans H14, les tables H15 et chacun des douze messages F.
Les 236 autres (63,10 %) couvrent 215 lignes distinctes. La comparaison
porte sur les nœuds élaborés de trois instances, sans estimation du
pourcentage d'information du processeur.

| Instance | Nœuds | Physiques | FACT transmis | Hors liaisons directes | Adaptateurs refusés | Corps refusés |
|---|---:|---:|---:|---:|---:|---:|
| I · issue_stage | 42 | 2 | 2 | 0 | 40 | 0 |
| S · scoreboard | 108 | 97 | 39 | 58 | 10 | 1 |
| O · issue_read_operands | 315 | 275 | 97 | 178 | 36 | 4 |
| Total | 465 | 374 | 138 | 236 | 86 | 5 |

Aucune omission inexpliquée détectée entre ces étapes sous les règles
de sélection actuelles. La référence partage le frontal Slang avec le
moteur. Elle ne mesure pas ses propres omissions. Une ligne peut porter
plusieurs occurrences. Les 167 références vers ces 138 faits dans le
contexte complet (123 lectures, 44 écritures) ne sont pas des affectations
supplémentaires.

### Pourquoi certaines écritures restent invisibles

La chaîne associe un ordinal de déclaration à une cible nommée entière
et suit des lectures de symboles locaux dans le membre droit. Elle ne
compte pas les lectures dans les indices du membre gauche. Une écriture
n'est retenue comme fait que si sa cible correspond à une extrémité
productrice ou une de ses lectures à une extrémité consommatrice.
Sur les 236 sites sans correspondance, les combinaisons sont les suivantes.

| Cible entière identifiée | Lecture locale à droite | S | O | Total |
|---|---|---:|---:|---:|
| Non | Non | 14 | 76 | 90 |
| Non | Oui | 34 | 33 | 67 |
| Oui | Non | 5 | 48 | 53 |
| Oui | Oui | 5 | 21 | 26 |

Les 90 premiers n'ont aucune clé candidate pour cette jointure. Les 146
autres ont des clés, sans correspondance dans le rôle attendu. Les cibles
se répartissent entre 94 sélections d'élément, 63 accès membre et 79 noms
simples. Une amélioration limitée aux sélections laisserait donc des lacunes.

[O543 et O544 dans le RTL officiel](https://github.com/openhwgroup/cva6/blob/742dc82a0c706e0a3bfb98b709fd3ee06d50d12a/core/issue_read_operands.sv#L543-L544)
illustrent ce biais. Le site 826 est référencé en lecture par la connexion
1890. Le site 834, qui écrit le bit de validité, n'a aucune clé candidate.
La présence de la donnée dans le message ne garantit pas celle de la
condition de validité.

### Les 91 refus restent des refus

- **86 adaptateurs** vérifiés à la racine d'une connexion Out, sans syntaxe
  propre et avec opérande droit EmptyArgument. La connexion correspondante
  reste visible sous PORT dans 46 cas. Les 40 autres appartiennent au parent
  cva6 hors des trois fichiers. La propriété du port explique cette différence.
  Ces 86 nœuds ne sont pas des instructions à recopier dans le corps du module.
- **5 écritures du corps** ont chacune un [reçu lexical exact #412](rq1-lot6y-412.md).
  S174 (358) est un +=. En O272, O468, O469 et O470 (239, 602, 609, 616),
  le membre droit élaboré commence une colonne après la parenthèse ouvrante
  écrite. Ces textes sont récupérables pour un complément sourcé. Leur rôle
  et leur valeur ne sont pas qualifiés par ce seul contrôle.

### Les 138 faits restent partiels

Tous portent des gardes limitées aux if. 88 sans reçu de processus,
37 avec always_comb et 13 écritures NBA sous condition d'atteinte.
Parmi ces 13, douze ont des chemins locaux et une décision reste refusée.
Les décisions ne rajoutent pas de sites d'écriture hors FACT. Les ports
retenus renvoient aussi à 39 sites distincts hors des trois instances,
sans définition locale. Ces références externes sont recensées séparément.
La présence des champs ne valide ni leur sémantique ni l'exécution.

[H16](h16-cva6.md) reste à 2/12 réponses complètes et citées avec F.
Le contrôle ne démontre pas que les 236 absences expliquent ces résultats.
Au lot 3, tester un complément sourcé à fichiers constants, sans sélection
par corrigé. Contrôler séparément les cinq refus du corps, les connexions
externes, les doublons et les hypothèses manquantes avant de chiffrer le coût.

## Reproduction

Base [#546](https://github.com/Antoine310/scientist_parseur/pull/546),
[archives CI](https://github.com/Antoine310/scientist_parseur/actions/runs/50411607396).
R désigne le [checkout CVA6 épinglé avec dépendances](rq1-lot5-379.md),
P le répertoire reports du [workflow CVA6](../.github/workflows/cva6-compressed-decoder.yml)
jusqu'à rq-native-written. Extraire chaque archive rtlprep-rq-* dans
P/rq-* en gardant cva6-rv64.json. Les huit suffixes sont native-census,
native-delivery, native-ports, native-chains, native-crossings,
native-adapters, native-written et nba-decisions.

Le [contrôle](../scripts/lot2_trace.py) fige sept fichiers octet par octet
et le recensement canonique hors source_fingerprint, qui dépend des chemins
absolus. La [réélaboration](../scripts/lot2_native.py) vérifie séparément cette
empreinte locale, l'intégralité des champs portables et les tokens. Elle
utilise pyslang 12.1.0 et nanobind-backend 1.0.0. Le parcours des déclarations
et la jointure inverse utilisent les identités natives. Les extrémités
des ports proviennent du rapport de connexions, sans nouvel oracle de câblage.

```sh
timeout 90 python -m scripts.lot2_trace "$P" "$R" > /tmp/trace-h16.json
sha256sum /tmp/trace-h16.json
python -m pytest -q tests/test_lot2_trace.py tests/test_lot1_overlap.py tests/test_h{14,15,16}.py
```

SHA-256 public avec saut de ligne final
`9df4be75f452112c432884479060f30f063cae60c61a082495c4dd5c0b9b2c63`.
Chaque ligne logique de rows donne instance, slot, origine, rôle, statut
de livraison, observation native et étape. Les champs links conservent
l'instance et l'ordinal de connexion ainsi que le rôle. Les indices de
fichier renvoient à files. Les empreintes des douze entrées figurent dans
messages. La sortie complète est régénérable hors ligne.

Le rejeu public compare les messages au plan H15. Localement, le paramètre
facultatif `--private CHEMIN` a aussi permis la comparaison exacte avec les
douze entrées des registres H16 ouverts en lecture seule. Seul requests_checked
change entre les deux traces. Aucune réponse lue pour la sélection, aucun
envoi au modèle, aucune nouvelle simulation ou preuve formelle.
