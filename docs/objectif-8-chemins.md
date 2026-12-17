# Q3 — Chemins intermodules orientés

## Contrat et oracles avant implémentation

Conserver les instantanés v3 de la #441. Rechercher un signal parent
ou un port enfant par nom, conserver les candidats et permettre un filtre
par instance. Étendre en amont et en aval. Entre deux traversées, accepter
soit le même symbole dans la même instance, soit une affectation physique
identifiée comme lectrice puis écrivaine par les deux raccordements.
Aucun raccordement par ressemblance textuelle. Préserver les variantes
de site, les refus et les ambiguïtés. Les chemins simples ne répètent
aucun port. Signaler les limites de profondeur, de volume et les retours.
Aucune influence, faisabilité, valeur ou durée ne découle de ce parcours.

- CV32E40P. fs_off_o dans cs_registers_i puis fs_off_i dans id_stage_i
  et decoder_i. Lignes 980 et 618 de rtl/cv32e40p_core.sv puis 1051
  de rtl/cv32e40p_id_stage.sv. Deux symboles partagés successifs.
- CV32E40P. csr_rdata_o puis csr_rdata_i puis regfile_alu_wdata_fw_o
  aux lignes 978, 840 et 864 du cœur. Le second lien passe par
  rtl/cv32e40p_ex_stage.sv ligne 222 sous csr_access_i.
- CVA6. commit_ack_o vers commit_ack_i puis i_scoreboard.commit_ack_i.
  Lignes 1168 et 973 de core/cva6.sv puis 221 de core/issue_stage.sv.
  Exclure les ports homonymes raccordés à commit_ack ligne 1229.
- Réconcilier toutes les paires avec native_twoports puis les chemins
  jusqu'à quatre ports, dans les deux sens, par composition indépendante.
  Vérifier pagination, retours, homonymes et limites. Les oracles RTL
  manuels restent ciblés, les rapports partagent une élaboration.
