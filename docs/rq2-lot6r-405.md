# 6R — Chaînes de références et branches d'écriture

Contrat fixé avant mesure. Dénominateur inchangé des affectations #391, par instance et ordinal du recensement. Restreindre les producteurs à une cible entière physique de type NamedValue, dans le corps, avec déclaration variable ou net locale. Pour chaque consommateur physique du corps, relever les références NamedValue du sous-arbre droit. Lier par identité de symbole élaboré dans une instance, jamais par orthographe seule. Garder tous les producteurs correspondants, même multiples ou cycliques. Mesurer les chemins simples de deux arcs (trois sites distincts) sans dérouler les boucles.

Pour chaque écriture physique du corps, relever les branches if et else #392 dont le sous-arbre contient cette écriture. Contrôle indépendant par inclusion des plages physiques de l'action et de l'affectation. Signaler les désaccords. L'absence de lien n'établit aucune indépendance. Les case, événements, priorités, alias, traversées de ports, appels implicites, effets de bord, sélections de cible et états antérieurs restent hors contrat.

Oracle synthétique avant exécution. Pour a=b, b=c, c=a, b=d, attendre les arcs 0→2, 1→0, 2→1 et 3→0, quatre chemins simples à deux arcs. Deux symboles distincts de même nom ne doivent jamais être reliés. Un retour immédiat au premier site ne constitue pas un chemin simple.

## Résultats locaux

| Configuration | Corps physiques / affectations | Cibles entières locales | Arcs | Chemins simples de deux arcs | Écritures avec branche concordante | Liens de branche | Désaccords |
|---|---:|---:|---:|---:|---:|---:|---:|
| CV32E40P | 3800/4169 | 2833 | 2768 | 2115 | 1731 | 3809 | 114 |
| CVA6 RV64 | 19644/21771 | 6861 | 11856 | 26402 | 4699 | 9782 | 6 |

Chaque clé de items est une instance. targets associe ordinal d'écriture et ordinal de déclaration. reads contient les déclarations locales référencées à droite, dédupliquées, y compris les indices. edges relie producteur candidat et consommateur. guards conserve écriture, ordinal de condition et branche yes ou no. disagreements conserve séparément les candidats physiques et les appartenances AST, sans admission. Les 120 cas présentent des actions répétées aux mêmes positions. Ne pas choisir arbitrairement la plus proche. Les 369 et 2127 exclusions physiques persistent, même quand une autre vue récupère des macros.

Une première version traitait la dernière instance après retour du recensement. Elle a donné 6860 cibles RV64, puis 6861 après capture anticipée du symbole dans i_scoreboard. Le contrôle a échoué et la première mesure est invalidée. Désormais toute résolution se termine au dernier ordinal de chaque instance avant libération de la compilation. Deux exécutions finales à assertions actives produisent les mêmes octets. La fixture Slang vérifie que les deux voies generate restent séparées et que les branches répétées restent en désaccord.

Rejouer les étapes rq-native-census, rq-native-writes et rq-native-branches du workflow CVA6, puis rq-native-chains. Le graphe ne prouve ni transport de valeur ni ordre temporel. Un chemin à deux arcs peut même associer des branches incompatibles. Le coût LLM reste à mesurer.
