# Lot 6 après H17 · Isoler l'apport de chaque étape

## Préenregistrement avant les mesures

Le [plan versionné](../benchmarks/lot6/protocol.json) part de la
[#550](https://github.com/Antoine310/scientist_parseur/pull/550#issuecomment-7859051265).
Le développement reste sur les 64 ports CVA6 et les 44 ports CV32E40P du
[lot 5](lot5-recherche.md). Les huit instances et les sept fichiers
parents et enfants sont sélectionnés avant toute requête. Chaque configuration
utilise tous ses fichiers à chaque question. Conserver les broches ouvertes,
les exclusions, les cas vides, les sites répétés et les refus. Le point
de départ fourni est le port de l'instance enfant. Les 108 cas, tous hors
CSR, sont connus et impropres à une conclusion sur des données réservées.

### Expériences distinctes

1. **Contenu.** A livre les fichiers entiers numérotés et leurs identités.
   I conserve A et ajoute un index global des symboles et sites actifs.
   G conserve I et ajoute les liaisons et lectures/écritures structurelles
   pour toutes les instances du plan. Aucune sélection de chemin par question.
   Mesurer I contre A puis G contre I. Les ajouts ont un coût de lecture.
2. **Encodage.** À faits G identiques, comparer les relations JSON R2 aux
   colonnes R3 et au tableau R4, légendes comprises. Le lecteur indépendant
   doit restituer exactement les mêmes faits. Le RTL et l'index sont communs.
3. **Propriété et preuve.** Ajouter à G une proposition locale par profil.
   Comparer ensuite la même proposition avec ou sans certificat. La table
   CVXIF est celle du lot 5. Pour OBI, contrôler seulement le cas stable.
   Exiger une preuve SAT binaire locale et la réfutation d'un mutant par
   profil. Ne jamais présenter la proposition seule comme prouvée.
4. **Recherche.** À requête fixe, demander les candidats puis leurs lignes
   RTL, sans voisinage choisi par le corrigé. Comparer les quatre méthodes
   du lot 5 avec le même lecteur. Une liste vide conserve son statut.
   Vérifier les listes exactes et les excédents par rapport aux oracles
   manuels. Les positions actives constituent un témoin à part entière.
5. **Interface.** Rejouer chaque échange Python via le SDK MCP en stdio.
   Isoler le coût du transport du contenu logique livré une seule fois.
   Contrôler la parité, les erreurs, les références étrangères et les
   plafonds. Le scénario de consultation est imposé. L'autonomie d'un agent
   dans le choix des outils reste à mesurer.

### Comptage et arrêt

Compter avec cl100k_base les entrées complètes, question comprise. Conserver
les messages identiques. Mesurer les plafonds statiques de 8 192, 32 768
et 65 536 tokens, et ceux de recherche de 512, 2 048 et 8 192. Une unité
hors budget est refusée entière et reste au dénominateur. Interdire coupe,
changement de méthode et reprise discrète. Compter une requête et ses
résultats une seule fois dans la transcription logique hors ligne.
Le budget de sortie futur est distinct. Aucune sortie de modèle, aucun
appel fournisseur et aucune dépense autorisés ici. Une grandeur non
observée reste inconnue.

Publier les coûts de préparation, de rendu et de lecture séparément.
Pour N questions, imputer à chacune construction/N plus son coût propre.
Conserver les frais de cache, mises à jour et reprises si présents.
Le temps local dépend de la machine. Ne pas assimiler temps de transport,
tokens livrés et latence d'inférence. Arrêt obligatoire si dérive d'empreinte,
doublon de clé, fuite du corrigé, changement de portée, perte au décodage,
divergence des interfaces, oracle incohérent, preuve ou contrôle négatif
manquant. Garder la première erreur. Aucun résultat de performance ne
justifie de modifier les seuils sur ce jeu.

### Réserve future du lot 7

Prévoir deux familles distinctes dans chacune des six cellules formées par
les tâches documentation, diagnostic et modification et les strates CSR et
hors CSR. Une famille regroupe toutes les variantes d'une même lignée RTL.
Deux configurations par famille. Trois questions par configuration, dont
un contrôle ambigu ou insoluble nécessitant une abstention motivée. Les
deux autres couvrent respectivement les niveaux 1 et 2 pour la documentation
(affectation locale, gardes/priorités), 3 et 4 pour le diagnostic (au-delà
du récepteur, plusieurs cycles), 5 et 6 pour la modification (interactions
pipeline/mémoire/registres, validation sur processeur). Prévoir traversées
multiples, renommages, homonymes et contrôle local monofichier. Seules
des copies autorisées pourront être modifiées. L'oracle de modification
exige les tests fonctionnels, de sécurité et de non-régression convenus.

Ces 12 familles et 72 questions sont un **plan**, aucune réserve nouvelle
n'est déclarée constituée. Exclure anciennes familles de développement,
pilotes, jeux publics, variantes, solutions et données du lot 6. Sceller
hors messages les lignées, sources, configurations, tâches, témoins
acceptables et barèmes avant adaptation. Contrôler les collisions exactes
et examiner la parenté des variantes. Si une cellule manque, suspendre
la comparaison confirmatoire. Aucune substitution selon les résultats.
Les seuls noms de modèles ou budgets passés ne valent pas autorisation.

Par modèle, garder les mêmes questions, consignes, sessions vierges,
budgets et oracles. Deux passages, ordre tournant puis inverse, sans
historique partagé. Même règle pour les trois classes de la
[directive #304](https://github.com/Antoine310/scientist_parseur/pull/304#issuecomment-7625632274).
Geler identités, prix, limites effectives et cumul autorisé avant tout
appel. Un seul essai par passage. Consigner tentatives et rejets, entrées,
sorties, total, cache, raisonnement observable inclus une seule fois,
outils, temps et coûts réels. Publier à la fois tous les essais et les
paires valides. Une absence de réponse ne vaut pas abstention justifiée.

Succès strict si réponse et justification exactes avec citations vérifiables,
sans omission requise, causalité injustifiée ni erreur d'intégration.
Sur les cas indéterminés, exiger la justification prévue par l'oracle.
Publier les quatre issues appariées, les types d'erreurs et les coûts
par famille. Pondérer également les familles, séparer CSR et hors CSR.
Pour signaler une piste d'économie, exiger un gain de coût complet d'au
moins 5 % à qualité non dégradée dans chaque strate et chaque passage,
sans régression de sécurité. Ce seuil est une décision exploratoire,
aucune garantie statistique. Rapporter les variations en retirant une
famille à la fois. Si les coûts sont inconnus ou les résultats fragiles,
ne pas décider. L'objectif 9 reste soumis à des inversions de classement
répliquées face à la meilleure stratégie fixe, frais inclus.
