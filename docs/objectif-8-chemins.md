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

## Résultats et périmètre

| Configuration | Ports de départ | Deux ports | Trois ports | Quatre ports |
|---|---:|---:|---:|---:|
| CV32E40P | 782 | 693 | 617 | 883 |
| Dont au moins une affectation intermédiaire | — | 327 | 493 | 860 |
| CVA6 RV64 | 4 108 | 2 191 | 1 615 | 1 120 |
| Dont au moins une affectation intermédiaire | — | 552 | 660 | 591 |

Chaque chemin est une suite orientée de ports et de sites intermédiaires.
Deux affectations alternatives entre les mêmes ports comptent séparément.
Les deux directions de recherche restituent les mêmes suites physiques,
comptées une seule fois. La première colonne inclut les 965 exclusions
conservées comme points de départ isolés. Les chemins plus longs sont
des candidats structurels. Les conditions peuvent être incompatibles
et des écritures peuvent intervenir à des cycles différents.

Le moteur joint directement les identités de symboles ou l'intersection
des sites lus et écrits dans v3. Le contrôle utilise les paires historiques
issues de crossings et chains, puis les compose par longueur et vérifie
chaque requête par port dans les deux sens, par pages de sept. Il compare
également les faits restitués à v3. Six requêtes MCP et deux CLI ciblées.
L'archive rtlprep-rq-port-paths contient résumés et exemples. Elle ne
duplique pas les instantanés de rtlprep-rq-nba-decisions.

## Utilisation

Vérifier le SHA-256 de l'instantané v3 contre le certificat. Exemple CVA6.

```sh
python -m rtlprep.signal_context cva6-rv64.json "$SHA256" --paths commit_ack_o --kind port --instance cva6.commit_stage_i --depth 3
python -m rtlprep.signal_context cva6-rv64.json "$SHA256" --paths commit_ack_i --kind port --instance cva6.issue_stage_i.i_scoreboard --direction upstream
python -m rtlprep.signal_context cva6-rv64.json "$SHA256" --stdio
```

En MCP appeler `rtl_port_paths`. En Python utiliser `PortPaths(view).query`
avec un SignalContext. Par défaut le nom désigne le signal parent.
Le filtre instance cible l'enfant. Les homonymes restent distincts.
Le statut matched ou ambiguous porte sur l'identité de départ.
Un résultat not_in_view ne prouve aucune absence. Chaque chemin contient
les clés [instance, slot] des ports et une liste via. null correspond au
symbole partagé. Une paire renvoie à facts dans la même page, y compris
les gardes et événements disponibles. Pour une NBA qualifiée, poursuivre
avec rtl_nba_decision dans le même instantané.

Les préfixes incluent le port de départ. Le parcours en largeur compte
de 1 à 8 ports, 4 par défaut. Les suites sont toujours affichées du
producteur au consommateur. Les compteurs extensions et blocked_returns
concernent l'extrémité explorée. Une extension disponible à profondeur
maximale indique un chemin potentiellement plus long. truncated signale
le plafond de 4 096 préfixes par requête. Affiner alors le filtre.
Suivre next_offset en conservant les autres paramètres. La page est
bornée à 50 chemins et 256 Kio en JSON canonique. Le statut budget
signale un préfixe trop volumineux. Hors contrat, les traversées via
plusieurs affectations locales consécutives, la propagation par gardes
seules, la preuve d'influence et les latences.
