# Contrôle de capacité avant comparaison

La campagne #249 a produit 0/7 dans les trois conditions. Le contrôle
`benchmarks/agent_calibration_v1.json` isole huit questions unitaires
courtes avec valeurs attendues définies avant exécution. Il mêle lecture
littérale, expressions RTL et abstention quand une durée n'est pas donnée.

Chaque question utilise une session indépendante et un schéma typé
admettant toujours `null`. La réponse est exacte si la valeur et son type
coïncident. Une sortie tronquée reste incomplète. Le seuil exploratoire
déclaré pour passer à un nouvel essai est sept réponses exactes sur huit
et aucune erreur sur les deux abstentions attendues. Ce seuil est une
condition de réussite pour ce lot de contrôles, avec une portée limitée
aux questions publiées.

Le Qwen2.5-Coder-0.5B Q4_K_M déjà utilisé donne **3/8** et une réponse
non soutenue sur le délai physique. Le modèle a bien produit des réponses
variées en session courte, y compris un entier exact, un booléen et
`null`. Le résultat de #249 est conservé. Le reçu compact contient les
réponses brutes, la consommation de tokens et l'empreinte du questionnaire.
Aucun gain de la condition MCP n'est estimé par ce contrôle.

Démarrer le [serveur local épinglé](local-agent-pilot-results.md) avec un
contexte de 4 096 et une seule session. Puis exécuter :

```sh
python -m scripts.run_agent_calibration_pr250 --model /tmp/model.gguf --out /tmp/agent-calibration.json
```
