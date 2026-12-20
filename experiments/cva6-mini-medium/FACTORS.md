# Comparaison des familles d’annotations

Cette expérience complète le protocole du README. Le modèle, les questions, les deux documents de départ, la configuration, les corrigés et la limite de sortie sont inchangés. Tous les contrôles sont rejoués dans la nouvelle campagne avec la tarification Flex. Chaque réponse est indépendante. L’ordre varie selon les sujets et les formats. Un seul tirage par combinaison. Les deux représentations restent les vues antérieures, avec choix humains pour la compacte.

## Conditions

- base et all reproduisent exactement les prompts du test initial.
- const donne les valeurs des champs de paramètres effectivement lus dans l’AST. Une partie est déjà explicitée dans le contexte commun.
- branch reprend les lignes des conditions statiquement décidées avec la valeur du test.
- bits donne les positions et recouvrements des champs d’union. Pour commit_stage, il n’y avait aucune entrée de cette nature. Pas de requête à vide.
- guard présente les expressions des gardes dynamiques simplifiées, rattachées à leurs lignes.
- writes regroupe les affectations par processus et cible, sans réduction par valeur de configuration ni ajout des gardes. Les grands case sont regroupés et les sources sont abrégées si nécessaire.

Ces textes isolent l’information présentée au modèle. Certains calculs restent interdépendants, notamment la propagation de constantes et la suppression de branches. Le texte complet original relie les gardes aux écritures. Il ne correspond donc pas à la concaténation des cinq textes. Le test mesure la contribution d’une annotation seule par rapport au témoin. Il ne mesure pas ce que son retrait coûterait dans l’ensemble.

## Reproduire sans appel au modèle

Après les étapes du README, exécuter dans le même répertoire

```sh
python isolate.py
python factors.py
python -m pytest -q test_ablation.py
```

Le condensat, la vérification des prompts, la limite budgétaire et les tests se font localement. Les entrées au modèle ne contiennent pas le corrigé. Les tests simulent les appels. Seul le workflow ponctuel appelle le modèle. Il refuse un fichier de requêtes modifié et réserve une borne sur les tokens avant de lancer un appel. Cette borne combine le maximum du contexte témoin mesuré par fichier, le nombre d’octets du supplément, une marge et le plafond de sortie. Le plafond de la première série est de 2,45 USD estimés. Le coût est calculé d’après les compteurs d’entrée, de cache et de sortie pour le niveau de service vérifié. Les résultats s’alignent par identifiant de question et format, indépendamment de l’ordre de retour.
