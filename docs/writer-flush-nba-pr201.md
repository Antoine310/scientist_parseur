# Dernière écriture de FLUSH_WB et valeur échantillonnée

Le contrat rapproche la matrice #200, le registre #197 et onze trajectoires Verilator 5.040 du contrôleur épinglé autonome. Chaque essai repart du reset et rejoint DECODE par horloge. Les erreurs de données et de fetch entrent directement dans FLUSH_WB. Les neuf autres essais passent par FLUSH_EX. Le banc pilote les ports et observe l'état sans le forcer.

Chaque essai lit les quatorze valeurs du modèle #200 au point de stabilisation avant le front et observe les valeurs D et Q de part et d'autre du même événement. La jointure exige les identités exactes, la sélection FLUSH_WB, le reset inactif et les quatorze valeurs attendues. Les signaux latched sont lus directement. En particulier, `data_err_q` reste vrai lors de l'échantillonnage qui suit le retrait de l'erreur de données externe. L'illégalité et la requête de débogage sont également distinguées de leurs sorties de transition.

Les onze observations concordent avec la valeur du modèle. Chaque dernier site possible dans la matrice #200 est représenté. Les trois retours mret, uret et dret prédisent trois pointeurs distincts et le même encodage XRET_JUMP. L'essai WFI distingue WAIT_SLEEP de DBG_TAKEN_IF selon la requête de débogage, qui est pilotée après l'entrée dans FLUSH_WB. L'empreinte est `093c658db1a87a318f86a3aa524637bfda6264a387629a22968ae1d161cdee0e`.

Les pointeurs de dernière écriture proviennent du modèle combinatoire et le D/Q du banc réel. Les trajectoires sont des témoins du module avec ports pilotés. L'atteignabilité CPU et les validations ISA, X/Z et formelles de chaque trajectoire restent ouvertes. Les archives conservent les preuves antérieures #199 et #200 avec leurs périmètres respectifs.

Deux tests ciblés et 3 791 tests Python réussis, dix ignorés. Les neuf modes précédents du banc partagé ont aussi été revérifiés.
