# CVA6 · comparaison comportementale de quatre entrées

Pilote distinct de la CLI. Les douze questions en français portent sur les modules entiers decoder et commit_stage de [CVA6](https://github.com/openhwfoundation/cva6/tree/742dc82a0c706e0a3bfb98b709fd3ee06d50d12a), configuration cv64a6_imafdc_sv39. Un essai par combinaison question × format. Niveaux 1 à 6 fixés par construction, sans calibration de difficulté. Les exercices de programme et de file ont un modèle externe explicite. Le banc simule les modules et ce modèle, sans simuler le processeur complet.

Les deux .txt sont les vues d'effets précédemment rédigées avec intervention humaine, pour une lecture binaire. Les sources amont et leurs licences sont indiquées en tête de ces fichiers. Seule l'annexe est générée automatiquement. enrich.py parcourt l'AST sémantique de slang, élimine des branches constantes et regroupe les écritures et les champs. Les grands case sont résumés, les boucles ne sont pas déroulées par l'analyse. La présentation est partielle et ne prouve aucune équivalence globale. harness.py matérialise les types et la configuration pour cette révision précise. Aucun vecteur, aucune question et aucune réponse dans l'analyse statique.

## Reproduction locale

Utiliser un dossier de travail vide avec une copie de ces fichiers. Python 3.12, pyslang 12.2.0, paquet verilator 5.48.1 avec le répertoire de son exécutable dans PATH, g++, make et pytest. fetch_sources.py télécharge exclusivement les fichiers publics épinglés et vérifie leur empreinte. Les autres étapes locales fonctionnent hors ligne.

```sh
python fetch_sources.py
python enrich.py
python assemble.py
sha256sum trials.json
python oracle.py
sh sim.sh > sim.out
python oracle.py sim.out
python -m pytest -q test_cases.py
```

SHA-256 de trials.json attendu pour le protocole initial

```
8b4c0503b3260718d43a70005fd5c03f5f44b79f22f71e9e191e35f9510a2c53
```

Le workflow ponctuel utilise les deux annexes gelées avant l'inférence et vérifie ce même condensat. Il ne charge ni le simulateur ni les corrigés. Ordre des formats équilibré par position sur les deux modules. Appels Responses indépendants, gpt-5.4-mini, effort medium, plafond de 8192 tokens de sortie, aucune correction sur le résultat du modèle. Les lignes PAIR_RESULT contiennent l'effort, la question, le format, la prédiction, les tokens en entrée, en sortie, au total, en cache, en raisonnement et le statut. Justesse stricte si la liste complète correspond au résultat Verilator. En complément, accord par position sur 107 entiers. Réponses non valides comptées en échec.
