# 6Z — Ordre local des écritures

Dénominateur avant mesure. Toutes les paires non ordonnées de sites #405 qui ciblent la même déclaration entière dans le même processus connu #393. Garder les autres cibles hors de ce dénominateur. Un bras yes et un bras no de la même condition #405 ou #406 signalent une exclusion pour une seule évaluation, y compris si la condition est réévaluée plus tard.

Qualifier une priorité locale uniquement pour deux affectations bloquantes immédiatement adjacentes, enfants directs du même begin/end séquentiel. Vérifier l'ordre par les bornes #391 et le séparateur point-virgule dans les octets source. Le second site écrit après le premier si la séquence effectue ces deux écritures. Cela ne qualifie ni la dernière valeur du processus ni les effets des autres processus. Les NBA, le parallélisme, les instructions intermédiaires et les ordres inconnus restent séparés.

Fixture avant exécution. Deux affectations successives de x avec = suivies de deux alternatives if/else donnent six paires, une priorité adjacente, une exclusion et quatre inconnues. Le même ordre textuel avec <= ne doit pas recevoir cette priorité.
