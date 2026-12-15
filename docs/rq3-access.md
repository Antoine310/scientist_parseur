# 7C — Accès effectif au pilote public

Contrat avant implémentation. Référence #416, archive 16831701018. Les quatre
empreintes des questions fixent également le SHA-256 du RTL, indépendamment
des producteurs réexécutés. A conserve le fichier et les quatre questions.
B et C doivent permettre de retrouver dix noms aux coordonnées physiques
des trois lignes de déclaration (sept ports en double et trois variables).
Ne pas compter les dix-sept entrées comme dix-sept signaux distincts.

Oracle de lecture manuelle, lignes physiques de pilot.sv. C doit exposer par
MCP les six affectations des lignes 4, 5, 6, 8, 10 et 11, opérateurs et
expressions compris. Les deux chemins simples attendus sont 4→5→6 et
5→6→L, où L est la ligne du chargement (10 si clear est dernier, sinon 11).
Le second dépend des branches reset non et load oui. Aucun numéro de slot
présupposé. Une mauvaise variante, une inversion de garde, un doublon
ou une provenance discordante doivent interrompre le contrôle.

Les quatre questions demandent de relire le front ligne 7 et les alternatives
8–11. A et B mobilisent aussi le calcul lignes 4–6. Le parcours seul ne livre
ni toutes les écritures ni l'ordre NBA qualifié. C et D demandent de raisonner
sur le maintien, D impose une abstention faute d'historique. Aucun résultat de
simulation ni réponse de référence ne doit être ajouté aux dossiers publics.

## Reproduction et mesures

Exécuter `python -m scripts.check_rq_native_conditions DOSSIER_NEUF` avec
les dépendances épinglées. Les lignes ACCESS du journal sont réservées à
l'évaluateur. Les 44 fichiers restent identiques octet par octet au ZIP
#416 (SHA-256 bbaafd228b14137ad9ae2351ccbd00696eff613abe5190212b5ea6cf3bd631e6).
Le contrôle intervient après les appels réels aux deux serveurs stdio.

Chacune des quatre variantes occupe 1 654 octets en A, 2 848 en B et
5 574 en C, instantanés serveur compris. Les trois réponses structurées
de C totalisent 3 564 octets après resérialisation JSON compacte à clés
triées et caractères non ASCII échappés. Ce chiffre exclut transport,
descriptions d'outils et requêtes. Il ne faut ni additionner stockage et
contexte ni assimiler octets, tokens et facturation. La construction,
le temps de recherche de l'agent et le coût amorti restent à mesurer.

Le premier oracle local supposait que la borne finale suivait les espaces.
Pour 1'b1 la colonne 29 désigne le début du dernier jeton, pas celui du
littéral entier. Correction du seul oracle nouveau, avec mutation négative
à la colonne 26. Les slots sont locaux à une exécution. Cette vérification
cible les deux requêtes de chaînes annoncées et la page des affectations,
sans garantir la découverte autonome, la complétude CPU ou l'isolation
d'un futur agent. Aucune inférence.
