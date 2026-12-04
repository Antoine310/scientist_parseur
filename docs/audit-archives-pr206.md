# Rejeu indépendant des archives #191 à #205

L'outil `scripts.audit_rtlprep_archives` conserve le contre-audit exécuté pendant la campagne. Il lit les deux ZIP du run GitHub, vérifie leurs SHA-256 et CRC, réconcilie les empreintes des rapports et refait les comparaisons depuis l'AST, les journaux Verilator, les VCD et les sources relues au commit exact. Il n'appelle pas les producteurs des rapports pour générer les observations attendues.

Le certificat permanent de la PR donne les identifiants des deux archives et leurs empreintes. Il faut récupérer le ZIP brut de chaque archive, ainsi que le commit de tête dans le clone local. À partir de #195, le rejeu demande aussi le répertoire `official_sources` du corpus #65, que les scripts de référence peuvent recréer à partir des sources épinglées.

```bash
python -m scripts.audit_rtlprep_archives \
  NUMERO_PR SHA_TETE \
  scientifique.zip sha256:EMPREINTE_SCIENTIFIQUE \
  formel.zip sha256:EMPREINTE_FORMELLE \
  --official-source-root chemin/vers/official_sources
```

Le JSON de sortie contient les faits reconstruits. Les métadonnées GitHub du run, les 50 verdicts, la tête, la base et l'arbre du merge de test restent vérifiés avant publication du certificat permanent. Le rejeu local ne modifie ni les rapports téléchargés ni les sources RTL.

La commande a été testée sur les archives réelles des #191, #194, #197, #200 et #202. Le délai de conservation des archives GitHub s'applique. Les commentaires conservent leurs identifiants et empreintes pour un rejeu ou une comparaison ultérieure.

## Provenance par expérience à partir de #216

Dans le JSON, `cpu` indexe les résultats par numéro de PR puis par nom de cas. Les branches et ECALL sont rejoués dans leurs contrats OBI d'origine, puis comme expériences d'événements ID dans #212. Une même étiquette peut donc apparaître avec des observables distincts. L'audit recalculait déjà les comparaisons des deux campagnes, mais le dernier résultat remplaçait le précédent lors de la sérialisation.

Le rejeu local de l'archive de campagne assemblée sur #215 conserve les 44 entrées attendues dans dix expériences CPU. Les huit rapprochements ISA de #214 et les deux rapprochements ISA du diviseur sont conservés dans leurs rubriques propres.
