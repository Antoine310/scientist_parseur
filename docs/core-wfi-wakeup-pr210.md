# Réveil WFI du cœur sous masque global actif

Deux images du cœur CV32E40P de référence diffèrent dans la configuration de la source externe `mie[11]`. Le bit global machine reste désactivé dans les deux cas. Chaque image écrit un marqueur à `0x4c`, puis exécute WFI. Le banc observe le signal de sommeil et déclenche la source externe 11 au cinquième cycle après le premier échantillon de sommeil. Le profil de bus est direct ou avec attentes.

| Autorisation locale | Observations dans les deux profils de bus |
| --- | --- |
| Source 11 autorisée | Cinq cycles sans front sur l'horloge gated. Le réveil brut précède l'enregistrement du pending. Le contrôleur suit SLEEP → FIRST_FETCH → DECODE. Le programme écrit 22 à `0x44`. |
| Source 11 masquée | Le sommeil couvre 26 échantillons, dont 21 avec la ligne externe haute. L'horloge gated reste arrêtée jusqu'à la borne du banc. Seul le marqueur initial a été accepté. |

Le banc observe séparément le niveau externe, le réveil brut, le pending enregistré, la demande qualifiée et l'acquittement. Les deux profils autorisés au réveil n'observent ni demande qualifiée ni acquittement. Les deux profils localement masqués ne sortent pas du sommeil sur la fenêtre mesurée.

L'oracle est dirigé sur les deux images et les transitions du contrôleur épinglé. Il tient compte des cycles sans horloge gated uniquement lorsqu'ils sont confirmés par le journal sur l'horloge ungated. Les signatures sont des observations de bus. L'expérience ne fixe pas une obligation de sommeil WFI pour les autres configurations, ni une preuve de timing physique de la porte d'horloge.

Quatre essais Verilator 5.040 et les vingt essais hérités réussissent sur le même binaire. Deux tests ciblés et 3 816 tests Python réussissent, dix sont ignorés.
