# Preuve locale du grant simultané à la première réponse d'un load fractionné

Le banc #235 conserve les deux configurations sources et les trois profils à l'offset 3. Un choix symbolique autorise le deuxième grant au front de la première réponse ou le laisse se produire plus tard. Il n'y a pas d'erreur et l'ordre des deux réponses est conservé. La preuve vérifie le protocole local avec le LSU officiel et son adaptateur OBI. Dans le cas simultané, le compteur reste à un, le buffer capture le premier mot et la transition rejoint la phase d'attente de la seconde réponse.

SBY/Z3 prouve les invariants et le résultat final par induction avec des mots de réponse symboliques. Trois traces de couverture montrent un premier retour et un second grant simultanés, un front d'attente ultérieur et la valeur reconstituée. Le moniteur mutant prend l'octet du premier mot dans le second mot. Son scénario impose le chevauchement et SBY produit un contre-exemple. L'oracle relit les ports du LSU et vérifie le même compteur avant et après le front commun. Le mode sériel #235 a également été rejoué sans changement de son contrat.

Le banc représente un accès isolé avec deux battements. L'atteignabilité exacte sur le cœur, les erreurs OBI, la concurrence entre instructions et l'observation du retrait gardent leurs propres contrats.
