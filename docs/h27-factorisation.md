# H27 · Conditions et citations à contenu constant

Départ [#576 certifiée](https://github.com/Antoine310/scientist_parseur/pull/576#issuecomment-7878214545)
à `e08eab484515443f8db786052a2761f181609b7e`. Mesurer le coût d’une
représentation que l’on peut développer sans le RTL. Aucun gain présumé.
Ne changer ni le compilateur historique, ni les statuts, ni la sélection
des témoins. Aucun accès aux corrigés de la réserve, aucune inférence.

## A · Critères avant génération

Retrouver les **deux** reçus de [H20](h20-processus.md), leurs empreintes
et tous les messages. Pour les huit circuits publics et les trois blocs
CVA6, conserver intégralement A fichier numéroté, B ciblé et R équations
et lignes ou repli. La question et les hypothèses restent communes. La
nouvelle vue F associe chaque valeur et sa ligne sous une seule condition,
dans l’ordre de priorité. Inclure la légende dans le coût. Aucun raccourci
choisi en fonction du gagnant. Garder les deux replis casez identiques à R.

Le témoin est le message R exact produit par H20, antérieur à F. Exiger
un lecteur indépendant sans RTL, capable de développer F vers R octet
pour octet, y compris les parenthèses, citations et l’ordre des sorties.
Rejeter perte, troncature, substitution de ligne, changement de valeur
ou de priorité. Vérifier également l’identité de toutes les références
A et B. Reprendre les oracles H20 pour les équations ainsi récupérées.
Rien dans ce contrôle n’établit que le modèle saura lire la notation.

Publier les tokens cl100k_base par message complet, totaux séparés par
panel, économies, ex æquo et surcoûts contre B et R. Mesurer temps de
construction, lecture et taille en octets. Séparer les mesures variables
des empreintes déterministes. Les trois blocs CPU sont rétrospectifs.
Les variantes appariées ne sont pas indépendantes.

## B · Changement d’échelle

Sur les deux configurations H25, conserver les 428 processus et 8 020
écritures, y compris les 298 refus du parcours H26. Mesurer les coûts
d’une demande isolée et groupée à contenu constant, avec et sans partage
du contexte de contrôle et des citations. Vérifier les clés, la provenance,
les actions, les limites et la reconstruction sans accès implicite.
Séparer le coût de sélection de celui de la représentation. Décrire les
besoins révélés par les essais avant de figer les benchmarks H28.

### Témoin et lecteur avant compactage

Le rejeu du contrat f34ac88 retrouve les empreintes des reçus H20
`547244f29a72d50622739ac79d6e04c548e443a426b5b362c86477e20ef0082f`
et `bd089298cabd30293ab9eeea5cced3123f94baa3831a967f8f4bf579dedcc7cd`.
Le [lecteur autonome](../scripts/h27_expand.py) reçoit seulement le
message et l’empreinte publique du témoin R pour contrôler la restitution.
Il n’accède ni aux corrections, ni aux équations de référence, ni au RTL.

Dans F, une ligne par sortie, les choix sont séparés par un point-virgule.
Une garde suivie de `=>` s’applique simultanément à la valeur et à la
ligne après `@`. Le dernier choix est inconditionnel. Une condition
interne à une valeur reste dans l’expression quand elle ne change pas
la ligne gagnante. Les deux replis restent du texte brut explicite.
