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
