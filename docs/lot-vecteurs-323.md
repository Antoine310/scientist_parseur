# Transitions et conflits vectoriels après #322

Base f37082f852ca88259c0e60beff4ddd7499a1e844. Axes A/B/C/D/F/G/K.
Les 17 NBA et sept cibles de #318–319 restent la référence OpenTitan
par défaut sous SYNTHESIS. Les nouveaux reçus sont séparés. Aucune
promotion des six refus historiques. Même budget v1 et 50 jobs.

1. Frontières vectorielles. Dans prim_packer, pos_q sur 7 bits,
   stored_data et stored_mask sur 64 bits. Reset bas ou flush_done
   impose zéro. Sinon recopier respectivement pos_d, stored_data_next,
   stored_mask_next. Tester zéro, maximum et chaque bit isolé, refuser
   largeur incorrecte, valeur inconnue et énumération flush_st.
2. Sur les deux prim_flop de prim_count, le reset élaboré doit valoir
   0 puis 3, chaque d_i doit se retrouver dans q_o au front actif.
   Exiger la déclaration locale exacte, valeur et initialiseur concordants.
   Simuler les quatre mots et les deux resets. Pas de valeur de démarrage
   supposée avant reset.
3. Fixture de tranches [9:2]. Deux écritures [9:6], [7:4] du même
   processus partagent 6 et 7. Un autre processus écrit [5:2], donc
   intersection 4 et 5 avec la seconde seulement. Conserver un cas
   dynamique inconnu. Ne pas attribuer une priorité entre processus.
4. Contrôle temporel. Deux gardes indépendantes pour les deux premières
   écritures. Sur un témoin sans concurrence externe, simuler les quatre
   combinaisons et vérifier que la dernière écriture active gagne sur
   l'intersection. Les autres bits restent préservés ou écrits selon le cas.
5. Transfert sans spécialisation sur cv32e40p_apu_disp, révision
   b353438ff469c030c89f6804f3b24a2852880e8b. Deux adresses 6 bits et
   apu_lat sur 2 bits parmi cinq cibles. Reset à zéro, copie des deux
   adresses suivantes, maintien de la latence sauf valid_req. Comparer
   aux signaux stabilisés de l'unité réelle. Aucun résultat global CPU.

Contrôle négatif supplémentaire avant #325. Dans le processus de dyn,
écrire aussi le bit 0. La paire avec dyn[selector] reste indéterminée.

Plan de stimulation #327. Après initialisation, balayer les 64 adresses,
latence égale aux deux bits faibles. À chaque tour, requête non accordée,
requête accordée, seconde adresse complémentaire à latence zéro,
tentative sur file pleine puis reset asynchrone. Sans retour ni dépendances.
Attendre valid_req sur les trois premières étapes, ancien mot en attente
après la troisième, maintien à la quatrième, zéro à la cinquième. La
latence est capturée même sans accord. Vérifier séparément les frontières
internes et les sorties des trois registres. Stimuli locaux, sans hypothèse
de conformité au protocole d'un système complet.

## Revue A–K et sorties du lot

| Axe | Résultat et limite |
| --- | --- |
| A | Entrées identifiées par configuration et pointeurs. Les six refus scalaires de #319 demeurent. |
| B | Modèles conditionnels de cinq mots OpenTitan sur une vue séparée. flush_st reste hors domaine. |
| C | Sources des resets liées aux deux déclarations élaborées. Coordonnées déclarées des tranches, inconnues conservées. |
| D | Ordre limité à la liste directe. Pas de priorité entre processus, ni de clôture de PR65-PATH-01 ou PR31-EVENT-01. |
| E | Unité APU autonome. Ni exécution CPU complète ni qualification supplémentaire de RVFI. |
| F | 564 frontières calculées, 16 observations de prim_flop, 1 024 transitions du témoin et 960 valeurs APU simulées. Aucune nouvelle preuve formelle. |
| G | Le même compilateur de mots traite OpenTitan et CV32E40P. Le transfert des conflits reste à tester sur IP. |
| H | Contrat MCP de #322 inchangé. Les nouveaux reçus restent hors des réponses. |
| I | Aucun essai agent. Selon la directive #304 révisée, comparer par capacité sans priorité de fournisseur. |
| J | Inversion synthétique de priorité, aucune conclusion de sécurité. |
| K | Rejeu par les cinq étapes Validate du workflow, ZIP séparés et certificats sur les PR après audit. |

Les modèles supposent les données connues et stables à l'activation.
Les adresses suivantes de l'APU sont échantillonnées, sans reconstruction
générique des cônes combinatoires. Les simulations n'établissent ni
l'exhaustivité des états ni l'absence de pilotes non sérialisés.
L'inventaire #325 compte les sites NBA explicites dans le périmètre v1.
Une paire disjointe porte sur ces deux sites uniquement. Aucune inférence
d'absence sur les alias, les écritures bloquantes ou les tâches appelées.

### Suites proposées

1. Mesurer les refus de coordonnées sur les IP épinglées, y compris les
   sélecteurs variables et les concaténations. Conserver les bases inconnues.
2. Sur les cas fréquents, calculer des ensembles de bits possibles et
   certains puis vérifier les intersections par énumération indépendante.
3. Relier gardes et faisabilité des conflits avec des témoins ou des
   preuves locales, sans introduire d'ordre interprocessus.
4. Exposer via MCP les reçus de mots et les refus. Réserver avant diffusion
   des cas indépendants pour comparer RTL brut, index et MCP à budget égal.
