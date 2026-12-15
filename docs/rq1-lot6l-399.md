# Lots 6L à 6O — Provenance et acquisition du contexte

## 6L — Oracle des membres

Figer les 1896 refus RV64 de #395. Sur 1783 visites sans syntaxe attachée,
la borne exclusive de MemberAccess précède souvent une sélection ou un
autre champ. Exiger que le dernier token se termine exactement là, soit
précédé d'un point et porte le nom de l'objet Field effectivement présent
dans le type du récepteur. Contrôler le nom complet dans la déclaration,
et conserver séparément définition et expansion pour les macros. Refuser
les noms partiels, les mauvaises bornes et les changements de population.
Ne déduire aucune valeur ni couverture globale de ces liens nominaux.

Exécuter scripts.check_rq_native_members avec les manifestes, les racines
CV32E40P et CVA6, les rapports #379 et #395 puis une sortie neuve.
rtlprep-rq-native-members conserve les 1896 ordinaux RV64, dont 1773
déclarations physiques directes et 123 avec origine de macro. Les 8368
liens précédents restent distincts. Aucun résidu CV32E40P. Le frontend
fournit les identités de symboles et les origines de macro. Le contrôle
lexical ne valide pas toute l'expansion ni le type du récepteur.

## 6M — Oracle de substitution

Sur les 140 en-têtes #397, #393 donne 278 affectations, toutes refusées
pour bornes non physiques par #391. À partir du texte physique de la
définition (depuis always_ff) et de l'appel, substituer les paramètres
positionnels et les seuls défauts de signal déjà justifiés. Exiger une
égalité token par token avec la syntaxe développée, puis contrôler pour
chaque affectation son ordre et ses deux opérandes autour de <=.
Refuser les directives dans le corps, concaténations de tokens et
substitutions non prises en charge. La séquence reconstruite n'est pas
une plage physique contiguë.

Exécuter scripts.check_rq_native_bodies avec les manifestes, les deux
racines, le parent des rapports #379, #391, #393, #397 et une sortie
neuve. L'archive rtlprep-rq-native-bodies conserve les tokens développés
et les intervalles [début, fin exclue] des affectations. 140/140 corps
RV64 concordent ainsi que 278/278 écritures non bloquantes, hors de
la vue physique stricte. CV32E40P n'a aucun candidat. Le contrat porte
sur la portion depuis always_ff, pas sur les directives précédentes
ni la sémantique du préprocesseur général. Pas de preuve d'exécution.

## 6N — Contrat de récupération

Exposer un instantané autonome par configuration, scellé par SHA-256
externe au lancement. Inventorier tous les accès membres et affectations
par instance et ordinal, refus compris. Conserver les deux opérandes
comme listes de tokens, pas comme expressions réinterprétées. Vérifier
sur stdio MCP officiel la restitution exhaustive par pages, la recherche
unitaire et les refus. Ne permettre aucun chemin de fichier en requête.

Exécuter scripts.check_rq_native_delivery avec les deux racines, le parent
des rapports #379, #391, #395, #399 et #400, puis une sortie neuve. Utiliser
le fichier de rtlprep-rq-native-delivery et le SHA-256 de confiance du
rejeu certifié. Par exemple pour RV64, depuis le dossier extrait :

```sh
python -m rtlprep mcp --native-snapshot cva6-rv64.json 7ddd209a8ba4ed6cbdbd1bef727757002f71b3a12966be49cd095f589ba76ce0
```

rtl_native_sites attend family (assignment ou member_access), offset et
limit (1 à 64), ou instance et slot ensemble. Le serveur isolé ne lit
pas de RTL et ne lance pas d'EDA. La table files résout les coordonnées
[fichier, ligne, colonne]. Les statuts physical et expanded distinguent
les écritures. field et macro_field distinguent les origines de déclaration.
Un résultat vide ne démontre aucune absence dans le matériel.
Réponses structurées bornées à 256 Kio hors enveloppe MCP.

Les 67 pages CV32E40P et 502 pages RV64 restituent respectivement 4211
et 32035 visites, dont 369 et 1849 refus. Les requêtes unitaires de bord,
l'instance inexistante et la limite excessive sont vérifiées séparément.
La restitution intégrale d'un instantané n'établit pas sa complétude
matérielle, ni la capacité d'un agent à découvrir le bon ordinal.

## 6O — Protocole RQ2 fixé avant mesure

Question locale : quels tokens constituent les deux opérandes et le signe
d'une affectation dont l'adresse est déjà connue ? Inclure chaque ordinal
physical de #401, même si plusieurs instances réutilisent les mêmes lignes.
Exclure et dénombrer les expansions et les refus. Ne pas fournir une
recherche gratuite à une seule condition. Prendre comme témoin les lignes
physiques minimales entières de début à fin, indentation et commentaires
inclus, fin LF du dernier segment exclue. Dans la même enveloppe structurée
(instance, ordinal, coordonnées, identités et provenance identiques),
remplacer uniquement lhs, operator et rhs par ces lignes. La provenance du
témoin inclut donc elle aussi l'identité de la paire d'essai.

Compter les octets et tokens de chaque réponse unitaire JSON compacte,
hors transport, avec cl100k_base figé comme convention et sans inférence.
Mesurer séparément le contenu seul, l'effet apparié, les égalités, la
construction de l'instantané depuis les rapports déjà produits, sa taille,
son chargement et les temps de consultation en mémoire. Les mesures de
temps sont descriptives, sans test de supériorité. Ni coût API, ni nombre
de tokens d'un modèle particulier, ni coût total de génération des rapports
amont. Ne pas extrapoler aux questions multi-fichiers ou à la qualité
du raisonnement. Conserver toute régression.

Exécuter scripts.check_rq_native_cost avec les deux racines, le parent
des rapports, js-tiktoken-1.0.21.tgz obtenu par npm pack --ignore-scripts,
et une sortie neuve. Utiliser tiktoken 0.12.0 isolé. Le téléchargement
direct du vocabulaire a été refusé (HTTP 403). La table reconstruite à
partir des données npm sans exécuter de JavaScript possède le SHA-256
officiel 223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7.
Le script vérifie aussi le SHA-512 de l'archive avant lecture.

| Cœur | Paires | Tokens témoin | Tokens structurés | Écart | Moins / égal / plus |
| --- | ---: | ---: | ---: | ---: | ---: |
| CV32E40P | 3800 | 1093882 | 1121550 | +2,53 % | 403 / 53 / 3344 |
| CVA6 RV64 | 19644 | 6134395 | 6466241 | +5,41 % | 959 / 186 / 18499 |

Hors enveloppe, lignes seules et objets JSON des opérandes comptent
respectivement 69786 et 113376 tokens sur CV32E40P, 587972 et 1007093
sur RV64. Les deux exécutions locales ont les mêmes empreintes par paire
et les mêmes totaux. Les durées locales varient, elles sont publiées à
part dans rtlprep-rq-native-cost. Sont exclus 369 refus CV32E40P et
1849 refus plus 278 expansions RV64. Il s'agit de requêtes unitaires
répétées, pas du coût d'une conversation avec mise en cache. Les données
ne justifient pas de promettre une compression. Reste à tester la
recherche de prémisses dispersées à budget égal sur corpus indépendant.
