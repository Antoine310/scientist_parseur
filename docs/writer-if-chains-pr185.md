# PR185 — Suite de lectures scalaires dans le contrôleur

Le contrat examine les 101 paires ouvertes de la #184. Il exige une première écriture directe avant le case de tête et une seconde écriture sous deux ou trois `if` scalaires directs. Les deux écritures visent la même déclaration. Chaque condition possède son propre pointeur et son propre point de lecture. Même si deux conditions lisent le même signal, les valeurs à deux sites restent deux coordonnées tant qu'une relation n'a pas été établie.

| Seconde écriture | Bras du case | Lectures dans l'ordre |
| --- | --- | --- |
| 381 | SLEEP | réveil vrai, demande de debug vraie |
| 384 | SLEEP | réveil vrai, demande de debug fausse |
| 460 | DECODE | branchement non pris, erreur de données |
| 478 | DECODE | branchement non pris, absence d'erreur de données, échec de fetch |
| 925 | FLUSH_EX | absence d'erreur de données, EX valide |

Cinq paires sont qualifiées et 96 restent ouvertes, dont deux avec des gardes composées dans DBG_FLUSH. L'oracle source vérifie 24 valuations des lectures scalaires, chacune liée au code du case. L'empreinte est `56a88e839d5172977e8240fdd0a8cde1884bffb6605a8976dee483bb0f36993f`. La relation logique entre `wake_from_sleep_o` et `debug_req_pending` reste distincte de ce modèle par sites. Les obligations concernant les valeurs non binaires, les écritures indirectes, les valeurs entre cycles et l'atteignabilité du processeur sont conservées.

Le vrai contrôleur a été simulé avec Verilator 5.040 et dix essais dirigés. Le journal vérifie 90 observations de contrôle, 20 effets observables et dix prochaines valeurs. Dans DECODE, l'acquittement d'erreur et la sauvegarde CSR distinguent deux cas qui produisent la même valeur suivante.

Yosys SAT prouve sur une fixture combinatoire binaire l'accord entre les cinq chemins et des équations séparées. La fixture établit aussi l'exclusion mutuelle de deux couples de chemins et détecte un mutant qui permet le chemin d'échec de fetch malgré une erreur de données prioritaire. Le témoin fixe `select_i=1`. Le résultat ne porte que sur la fixture.

Les 29 tests ciblés passent. La suite Cloud donne 3 735 réussites et 10 ignorés. Les scénarios hérités ont été rejoués avec Verilator 5.040. Les sources officielles, les dénominateurs et les observations attendues antérieures restent intacts. La CI et le contre-audit restent à constater.
