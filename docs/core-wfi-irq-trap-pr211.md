# Réveil WFI, interruption externe et reprise par MRET

Les deux images de cette expérience ont la même autorisation locale `mie[11]` et diffèrent d'un mot qui prépare le bit global `mstatus.MIE`. Les deux images entrent dans WFI et se réveillent cinq cycles ungated après le premier échantillon de sommeil. Le réveil brut est observé avant le pending enregistré.

Avec le bit global ouvert, les deux profils de bus acquittent la source 11 le cycle suivant le réveil. Ils observent un fetch du handler à `0x200` après cet acquittement. Le handler écrit les signatures `mcause=0x8000000b` et `mepc=0x12c`. Cette adresse suit le WFI à `0x128`. Il reprend via MRET sans modifier mepc, puis le programme écrit 22 à `0x44`. Le journal rapproche une réponse à `0x12c` après les signatures du handler et avant l'écriture finale.

Avec le bit global masqué, les deux profils se réveillent avec pending mais restent sans demande qualifiée ni acquittement. Ils écrivent la signature finale 22 et ne produisent aucune des deux signatures du handler. L'oracle architectural couvre les deux programmes dirigés et un événement d'interruption au point de reprise de WFI. L'oracle temporel vérifie séparément les cycles sans horloge gated, les transitions d'état, la ligne externe et l'acquittement. Les fetchs spéculatifs et la retraite des instructions restent distincts.

Quatre essais Verilator 5.040 concordent. Les douze essais relatifs aux exceptions, à l'interruption externe et au réveil des jalons #207, #208 et #210 ont été revérifiés sur le même binaire. Deux tests ciblés et 3 818 tests Python réussissent, dix sont ignorés.
