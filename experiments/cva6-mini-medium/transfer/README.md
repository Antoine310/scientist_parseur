# Vérification sur six autres modules

Ces 24 questions sont distinctes des 12 questions initiales. Elles ont été définies avant d’observer les scores de l’expérience d’isolation. Chacune comporte plusieurs situations ou cycles. Les mêmes lignes de données servent au texte des questions et au pilotage SystemVerilog. Les noms de sondes correspondent aux expressions évaluées par Verilator. La réponse attendue ne figure pas dans le texte envoyé.

Le code de calcul des annotations est inchangé. Le banc fournit les types et les paramètres des six nouvelles instances. Le contrôleur active DcacheFlushOnFenceI pour tester l’attente de l’acquittement. Le compteur Ibex est configuré sur 36 bits avec ProvideValUpd. Les autres instances utilisent cv64a6_imafdc_sv39. Les descriptions compactes sont des vues manuelles pour ces configurations. Les stimuli directs ne garantissent pas qu’un logiciel puisse provoquer chaque collision au sein d’un processeur complet.

Le groupe de contrôle comporte 96 appels (deux représentations avec ou sans l’annexe intégrale). Les 144 autres appels ajoutent une seule famille. Les groupes sont fixés avant les mesures. Les conditions sans information supplémentaire ne sont pas payées. Les écritures candidates sont une extraction partielle. Par exemple les incréments et décréments du tampon LSU ne sont pas des affectations simples. Il faut conserver le module pour interpréter les annotations.

Depuis ce répertoire, avec les dépendances décrites dans le README parent, placer le répertoire parent dans PYTHONPATH. Les deux variables PATH et PYTHONPATH doivent également permettre de trouver Verilator et pyslang.

```sh
export PYTHONPATH="..:${PYTHONPATH}"
python new_sources.py
python additional.py
python panels.py
sh sims.sh
python -m pytest -q test_more.py
```

Les modules supplémentaires de CVA6 viennent du même commit que l’expérience principale. ibex_counter.sv vient de lowRISC/ibex, commit b7dbf47a631d6b6485e3a06a8183d33dfc26c5d7, licence Apache-2.0. Les empreintes des fichiers amont figurent dans new_sources.py. Les fichiers de simulation et les réponses sont locaux. Les deux étapes d’inférence utilisent des sélections figées de factors.json.
