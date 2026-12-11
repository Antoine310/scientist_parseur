# Notation appariée des campagnes agents

Chaque question porte un domaine, un type de réponse et une catégorie
déclarée avant exécution. `shared_rtl` contient les faits vérifiables avec
le RTL commun. `archived_result` mesure l'accès à des observations ou
preuves archivées. `unanswerable` contient les inconnus dans le périmètre
fourni. Les trois catégories ont leurs propres dénominateurs.

`rtlprep.agent_campaign.schedule` propose un cycle de six ordres des
conditions. Le comparateur exige chaque combinaison question, répétition
et condition, avec une seule identité de modèle et de configuration.
L'empreinte du paquet et les comptes de tokens accompagnent le relevé.
Une troncature ou une erreur reste dans le dénominateur avec le statut
d'exécution séparé. Toute ligne manquante ou répétée invalide le panneau.

La sortie donne les réponses exactes, celles soutenues par citation dans
leur condition, les abstentions, les types invalides et les réponses non
soutenues sur les inconnus. Les tableaux appariés comptent gains et pertes à
cas et répétition identiques. Les comptes sont descriptifs. Une répétition
sur une même question conserve sa dépendance à la question et au modèle.
Les tests de ce jalon utilisent des contrôles synthétiques préarrangés et
n'estiment aucun effet empirique.
