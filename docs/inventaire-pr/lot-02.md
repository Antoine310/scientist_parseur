# Lot 2 · Des écritures locales à l’évaluation du contexte

[Révision de référence](https://github.com/Antoine310/scientist_parseur/commit/0b4ecc218c027f25f62e21e1697e2b7936d26374) · PR 150 à 297 · 148 PR fusionnées dans main

**Le dépôt permet déjà de tester deux hypothèses distinctes.** La factorisation change la façon d’écrire les mêmes faits. La sélection réduit le nombre de faits montrés au lecteur. Il faut mesurer séparément leurs effets sur les réponses et sur la couverture.

## Trois résultats directement réutilisables

1. **Contrôler les inclusions.** La [PR 265](https://github.com/Antoine310/scientist_parseur/pull/265) complète la limite observée au [lot 1](lot-01.md). Sur le même module, modifier uniquement un fichier inclus en passant de W=4 à W=8 conserve l’empreinte de base, mais change le SHA-256 du tampon lu par Slang. L’appel `native_hierarchy.project(design, include_buffers=True)` distingue les deux versions. Vérifier les fichiers ouverts, leurs sites et le manifeste avant de réutiliser une vue. L’option reste désactivée par défaut.
2. **Contrôler les priorités.** Dans l’oracle Python de la PR 223, inverser la priorité EX/WB modifie au moins un des trois sélecteurs pour 97 des 1 024 vecteurs de commande. Pour la PR 294, deux trajectoires atteignent Q=3 par des écritures différentes. La valeur de sortie seule ne permet pas de retrouver la dernière écriture. Une transition simultanée de reset et d’horloge est explicitement hors contrat.
3. **Sélectionner selon la question.** Les [PR 273](https://github.com/Antoine310/scientist_parseur/pull/273) et [274](https://github.com/Antoine310/scientist_parseur/pull/274) conservent 38 occurrences de fiches sur 62 pour huit questions publiques. Les cinq questions étayables gardent toutes les références exigées par leur corrigé. Les 20 appels au serveur MCP local restituent les mêmes contextes que l’accès direct, plus deux contrôles d’absence. Le filtre repose sur les noms explicites des designs. Son effet sur la précision du modèle reste à tester.

## Quand la taille diminue

Mesure locale avec `o200k_base`, par `encode_ordinary` sur les contenus complets, sans enveloppe de conversation.

| Contenu | JSON plat | JSON factorisé | Texte factorisé |
|---|---:|---:|---:|
| Dix fiches mémoire | 3 813 | 2 103 | 2 314 |
| Une fiche d’encodeur | 312 | 338 | 373 |

Le JSON factorisé gagne 1 710 tokens sur les dix fiches mais en ajoute 26 sur la fiche isolée. Avec les huit contextes JSON plats du test de sélection, la somme passe de 23 502 à 14 402 tokens, soit une réduction de 38,7 %. Ces deux expériences utilisent des catalogues de faits vérifiés. Elles ne mesurent pas la projection v6 d’un module entier.

## Relecture des réponses archivées

Les quatre campagnes suivantes totalisent 101 sorties déjà enregistrées avec Qwen2.5-Coder 3B. Aucun appel de modèle supplémentaire. Les tokens sont ceux de l’entrée de chaque campagne tels qu’enregistrés par le modèle, à distinguer du comptage local précédent. Comparer les modalités au sein d’une même PR.

| PR | Modalités dans l’ordre | Exactitude | Tokens d’entrée |
|---|---|---|---|
| [279](https://github.com/Antoine310/scientist_parseur/pull/279) | JSON plat, JSON factorisé, texte factorisé | 4/8, 3/8, 3/8 | 30 370, 16 176, 17 598 |
| [282](https://github.com/Antoine310/scientist_parseur/pull/282) | RTL, recherche lexicale, fiches de preuve | 3/4 dans les trois modalités sur les tâches communes | 25 315, 19 204, 11 448 sur sept essais par modalité |
| [285](https://github.com/Antoine310/scientist_parseur/pull/285) | Citations libres ou contraintes, avec ou sans guidage | 2/8 pour chacune des quatre modalités | 4 171 sans guidage, 4 595 avec guidage par modalité |
| [297](https://github.com/Antoine310/scientist_parseur/pull/297) | RTL, index, sémantique locale | 4/8, 2/8, 2/8 | 25 581, 1 526, 3 195 |

- Les paquets des PR 279, 282 et 285 ont été reconstruits puis contrôlés contre les empreintes des campagnes. Pour la PR 282, les deux fichiers OpenTitan viennent directement des blobs Git épinglés. Le contrôle d’un clone complet a été remplacé par la vérification des deux blobs. Le diagnostic de la PR 283 réutilise 45 des mêmes réponses. Il ne faut pas les compter deux fois.
- Pour la PR 297, les réponses ont été renotées avec le corrigé versionné. Les compteurs et les statuts ont été comparés aux résultats enregistrés. Les vues et les citations n’ont pas été régénérées. Sur les quatre questions de prim_count, l’index était refusé. Pour l’index comme pour la sémantique, une réussite sur deux est une abstention correcte sur ce module. Sur prim_packer seul, le RTL obtient 2/4, chaque autre vue 1/4.
- Les effectifs sont réduits. Ces essais ne permettent ni de prévoir les scores d’un autre modèle ni de conclure à l’utilité de la v6. Un essai suivant devrait séparer format, sélection et disponibilité des faits, tout en conservant les refus dans le dénominateur.

## Portée de l’audit

Les listes de modifications couvrent 1 280 couples PR et chemin, soit 656 chemins distincts. Les 422 fichiers Python concernés ont été vérifiés par empreinte et analysés syntaxiquement. Les 126 fichiers de tests du lot ont donné 621 tests réussis, aucun ignoré après installation de MCP 2.3.0 et récupération des dépendances de test. Le profilage des corps de tests dans le processus Python couvre des appels dans 57 des 59 modules directement sous `rtlprep/` et 91 des 214 scripts. Les deux fichiers non observés dans ce processus sont `__main__.py` et `mcp_server.py`. Les appels en sous-processus échappent à ce décompte.

Sur les 59 modules, la copie locale v6 contient uniquement `native_hierarchy.py` au même chemin, octet pour octet. Sa fonction `elaborate` intervient sur 45 des 46 projections. Le cas icache emprunte un chemin de compatibilité. La PR 257 a introduit le fichier. L’appel actuel ne prouve pas l’utilisation de chaque modification ultérieure du fichier. Les 46 vues et leurs expansions concordent avec les références. Aucune nouvelle preuve formelle, simulation Verilator ou campagne LLM n’a été lancée.

## Inventaire par PR

Chaque ligne oriente vers le travail historique et une limite ou un usage. Les observations matérielles et preuves citées sans mention de rejeu proviennent des PR liées. Les tests Python actuels ne les certifient pas de nouveau.

| PR | Rôle proposé | Apport, réemploi ou limite à vérifier |
|---:|---|---|
| [150](https://github.com/Antoine310/scientist_parseur/pull/150) | Expression | Rechercher les sommes modulaires entre sélections dans les appels que le parcours initial a omis. Vérifier la largeur du résultat. |
| [151](https://github.com/Antoine310/scientist_parseur/pull/151) | Expression | Composer les concaténations signées en préservant le bit qui commande l’extension. |
| [152](https://github.com/Antoine310/scientist_parseur/pull/152) | Structure | Décrire un motif d’affectation packed champ par champ. Refuser une disposition non résolue. |
| [153](https://github.com/Antoine310/scientist_parseur/pull/153) | Couverture | Recouper les cinq cibles refusées avec les preuves historiques sur les mêmes occurrences pour éviter les doubles comptes. |
| [154](https://github.com/Antoine310/scientist_parseur/pull/154) | Catalogue | Réunir les faits hors capture avec leurs limites, sans transformer une liaison historique en nouvelle observation. |
| [155](https://github.com/Antoine310/scientist_parseur/pull/155) | Interface | Consulter les occurrences hors capture depuis la CLI et MCP en lecture seule. |
| [156](https://github.com/Antoine310/scientist_parseur/pull/156) | Couverture | Figer le dénominateur des affectations sans sélection avant d’ajouter des règles de reconnaissance. |
| [157](https://github.com/Antoine310/scientist_parseur/pull/157) | Expression | Réutiliser les valeurs de littéraux de même largeur lorsque type et destination concordent. |
| [158](https://github.com/Antoine310/scientist_parseur/pull/158) | Expression | Détecter les copies directes de même type pour une éventuelle réduction des alias. Contrôler les autres pilotes. |
| [159](https://github.com/Antoine310/scientist_parseur/pull/159) | Expression | Conserver la déclaration et la valeur des paramètres importés utilisés par l’affectation. |
| [160](https://github.com/Antoine310/scientist_parseur/pull/160) | Expression | Déduire le remplissage binaire de la largeur de destination et recompter les cas ouverts. |
| [161](https://github.com/Antoine310/scientist_parseur/pull/161) | Expression | Associer une valeur enum à son type nominal pour ne pas confondre deux déclarations. |
| [162](https://github.com/Antoine310/scientist_parseur/pull/162) | Expression | Expliciter la conversion enum vers sa base packed. Vérifier signe et largeur. |
| [163](https://github.com/Antoine310/scientist_parseur/pull/163) | Expression | Repérer les bits supprimés, répliqués ou ajoutés par le changement de largeur. |
| [164](https://github.com/Antoine310/scientist_parseur/pull/164) | Expression | Distinguer négation bit à bit et négation logique dans le domaine accepté. |
| [165](https://github.com/Antoine310/scientist_parseur/pull/165) | Expression | Conserver les deux opérandes des portes binaires. Une entrée masquée peut être sans influence. |
| [166](https://github.com/Antoine310/scientist_parseur/pull/166) | Expression | Extraire la condition et les deux bras d’un multiplexeur sans sélection explicite. |
| [167](https://github.com/Antoine310/scientist_parseur/pull/167) | Expression | Décrire addition et soustraction modulo la largeur commune des opérandes non signés admis. |
| [168](https://github.com/Antoine310/scientist_parseur/pull/168) | Expression | Conserver les branches littérales du mux, y compris les constantes non nulles. |
| [169](https://github.com/Antoine310/scientist_parseur/pull/169) | Gardes | Composer les prédicats booléens scalaires avec des limites de taille explicites. |
| [170](https://github.com/Antoine310/scientist_parseur/pull/170) | Gardes | Contrôler la largeur des opérandes d’égalité avant toute substitution. |
| [171](https://github.com/Antoine310/scientist_parseur/pull/171) | Gardes | Associer l’égalité à la branche choisie du mux. Rejouer aussi la branche opposée. |
| [172](https://github.com/Antoine310/scientist_parseur/pull/172) | Gardes | Regrouper des comparaisons reliées par des opérateurs logiques et préserver leur structure. |
| [173](https://github.com/Antoine310/scientist_parseur/pull/173) | Expression | Vérifier l’identité des types enum lors du transfert. Distinguer une copie de la valeur initiale. |
| [174](https://github.com/Antoine310/scientist_parseur/pull/174) | Structure | Repérer les coordonnées et les remplissages d’un mot packed à deux dimensions. |
| [175](https://github.com/Antoine310/scientist_parseur/pull/175) | Expression | Préserver le type enum du résultat d’un mux pour nommer correctement les états. |
| [176](https://github.com/Antoine310/scientist_parseur/pull/176) | Catalogue | Associer chaque contrat local à son occurrence et à sa révision. Conserver les cas non admis. |
| [177](https://github.com/Antoine310/scientist_parseur/pull/177) | Interface | Réutiliser les requêtes CLI et MCP sur le catalogue sans sélection, sans recalcul d’élaboration. |
| [178](https://github.com/Antoine310/scientist_parseur/pull/178) | Écritures | Rattacher un choix d’état enum à ses écritures observées. La dernière écriture reste à déterminer. |
| [179](https://github.com/Antoine310/scientist_parseur/pull/179) | Gardes | Vérifier les deux gardes booléennes composées du contrôleur sur leur périmètre binaire. |
| [180](https://github.com/Antoine310/scientist_parseur/pull/180) | Couverture | Mettre à jour le catalogue après admission de nouvelles gardes. Conserver les résidus du cœur et de l’ALU. |
| [181](https://github.com/Antoine310/scientist_parseur/pull/181) | Écritures | Classer les paires par branches et ordre local. L’ordre ne prouve pas l’exécution simultanée. |
| [182](https://github.com/Antoine310/scientist_parseur/pull/182) | Gardes | Identifier les alternatives du case externe du contrôleur pour exclure des paires incompatibles. |
| [183](https://github.com/Antoine310/scientist_parseur/pull/183) | Gardes | Composer le case et le if interne sans perdre le chemin par défaut. |
| [184](https://github.com/Antoine310/scientist_parseur/pull/184) | Gardes | Remonter les gardes de configuration aux paramètres de l’instance active. Réexaminer toute autre configuration. |
| [185](https://github.com/Antoine310/scientist_parseur/pull/185) | Gardes | Conserver les conditions lues à chaque site d’une suite de if. Vérifier leur stabilité. |
| [186](https://github.com/Antoine310/scientist_parseur/pull/186) | Gardes | Comparer les deux chemins DBG_FLUSH. Distinguer stimulus forcé et état atteignable du cœur. |
| [187](https://github.com/Antoine310/scientist_parseur/pull/187) | Catalogue | Réconcilier les paires une seule fois par site et isoler les relations encore ouvertes. |
| [188](https://github.com/Antoine310/scientist_parseur/pull/188) | Interface | Interroger les paires par cible ou occurrence, uniquement si le catalogue est disponible. |
| [189](https://github.com/Antoine310/scientist_parseur/pull/189) | Gardes | Examiner les seize paires de FLUSH_WB sous le case interne. Séparer conflit potentiel et conflit réalisable. |
| [190](https://github.com/Antoine310/scientist_parseur/pull/190) | Couverture | Ajouter les résultats FLUSH_WB en maintenant les paires DECODE non résolues dans l’inventaire. |
| [191](https://github.com/Antoine310/scientist_parseur/pull/191) | Gardes | Déduire les conditions nécessaires des deux chemins DECODE sous les hypothèses déclarées de stabilité. |
| [192](https://github.com/Antoine310/scientist_parseur/pull/192) | Gardes | Combiner les conditions des écritures communes de DECODE et garder les cas hors contrat. |
| [193](https://github.com/Antoine310/scientist_parseur/pull/193) | Écritures | Tester les dix-huit chemins qui commencent par l’écriture par défaut. Ne pas supprimer la valeur initiale. |
| [194](https://github.com/Antoine310/scientist_parseur/pull/194) | Interface | Exposer le statut conditionnel d’une paire séparément de la valeur finale du registre. |
| [195](https://github.com/Antoine310/scientist_parseur/pull/195) | Priorité | Recenser les écritures directes, distinguer la lecture de l’indice et refuser une fermeture si une écriture reste opaque. |
| [196](https://github.com/Antoine310/scientist_parseur/pull/196) | Priorité | Déterminer la dernière écriture DECODE pour un scénario donné. Tester les branches qui se recouvrent. |
| [197](https://github.com/Antoine310/scientist_parseur/pull/197) | Priorité | Relier l’état futur combinatoire à l’échantillonnage non bloquant et au reset asynchrone. |
| [198](https://github.com/Antoine310/scientist_parseur/pull/198) | Écritures | Comparer la valeur avant front à la valeur du registre après mise à jour, sur la même trajectoire. |
| [199](https://github.com/Antoine310/scientist_parseur/pull/199) | Formel | Réutiliser le moniteur local D/Q du contrôleur avec ses hypothèses de configuration. |
| [200](https://github.com/Antoine310/scientist_parseur/pull/200) | Écritures | Conserver les 1 976 combinaisons abstraites refusées sur 16 384 dans l’étude historique FLUSH_WB. |
| [201](https://github.com/Antoine310/scientist_parseur/pull/201) | Banc | Relier les trajectoires FLUSH_WB sans forçage aux sites de dernière écriture et à la valeur échantillonnée. |
| [202](https://github.com/Antoine310/scientist_parseur/pull/202) | Formel | Comparer les quatre configurations CLUSTER/PULP à FPU désactivée. Garder les deux horloges indépendantes. |
| [203](https://github.com/Antoine310/scientist_parseur/pull/203) | Banc | Réutiliser le démarrage du cœur et les signatures mémoire comme critères de régression de bout en bout. |
| [204](https://github.com/Antoine310/scientist_parseur/pull/204) | Banc | Distinguer deux chemins de branchement par leur signature après écriture et relecture mémoire. |
| [205](https://github.com/Antoine310/scientist_parseur/pull/205) | Mémoire | Vérifier masques d’octets, tailles et extension de signe contre une mémoire adressée par octet. |
| [206](https://github.com/Antoine310/scientist_parseur/pull/206) | Provenance | Rapprocher les archives successives par révision et empreinte avant de comparer leurs mesures. |
| [207](https://github.com/Antoine310/scientist_parseur/pull/207) | Banc | Comparer ECALL à un témoin NOP et contrôler cause, PC de retour et reprise MRET. |
| [208](https://github.com/Antoine310/scientist_parseur/pull/208) | Banc | Changer uniquement l’autorisation globale pour distinguer demande IRQ et entrée effective en interruption. |
| [209](https://github.com/Antoine310/scientist_parseur/pull/209) | Formel | Isoler la qualification et la priorité des interruptions. Préserver les hypothèses sur les demandes simultanées. |
| [210](https://github.com/Antoine310/scientist_parseur/pull/210) | Banc | Distinguer le réveil de WFI et la prise d’une interruption sous masque global. |
| [211](https://github.com/Antoine310/scientist_parseur/pull/211) | Banc | Tracer l’enchaînement réveil, trap et retour MRET avec les autorisations pertinentes. |
| [212](https://github.com/Antoine310/scientist_parseur/pull/212) | Temps | Conserver le PC et la validité en ID à côté de l’événement de performance enregistré. |
| [213](https://github.com/Antoine310/scientist_parseur/pull/213) | Temps | Séparer l’événement, l’inhibition et la mise à jour effective de minstret. |
| [214](https://github.com/Antoine310/scientist_parseur/pull/214) | Oracle | Employer le modèle ISA externe comme témoin architectural. Vérifier la chronologie matérielle séparément. |
| [215](https://github.com/Antoine310/scientist_parseur/pull/215) | Banc | Inclure les cas limites de DIV et REM, division par zéro et débordement signé. |
| [216](https://github.com/Antoine310/scientist_parseur/pull/216) | Provenance | Indexer les observations par PR et par cas pour éviter une collision d’étiquettes entre expériences. |
| [217](https://github.com/Antoine310/scientist_parseur/pull/217) | Temps | Vérifier le maintien de la donnée du diviseur pendant l’attente, y compris avant acceptation. |
| [218](https://github.com/Antoine310/scientist_parseur/pull/218) | Temps | Relier une réponse OBI différée au blocage du transfert du diviseur dans le cœur. |
| [219](https://github.com/Antoine310/scientist_parseur/pull/219) | Temps | Conserver les écritures physiques et le transfert EX même lorsque la signature finale est inchangée. |
| [220](https://github.com/Antoine310/scientist_parseur/pull/220) | Priorité | Collision sur un registre entier dans l’oracle FF. B gagne, x0 reste nul et f0 est inscriptible avec une banque flottante distincte. |
| [221](https://github.com/Antoine310/scientist_parseur/pull/221) | Temps | Vérifier à quel instant le consommateur voit DIV par transfert direct ou lecture du registre. |
| [222](https://github.com/Antoine310/scientist_parseur/pull/222) | Temps | Séparer la valeur envoyée par WB au consommateur de celle encore présente dans le banc. |
| [223](https://github.com/Antoine310/scientist_parseur/pull/223) | Priorité | L’inversion EX/WB modifie 97 des 1 024 vecteurs de l’oracle Python. Garder les surcharges de désalignement et multiplication. |
| [224](https://github.com/Antoine310/scientist_parseur/pull/224) | Temps | Comparer deux écritures vers la même destination et vers des destinations distinctes pendant un load en attente. |
| [225](https://github.com/Antoine310/scientist_parseur/pull/225) | Temps | Conserver les écritures intermédiaires sur le port WB. La dernière donnée visible ne décrit pas toute la trajectoire. |
| [226](https://github.com/Antoine310/scientist_parseur/pull/226) | Banc | Tester la redirection d’une branche prise pendant une lecture en attente. |
| [227](https://github.com/Antoine310/scientist_parseur/pull/227) | Banc | Opposer au chemin annulé un témoin où le store est réellement émis. Contrôler l’adresse et la valeur. |
| [228](https://github.com/Antoine310/scientist_parseur/pull/228) | Oracle | Rapprocher résultats ISA et effets architecturaux des expériences de pipeline sans inférer leur latence. |
| [229](https://github.com/Antoine310/scientist_parseur/pull/229) | Mémoire | Attribuer chaque transaction OBI à son instruction avant de compter les accès. |
| [230](https://github.com/Antoine310/scientist_parseur/pull/230) | Mémoire | Rapprocher par PC et mot d’instruction les effets mémoire des callbacks du modèle ISA. |
| [231](https://github.com/Antoine310/scientist_parseur/pull/231) | Mémoire | Regrouper les deux battements d’un mot désaligné sous la même instruction. |
| [232](https://github.com/Antoine310/scientist_parseur/pull/232) | Mémoire | Tester accès demi-mot intra-mot et fractionnés avec extension signée ou non signée. |
| [233](https://github.com/Antoine310/scientist_parseur/pull/233) | Priorité | Conserver le masque de chaque battement. Un mot à l’offset 3 donne successivement 1000 puis 0111 en binaire. |
| [234](https://github.com/Antoine310/scientist_parseur/pull/234) | Mémoire | Inverser les délais des deux réponses pour vérifier le mot temporaire et la donnée WB. |
| [235](https://github.com/Antoine310/scientist_parseur/pull/235) | Formel | Réutiliser l’assemblage sous protocole sériel et attentes libres. La simultanéité demande un cas distinct. |
| [236](https://github.com/Antoine310/scientist_parseur/pull/236) | Formel | Tester le grant du deuxième battement au même front que la première réponse. |
| [237](https://github.com/Antoine310/scientist_parseur/pull/237) | Formel | Paramétrer les trois décalages de LW et le cas fractionné des demi-mots sous les hypothèses du LSU. |
| [238](https://github.com/Antoine310/scientist_parseur/pull/238) | Mémoire | Décrire la visibilité intermédiaire d’un store fractionné. Un observateur peut voir seulement le premier mot mis à jour. |
| [239](https://github.com/Antoine310/scientist_parseur/pull/239) | Contrôle | Vérifier le câblage et la qualification des erreurs entre LSU, adaptateur et cœur avant toute conclusion globale. |
| [240](https://github.com/Antoine310/scientist_parseur/pull/240) | Temps | Séparer détection d’instruction illégale, achèvement du load antérieur et arrivée dans le gestionnaire. |
| [241](https://github.com/Antoine310/scientist_parseur/pull/241) | Oracle | Confronter cause, PC fautif et reprise au modèle ISA sur les mêmes images. |
| [242](https://github.com/Antoine310/scientist_parseur/pull/242) | Temps | Éviter de dater la fin d’un load par le seul incrément de minstret. Reprendre le témoin inhibé. |
| [243](https://github.com/Antoine310/scientist_parseur/pull/243) | Contrôle | Conserver l’échec de construction du wrapper RVFI même si le lint réussit. |
| [244](https://github.com/Antoine310/scientist_parseur/pull/244) | Contrôle | Reprendre la qualification champ par champ du moniteur officiel. Les 36 écarts historiques de masques restent à examiner. |
| [245](https://github.com/Antoine310/scientist_parseur/pull/245) | Priorité | Interroger un catalogue de preuves en conservant révision, hypothèses, provenance et portée temporelle. |
| [246](https://github.com/Antoine310/scientist_parseur/pull/246) | Protocole | Réutiliser la comparaison appariée du décodeur CVA6. Le module exposé au pilote ne constitue plus une réserve neuve. |
| [247](https://github.com/Antoine310/scientist_parseur/pull/247) | Formel | Tester ordre, occupation et stabilité d’un tampon AXI-Stream dans la configuration skid étudiée. |
| [248](https://github.com/Antoine310/scientist_parseur/pull/248) | Provenance | Vérifier l’archive, son membre et le pointeur vers la donnée avant de citer une preuve. |
| [249](https://github.com/Antoine310/scientist_parseur/pull/249) | Évaluation | Le pilote 0,5B donne 0/7 dans les trois modalités. Vérifier d’abord la capacité du modèle à suivre la consigne. |
| [250](https://github.com/Antoine310/scientist_parseur/pull/250) | Protocole | Conserver une calibration typée et un seuil d’éligibilité fixé avant toute comparaison. |
| [251](https://github.com/Antoine310/scientist_parseur/pull/251) | Protocole | Stratifier selon la disponibilité de l’information. Ne pas confondre absence de preuve et erreur de raisonnement. |
| [252](https://github.com/Antoine310/scientist_parseur/pull/252) | Formel | Réutiliser les variantes de largeur et de sens de priorité de l’encodeur, avec mutant de référence. |
| [253](https://github.com/Antoine310/scientist_parseur/pull/253) | Banc | Conserver les impulsions tardives de l’UART après erreur de stop ou break et tester la reprise. |
| [254](https://github.com/Antoine310/scientist_parseur/pull/254) | Protocole | Réutiliser les cas externes et la séparation entre calibration et comparaison effective. |
| [255](https://github.com/Antoine310/scientist_parseur/pull/255) | Provenance | Figer les filelists, les révisions et l’ordre des sources avant d’évaluer le cœur CVA6. |
| [256](https://github.com/Antoine310/scientist_parseur/pull/256) | Couverture | Distinguer refus d’élaboration stricte et dépassement du budget de l’AST des corps. |
| [257](https://github.com/Antoine310/scientist_parseur/pull/257) | Priorité | Réutiliser la hiérarchie native de Slang pour les grands cœurs. La v6 appelle la fonction d’élaboration actuelle sur 45 des 46 cas. |
| [258](https://github.com/Antoine310/scientist_parseur/pull/258) | Banc | Comparer les mêmes signatures de démarrage sur CVA6 RV64 et CV32E40P en tenant compte des bus. |
| [259](https://github.com/Antoine310/scientist_parseur/pull/259) | Mémoire | Relier les réponses AXI retardées aux effets ISA en vérifiant chaque profil séparément. |
| [260](https://github.com/Antoine310/scientist_parseur/pull/260) | Mémoire | Comparer les stores effectivement autorisés sur AXI et OBI, au-delà de la présence du code. |
| [261](https://github.com/Antoine310/scientist_parseur/pull/261) | Temps | Faire varier les pauses entre battements de fetch en conservant les signatures et les contrôles de chronologie. |
| [262](https://github.com/Antoine310/scientist_parseur/pull/262) | Hiérarchie | Relier une entrée scalaire à son symbole parent. Préserver les refus sur expression et mauvais sens de port. |
| [263](https://github.com/Antoine310/scientist_parseur/pull/263) | Provenance | Épingler la liste des dépendances directes Ibex et leur ordre de compilation. |
| [264](https://github.com/Antoine310/scientist_parseur/pull/264) | Hiérarchie | Tester l’élaboration stricte d’Ibex dans sa configuration officielle avant d’ajouter des adaptations. |
| [265](https://github.com/Antoine310/scientist_parseur/pull/265) | Priorité | Activer include_buffers pour relever les fichiers ouverts par Slang. Le test W=4 puis 8 donne deux empreintes d’inclusion distinctes. |
| [266](https://github.com/Antoine310/scientist_parseur/pull/266) | Banc | Comparer les deux signatures RV32I d’Ibex aux autres cœurs sur les programmes communs. |
| [267](https://github.com/Antoine310/scientist_parseur/pull/267) | Mémoire | Distinguer délai configuré et donnée lue. Rejouer le même oracle sous plusieurs latences. |
| [268](https://github.com/Antoine310/scientist_parseur/pull/268) | Catalogue | Réutiliser le catalogue mémoire de trois cœurs. Une observation de trace ne vaut pas preuve formelle. |
| [269](https://github.com/Antoine310/scientist_parseur/pull/269) | Priorité | Sur dix fiches, le JSON factorisé économise des tokens. Sur une seule, son surcoût mesuré est de 26 tokens avec o200k_base. |
| [270](https://github.com/Antoine310/scientist_parseur/pull/270) | Protocole | Construire plusieurs formulations des mêmes faits avec les mêmes questions et les mêmes ancres. |
| [271](https://github.com/Antoine310/scientist_parseur/pull/271) | Protocole | Noter séparément réponse exacte, citations complètes et abstention correcte. |
| [272](https://github.com/Antoine310/scientist_parseur/pull/272) | Mesure | Distinguer le coût du texte, celui des messages et le décompte du modèle. Les vocabulaires ne sont pas interchangeables. |
| [273](https://github.com/Antoine310/scientist_parseur/pull/273) | Priorité | La sélection explicite par nom de design conserve 38 occurrences sur 62 et toutes les références exigées pour cinq tâches étayées. |
| [274](https://github.com/Antoine310/scientist_parseur/pull/274) | Contrôle | Le serveur MCP local restitue les mêmes huit contextes que la consultation directe, avec deux contrôles d’absence. |
| [275](https://github.com/Antoine310/scientist_parseur/pull/275) | Hiérarchie | Épingler les deux arbitres OpenTitan et leurs dépendances avant de comparer leurs ports. |
| [276](https://github.com/Antoine310/scientist_parseur/pull/276) | Banc | Comparer la sortie de l’arbitre fixe à plusieurs tailles, avec mutation de la décision. |
| [277](https://github.com/Antoine310/scientist_parseur/pull/277) | Temps | Distinguer la rotation du curseur de la conservation du choix pendant le blocage. |
| [278](https://github.com/Antoine310/scientist_parseur/pull/278) | Formel | Conserver la prémisse de reset et le domaine binaire de la preuve locale de rétention. |
| [279](https://github.com/Antoine310/scientist_parseur/pull/279) | Évaluation | Sur huit tâches archivées, le JSON plat atteint 4/8 contre 3/8 pour chaque format factorisé. Les coûts et citations diffèrent. |
| [280](https://github.com/Antoine310/scientist_parseur/pull/280) | Catalogue | Publier les références des preuves OpenTitan avec les prémisses propres à chaque taille. |
| [281](https://github.com/Antoine310/scientist_parseur/pull/281) | Protocole | Comparer RTL complet, recherche et preuves sur les seules tâches communes. Isoler les cas à information asymétrique. |
| [282](https://github.com/Antoine310/scientist_parseur/pull/282) | Évaluation | Les trois modalités donnent 3/4 sur les questions communes. Les tokens d’entrée sont mesurés sur sept essais par modalité. |
| [283](https://github.com/Antoine310/scientist_parseur/pull/283) | Contrôle | Le rejeu du diagnostic retrouve 19 réponses exactes insuffisamment étayées et 15 affirmations sans information sur 45 sorties. |
| [284](https://github.com/Antoine310/scientist_parseur/pull/284) | Protocole | Isoler deux facteurs, la contrainte de citation et le guidage de l’abstention. |
| [285](https://github.com/Antoine310/scientist_parseur/pull/285) | Évaluation | Les quatre conditions donnent 2/4 réponses exactes étayées sur les tâches étayables. Le guidage ajoute 424 tokens par série. |
| [286](https://github.com/Antoine310/scientist_parseur/pull/286) | Interface | Distinguer zéro, métrique absente, fiche absente et garde incompatible. |
| [287](https://github.com/Antoine310/scientist_parseur/pull/287) | Contrôle | Comparer valeur, type, provenance et statut entre Python, CLI et MCP. |
| [288](https://github.com/Antoine310/scientist_parseur/pull/288) | Banc | Tester plusieurs fenêtres du filtre synchrone et conserver les cas négatifs sur la chronologie. |
| [289](https://github.com/Antoine310/scientist_parseur/pull/289) | Formel | Reprendre l’induction uniquement sous les hypothèses du filtre synchrone et du reset initial. |
| [290](https://github.com/Antoine310/scientist_parseur/pull/290) | Catalogue | Séparer observation, induction et témoin dans les neuf entrées du filtre. |
| [291](https://github.com/Antoine310/scientist_parseur/pull/291) | Provenance | Vérifier qu’une valeur transférée conserve son type et son pointeur dans l’archive d’origine. |
| [292](https://github.com/Antoine310/scientist_parseur/pull/292) | Expression | Composer les conversions de littéraux étape par étape en vérifiant largeur et signe intermédiaires. |
| [293](https://github.com/Antoine310/scientist_parseur/pull/293) | Expression | Suivre les bits à travers conversions et concaténations. Préserver le refus des indices dynamiques hors contrat. |
| [294](https://github.com/Antoine310/scientist_parseur/pull/294) | Priorité | Deux écritures distinctes peuvent produire le même Q. Conserver leur identité et le refus lorsque reset et horloge changent ensemble. |
| [295](https://github.com/Antoine310/scientist_parseur/pull/295) | Transfert | Le transfert historique à CVA6 couvre 50 concaténations sur 51. L’inversion restante explicite la frontière du contrat. |
| [296](https://github.com/Antoine310/scientist_parseur/pull/296) | Protocole | Conserver le refus d’index de prim_count dans le dénominateur des deux vues dérivées. |
| [297](https://github.com/Antoine310/scientist_parseur/pull/297) | Évaluation | Le rejeu des réponses donne 4/8 en RTL et 2/8 pour chaque vue dérivée. L’une des deux réussites dérivées est une abstention correcte sur vue refusée. |
