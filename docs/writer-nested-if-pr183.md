# PR183 — Composition du case avec un if scalaire

Le contrat reprend les 194 paires ouvertes de la #182. Il demande que la seconde écriture soit directe dans un bras d'un `if` immédiatement sous le case de tête. La première doit être directe avant le case ou avant le `if` dans le même bras. Les préfixes sont vérifiés sans appel opaque ni transfert de contrôle. Les deux écritures sont liées à la même déclaration cible et les valeurs binaires sont évaluées à deux points explicites, le sélecteur au case et les scalaires au `if`.

| Paires de lignes | Case | Prédicat au if |
| --- | --- | --- |
| 285–338 | RESET | `fetch_enable_i == 1` |
| 285–350 | BOOT_SET | `debug_req_pending == 1` |
| 285–353 | BOOT_SET | `debug_req_pending == 0` |
| 285–918 | FLUSH_EX | `data_err_i == 1` |
| 285–1146 et 1121–1146 | XRET_JUMP | `debug_single_step_i && ~debug_mode_q` |
| 285–1238 | DBG_FLUSH | `data_err_i == 1` |

L'oracle indépendant confirme sept paires et l'empreinte `593666ad577845ddc855e16307d084330913af8a45c5f00380a22e81431104f1`. Il vérifie 18 valuations scalaires avec le bon code de case sur les sept paires. Parmi les 187 paires ouvertes, 186 restent hors de cette forme et 285–958 est refusée faute d'identité établie du paramètre d'instance `COREV_CLUSTER`. Les motifs antérieurs restent dans le rapport. Le périmètre cumulé atteint 15 des 202 paires de la #181.

Le banc du véritable contrôleur observe un vecteur de six valeurs de contrôle et la valeur suivante sur chacun des douze essais. Le debug mode et le sélecteur sont forcés par le banc externe, avec les autres stimuli explicites. Le rejeu confirme 72 observations de contrôle et douze valeurs suivantes. Le preneur du bras, la valeur finale observée et l'atteignabilité du processeur sont des notions distinctes. Les effets des autres écritures, l'atteignabilité, la temporalité, X/Z et la priorité générale restent ouverts. Ce jalon ne change ni les sources épinglées ni l'union historique.

Rejeu Cloud avec Verilator 5.055, 21 tests ciblés et suite complète de 3 727 réussites et 10 ignorés. Le scénario de la #182 a également été rejoué sur le banc étendu, avec 32 sélections et 23 valeurs suivantes concordantes. La CI avec Verilator 5.040 et son contre-audit restent à constater. Le contrat exhaustif sur ce domaine binaire ne s'appuie sur aucun nouveau verdict solveur.
