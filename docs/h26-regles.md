# H26 · Des refus aux règles locales

Base [#573 certifiée](https://github.com/Antoine310/scientist_parseur/pull/573#issuecomment-7877567349)
à `720f0fe989aca4ebdd1590a8ab658e93def69274`. Après la vérification des
[contextes livrés](h25-livraison.md), revenir au compilateur de
[H20](h20-processus.md). Une syntaxe consultable reste distincte d’une
règle qualifiée. Préserver les 405 refus historiques H21, les sites H22
à H25, les mesures négatives et les dettes antérieures.

## Contrat préalable

- **A.** Retrouver les 71 et 66 premiers refus dans le transfert CVA6
  RV64, sur 401 instances, 1 113 processus dont 348 always_comb. Contrôler
  l’ensemble des clés et les sorties de #559. Établir le site exact de
  la première conditionnelle ou sélection en cause. Distinguer constante,
  paramètre d’élaboration, itérateur et adresse variable. Confronter
  l’instrumentation du compilateur à un témoin indépendant par ligne et
  expression. Compter aussi les sources distinctes et les répétitions.
- **B.** Étendre la grammaire sur les formes constatées. Contrôler les
  branches, les domaines finis, les limites de largeur et les priorités.
  Pour toute nouvelle compilation sur les périmètres examinés, séparer
  candidature et qualification. Réconcilier aussi les cas dont seul le
  premier obstacle a changé.
- **C.** Étudier la composition temporelle sur les lectures de tableau,
  en distinguant valeur combinatoire, écriture au front, état antérieur
  et priorité. Figer les hypothèses, les témoins et les refus avant
  admission. Ne jamais transformer un accès potentiel en accès exécuté.

Reprendre aussi les 14 processus combinatoires de développement CVA6 et
les 66 du CV32E40P. Le transfert observé devient un corpus de développement
pour ces extensions. Ne pas revendiquer une généralisation aveugle.
Les occurrences d’un même bloc instancié plusieurs fois ne sont pas
indépendantes. Rejeter toute modification du bilan historique, tout
changement de configuration ou disparition de clé. Conserver séparément
les 96 et 765 processus hors du compilateur combinatoire.

Les validations sur données binaires isolées n’établissent ni la
sémantique complète X/Z, ni l’atteignabilité, ni la correction globale
du processeur. Prévoir des mutants et des contrôles négatifs. Aucun
changement du RTL, des 50 jobs, du MCP historique ou des dénominateurs.
Aucune inférence LLM. Conserver H27, H28 et O9 pour la suite.

## A · Témoin préalable des obstacles

Contrat cbde0e2. À partir des clés H21 et des fichiers RTL épinglés,
[scripts.h26_reference](../scripts/h26_reference.py) fixe 20 sites de
processus et la position exacte du point d’interrogation ou du sélecteur
attendu. Choix manuel effectué après connaissance du classement H20 et
avant instrumentation. La source est commune. Les colonnes sont calculées
sur les octets et les attentes distinguent le fichier, l’instance et le slot.

| Premier refus | Attente | Visites |
|---|---|---:|
| Conditionnelle | Paramètre de configuration | 63 |
| Conditionnelle | Signal | 8 |
| Domaine d’indice | Littéral | 42 |
| Domaine d’indice | Paramètre issu de generate | 24 |

Empreinte des 137 attentes
`40ca4c4f93db29f2da00610906e7a4b89cedc4f866f6ac21dfdc4216c1ac8d57`.
Si elles sont confirmées, aucun de ces 66 premiers échecs n’exige un
indice d’exécution libre. Cela ne préjuge pas des indices suivants.
