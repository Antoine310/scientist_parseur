# H11 · Recherche par signal sur CVA6 RV64

## Préenregistrement du 18 décembre 2026

Extension exploratoire de 7T et H10. Entrée utilisateur structurée, nom exact
de net du sommet et scénario binaire local, sans fichier, ligne, port réponse
ni correction manuelle. Rendre les ports émetteur et récepteur, la valeur
au récepteur et les trois citations (liaisons et dernière écriture décisive).
La question peut distinguer un consommateur par instance. Configuration
cv64a6_imafdc_sv39 et rapports natifs épinglés de #500. Douze cas publics
dans des sous-systèmes différents, de la projection de champ à la priorité
et aux mises à jour successives. Les niveaux 1 à 10 proposés restent des
pistes, aucun diagnostic de blocage global sans oracle. Les cas inspirés de
7T sont du développement, pas une réserve confirmatoire. Même opérateur
pour le protocole et les transcriptions RTL.

- A et B. Recherche lexicale du net dans les sources, puis recherche des
  écritures des sorties nommées trouvées. A livre les fichiers correspondants
  entiers numérotés et B un voisinage de deux lignes de chaque côté.
- C. Liaisons et écritures directes du moteur, extraits physiques exacts.
- D. C plus relations, gardes disponibles et temporalité locale disponible.
  Aucune complétion par oracle. Refus et manques comptés. Comparaison des
  systèmes de consultation, sans isoler causalement le seul encodage.

Geler questions et corrigés avant les extracteurs. Vérifier les ancres avant
appel, conserver les lacunes. Une réponse JSON stricte avec les ports,
les valeurs décimales en liste et les références fichier:ligne. Distinguer
valeur, mécanisme (deux noms), fonctionnel (les deux), citations requises
et score conjoint. Format incorrect, refus, erreur ou troncature sans
crédit. Comptage sur 12 et comparaison sur paires réellement exécutées.
Ne pas assimiler un gain de coût sur réponse fausse à un succès. Rapporter
les tokens, raisonnement inclus, latence, tarifs et coût de préparation
en temps local hors production initiale des rapports, non chronométrée.

Terra standard medium uniquement, 1024 tokens de sortie, 110000 en entrée,
une session sans outils par requête. Ordre ABCD tournant par question.
Saut explicite si plafond dépassé. Pilote sur la première question inclus,
puis solde sans adaptation aux scores. Arrêt si transport incertain,
comptages incohérents ou dérive. Aucune répétition payante prévue.
Budget pilote 0,50 EUR, suite 3,50 EUR, réserve 0,50 EUR inutilisée.
À 1,0704 USD/EUR avec provision 20 %, limiter à 0,44 et 3,10 USD.
Réserver le comptage avant appel plus la sortie maximale, conserver les
reçus hors Git. Aucun transfert des réserves privées 7E et H.

## Corrigés de développement

Transcription directe depuis openhwgroup/cva6 à
742dc82a0c706e0a3bfb98b709fd3ee06d50d12a, sans prendre les réponses du
graphe. Contrôler les 36 positions par scripts.h11_score.keys. Les trois
citations exactes sont demandées sans doublon, ordre libre. FLU exige
les deux disponibilités. Le commit prend le slot zéro. Les champs CSR
sont projetés sous les options de la configuration. L'arrêt lit le registre
courant et les deux options de vidage sont nulles. SFENCE active le TLB
non virtuel. Une mauvaise prédiction seule ne vide pas EX. Le retour
écrase la redirection de commit. La sortie D-cache échantillonne la valeur
interne à chaque front. Ce dernier stimulus de frontière est volontairement
local et ne suppose pas que cette suite soit atteignable dans le cœur.
Cas publics de lecture et calcul, sans preuve CPU ni simulation globale.

## Recherche classique

Le manifeste sert à charger les mêmes 232 sources vérifiées pour toutes
les vues. A et B ignorent les relations. Deux recherches sur ces fichiers,
liaisons explicites .port(net) puis affectations simples aux noms suffixés
_o. Conserver les homonymes, branches inactives et fichiers supplémentaires
trouvés. Ce concurrent adapté aux conventions CVA6 peut manquer les
connexions implicites, écritures multiligne, indices et gardes éloignées.
A mesure la lecture de fichiers découverts, jamais celle du cœur entier.

## Extraction C et D

rtlprep.net_context croise les symboles élaborés d'une sortie et d'une
entrée de deux enfants directs. Rejeter ambiguïté, symboles incompatibles
et écriture non qualifiée. C présente le RTL numéroté des deux liaisons
sélectionnées et des écritures physiques. D ajoute les relations orientées,
les branches if avec polarité et les débuts de processus disponibles.
La numérotation des écritures indique leur position physique et ne prouve
aucune priorité en général. Pas d'affirmation d'exhaustivité des gardes
ou d'absence de pilotes hors du sous-graphe.

## Contrôle hors ligne

Appeler scripts.h11_search.snapshot(reports, root) avec les rapports
rq-native-ports et rq-nba-decisions de CVA6 et le checkout épinglé, puis
scripts.h11_messages.messages(files, data). Comparer chaque SHA-256 UTF-8
à benchmarks/h11/plan.json. Indices à partir de zéro. Durées ns de sélection
et rendu attribuées à chaque bras comme s'il était seul, hors chargement
commun (302 ms), production des rapports et réseau. Un passage indicatif.

Les 48 messages distincts conservent leurs trois ancres physiques sur 3.
Le contrôle compare chaque ligne livrée aux octets décodés de la source.
C ne conserve pas nécessairement les gardes. Les chiffres cl100k_base
(A 556825, B 7786, C 3887, D 5526) sont des estimations. Plus grand message
73739. À 1 et 5 USD par million de tokens courts d'entrée et de sortie
[tarifs standard](https://developers.openai.com/api/docs/pricing/), 0,820
USD environ si toutes les sorties consomment 1024 tokens. Vérifier chaque
comptage fournisseur et les réservations séparées avant génération.

## Pilote réel sur flu_ready_ex_id

Terra gpt-6.1-terra, API Responses standard sans outils, store=false,
effort medium. Quatre requêtes distinctes sans reprise, quatre scores
conjoints corrects. A 35583+51 tokens, B 371+133, C 265+193, D 351+76.
Total 0,038835 USD selon usage. C demande moins d'entrée mais plus de
sortie que B. Un cas ne suffit pas pour conclure. Les quatre reçus sont
inclus une seule fois dans le bilan. Contrôle hors ligne sans transport
avec python -m scripts.h11_audit RAPPORTS CVA6 REGISTRES pilot.
Un registre SQLite par position et comptage Responses préalable, même
profil que H10 adapté aux plafonds H11. Verrou local, aucun renvoi sur
doute. L'évaluateur relit les reçus privés et reproduit les agrégats.
