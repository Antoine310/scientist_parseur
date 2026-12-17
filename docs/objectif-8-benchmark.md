# Q7 — Préparation du benchmark comparatif

## Préenregistrement avant élaboration et mesure

Deux nouveaux circuits hiérarchiques indépendants des questions CPU
de développement, delta combinatoire et relay séquentiel. Les sources
sont dans benchmarks/q7 et les attentes manuelles dans scripts/q7_cases.py.
Ce pilote public de transfert sur circuits courts ne constitue pas un
corpus aveugle de généralisation. Prévoir ultérieurement des familles
réservées et des architectures réelles. Ne pas modifier le moteur pour
faire passer les cas. Geler toute divergence des oracles avant correction.

16 questions, deux variantes par famille et niveau. Demander les sorties
successives u, puis u et v, puis u, v et result. Le quatrième niveau ajoute
un contrôle binaire inconnu, résolu par les deux exécutions concrètes.
Pour relay, état initial u=0 et result=15, échantillonnage après chaque
front et stabilisation. La difficulté croissante est une hypothèse.
Vérifier les traces manuelles par simulation Verilator 5.040 et conserver
les variantes donnant des résultats invariants malgré l'inconnue.

Comparer à question et barème constants quatre vues fixes par cas.
F fournit tout le fichier numéroté. T fournit le module supérieur et les
modules de la tranche demandée. R fournit les chemins conditionnels
standard de RTLPrep issus du port x du premier étage, jusqu'à deux ports
par étage, les raccordements de contrôle et les décisions NBA pertinentes.
C reprend exactement R en présentation auto de la #444 pour les chemins.
Inclure les priorités et les contrôles même lorsqu'ils ne lisent pas x.
L'adressage connu bénéficie aux vues ciblées. Toute perte ou expansion
de contexte est à rapporter. Aucune sélection automatique entre bras.

Mesurer hors ligne les messages complets avec cl100k_base historique et
les durées de construction séparément. Préparer l'évaluation exacte des
valeurs, des intermédiaires, de l'indétermination et de la provenance.
Un essai par bras et cas représente 64 générations par modèle et répétition.
Pour la campagne future, isoler les appels, apparier les budgets et modèles,
alterner les présentations, compter échecs et abstentions, tokens d'entrée,
sortie, raisonnement inclus, total, latence, coût de construction amorti
et coût fournisseur. Préserver les écarts négatifs. Sélection des modèles,
validation des prix et autorisation financière avant toute exécution.

Pour la [RQ4 différée](objectif-9-aiguillage.md), distinguer caractéristiques
du problème accessibles avant consultation, mesures de construction et
résultats réservés à l'évaluation. Aucun signal d'aiguillage dans l'énoncé.
Aucun appel d'inférence dans cette PR.

## Observation avant génération des messages

Verilator 5.040 confirme les seize réponses manuelles, après vingt
exécutions de stimuli binaires. La première élaboration détecte une
limitation transférable. Pour relay, le rapport de processus reconnaît
PosEdge, mais le reçu inclut le contrôle complet @(posedge clk) de cinq
tokens. La projection #440 attend une paire de tokens pour chaque front.
Elle renvoie unsupported_control et la décision #441 reste indisponible.
Conserver ce résultat négatif et suspendre le lancement de la comparaison
à couverture égale pour ces questions. Ne modifier ni les entrées ni le
moteur pour ce pilote. Une correction générique ultérieure demandera une
nouvelle version des messages et une validation indépendante.

Fixer R et C avec les mêmes pages de chemins, tous les raccordements
d'entrée secondaires et le détail du port de sortie de chaque étage
demandé. Conserver les réponses de décision y compris not_in_view pour
les écritures non bloquantes. La réponse attendue contient une liste
answer et une liste citations de numéros de lignes d'affectation utiles.
Exiger au moins une ligne d'affectation valide par étage demandé.
Cette mesure de localisation ne garantit pas la justesse du mécanisme.
