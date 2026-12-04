# PR194 — Consultation des résultats conditionnels de DECODE

L'édition v2 du catalogue associe un reçu de garde à chacune des 78 paires ouvertes dans #190. Les dispositions originales, les relations syntaxiques et les empreintes des paires sont conservées. Les 42 incompatibilités sous prémisses et les 36 paires avec témoins du modèle sont interrogeables séparément. Chaque reçu cite #192 ou #193, son indice, ses prémisses et le nombre de valuations. Le résumé lie par empreintes les rapports #190 à #193.

```bash
python -m rtlprep writer-pair-catalog core.writer-pair-catalog.json \
  --status unresolved --guard-status incompatible_under_premises --limit 5
```

Le même filtre est disponible dans l'argument MCP `guard_status` de `rtl_writer_pair_catalog`. Une édition v1 conserve sa consultation existante et signale que le filtre de garde est indisponible. Une édition v2 peut répondre avec une page vide quand la population demandée est effectivement vide. Les incompatibilités conditionnelles et les témoins ne modifient pas le statut `unresolved` ni les limites de portée sur l'atteignabilité, la priorité et la temporalité.

L'oracle indépendant confirme les 78 reçus et l'empreinte `fd2d5e70b99baea1131d8718d9a835a1d148c4641e47883ce48cc13d3e0c01e7`. Les douze réponses retenues concordent avec le rapport en API, CLI et MCP. Les éditions antérieures ont été rejouées. Seize tests ciblés et une suite Cloud de 3 768 réussites et dix ignorés passent. Ce jalon n'ajoute pas d'observations dynamiques ni de preuve solveur. CI et contre-audit à constater.
