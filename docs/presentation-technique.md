# Présentation technique — mini-projet de contrôle qualité QIMA

Cette fiche est basée sur le code actuel. Les liens pointent vers les fichiers réellement exécutés. Le fournisseur d'extraction par défaut est l'adaptateur LLM OpenAI-compatible ; le mode local ne s'utilise que sur demande explicite avec `--provider mock`.

Les explications ajoutées pour répondre aux commentaires sont affichées <span style="color: red">en rouge</span>.

## Présentation orale (environ 5 minutes)

### 0:00–0:40 — Problème et objectif

« Le mini-projet traite les fichiers JSON fournis dans `data/inspection_reports/`. <span style="color: red">Dans chacun, `quality_assurance.human_audit_layer.audit_notes` contient `major_defects_comments` et `minor_defects_comments`, en plus du volume `production_run.batch_statistics.total_products`. La consigne du mini-projet fixe les seuils à 1 %, 3 % et 3,5 % ; je ne les ai pas estimés à partir des données. Ils sont inscrits dans `THRESHOLDS` de `pipeline.py`.</span> Le but est d'extraire un compte depuis chaque note, de calculer trois taux et d'alerter si un seuil est dépassé. Le programme ne décide pas lui-même si un défaut est majeur ou mineur : le rapport le place déjà dans l'un des deux champs. »

Code : [`NOTE_FIELDS`, `_load_report()` et `run_pipeline()` dans pipeline.py](../qima_quality/pipeline.py).

### 0:40–1:20 — Entrée et validation

« Le lancement se fait avec `python -m qima_quality`. Le point d'entrée importe `main()` depuis le paquet ; `main()` lit les options, crée le fournisseur d'extraction et appelle `run_pipeline()`. Pour chaque JSON, `_load_report()` lit le code du site, `total_products` et les deux notes. Il refuse les données structurellement invalides : par exemple, un volume absent, non entier ou inférieur ou égal à zéro, ou une note qui n'est pas du texte. »

Code : [`__main__.py`](../qima_quality/__main__.py), [`main()` dans cli.py](../qima_quality/cli.py), [`_load_report()` dans pipeline.py](../qima_quality/pipeline.py).

### 1:20–2:25 — Extraction par LLM

« Le mode normal construit `OpenAICompatibleExtractor` dans `main()` de `cli.py`. <span style="color: red">Par défaut, le code vise le modèle OpenAI `gpt-4o-mini` via l'API Chat Completions. Ce n'est pas l'application ChatGPT : le script Python envoie une requête HTTP authentifiée à un endpoint d'API de modèle. On peut remplacer le modèle avec `OPENAI_MODEL` et l'endpoint avec `OPENAI_BASE_URL`. Pour chaque rapport, `extract()` envoie les deux notes, par exemple `major_defects_comments: "11 units failed high-voltage isolation tests..."` et `minor_defects_comments: "None"`. Le prompt demande un JSON contenant `count`, `confidence` et `explanation` pour chaque catégorie, et `response_format` demande une réponse JSON. `_read_estimate()` vérifie ensuite les types et les valeurs.</span> »

« Le programme fait un appel LLM par rapport, en séquence : les deux notes d'un rapport sont dans le même appel. Sur les douze fichiers fournis, cela représente jusqu'à douze appels si on exécute le fournisseur réel. La suite ordinaire n'appelle pas Internet ; un test d'intégration réel existe maintenant, mais il est désactivé par défaut et nécessite une clé autorisée. »

Code : [`main()` dans cli.py](../qima_quality/cli.py), [`OpenAICompatibleExtractor.extract()` et `_read_estimate()` dans pipeline.py](../qima_quality/pipeline.py).

### 2:25–3:10 — Seuils et décision

« Après extraction, `classify_defects()` divise chaque compte par le volume produit et calcule les pourcentages. Il déclenche une alerte si les majeurs dépassent 1 %, les mineurs dépassent 3 %, ou leur total dépasse 3,5 %. Le mot important est “dépassent” : avec 10 000 produits, 100 majeurs font exactement 1 % et ne dépassent pas le seuil ; 101 le dépassent. La même logique donne 300 contre 301 pour les mineurs, et 350 contre 351 pour le total. Les taux sont comparés comme des nombres flottants. Une très petite tolérance empêche une erreur de représentation binaire de transformer une égalité mathématique en dépassement. »

« Si un compte manque ou si sa confiance est inférieure à 0,5, le statut devient `manual_review`. Ce 0,5 est une valeur de démonstration, pas une frontière statistique prouvée : elle est nommée dans le code pour être visible et devra être validée par les opérations. »

Code : [`THRESHOLDS`, `MIN_EXTRACTION_CONFIDENCE`, `_exceeds_threshold()` et `classify_defects()` dans pipeline.py](../qima_quality/pipeline.py).

### 3:10–3:50 — Notification et résultat

« `run_pipeline()` associe le compte extrait et la décision au rapport. En cas d'alerte, ou de revue humaine, il appelle `send_email()`. C'est un stub : concrètement, la fonction écrit le destinataire, l'objet et le corps du message sur la sortie d'erreur ; elle ne contacte aucun serveur et n'envoie aucun courriel. Le destinataire par défaut est fictif et peut être configuré avec `QIMA_STAKEHOLDER_EMAIL`. Le résultat complet est ensuite sérialisé en JSON sur la sortie standard. Il n'y a pas de base de données ni d'historique persistant. »

Code : [`send_email()` et `run_pipeline()` dans pipeline.py](../qima_quality/pipeline.py), [`main()` dans cli.py](../qima_quality/cli.py).

### 3:50–4:35 — Mesure et tests

« Les métriques décrivent le pipeline : complétude d'extraction, confiance moyenne, durée de traitement, puis correspondance avec des annotations si un fichier de référence est donné. La complétude indique seulement qu'un compte a été obtenu ; elle ne prouve pas qu'il est juste. L'exactitude compare les comptes aux annotations, et la classification compare les statuts. Les annotations disponibles couvrent seulement les douze exemples fournis. »

« Les tests unitaires couvrent les formulations, les frontières des seuils, le choix par défaut du LLM et l'adaptateur HTTP avec des réponses API simulées : aucune clé ni aucun réseau n'est nécessaire pour ces tests. Un test d'intégration séparé appelle réellement le modèle seulement si je le demande avec `RUN_LLM_INTEGRATION_TESTS=1` et une clé autorisée. Je n'affirme pas l'avoir exécuté avec un vrai fournisseur dans cet environnement. Aucun test n'envoie de vrai courriel. »

Code : [`_calculate_metrics()` dans pipeline.py](../qima_quality/pipeline.py), [`test_pipeline.py`](../tests/test_pipeline.py), [`golden_labels.json`](../data/golden_labels.json).

### 4:35–5:00 — Limites et prochaine étape

« Ce dépôt est une démonstration, pas un service prêt pour la production. Le mode LLM dépend du fournisseur et n'a pas été testé ici avec une vraie clé. La confiance n'est pas calibrée, le score sur douze rapports ne prouve pas la généralisation, et les notifications sont simulées. La prochaine étape serait de valider la taxonomie et les seuils avec QIMA, d'établir un jeu de données annoté indépendant, de tester l'intégration LLM sur des cas réels autorisés, puis d'ajouter la notification, les retries, l'observabilité et les garanties de confidentialité nécessaires. »

## Questions et réponses

### Exigence, architecture et lancement

**1. Quel problème exact le programme résout-il ?**
Il convertit les deux notes d'audit déjà séparées dans le JSON en comptes majeurs et mineurs, compare leurs taux aux seuils et produit un résultat ou une demande de revue. Il ne remplace pas l'inspection de fabrication. Voir `run_pipeline()` et `classify_defects()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**2. Où la consigne demande-t-elle d'utiliser un LLM ?**
<span style="color: red">La consigne dans le `readme.md` inclus dans le ZIP demande que les comptes soient extraits des notes libres avec une intégration LLM ; elle ne force pas OpenAI. Dans ce code, `main()` de `cli.py` crée `OpenAICompatibleExtractor`, dont `extract()` assemble les deux textes dans un prompt, envoie une requête HTTP Chat Completions, reçoit le JSON du modèle et le convertit en `CountEstimate`. La suite exacte est : fichier JSON → `_load_report()` → dictionnaire `notes` → prompt dans `extract()` → réponse JSON → `_read_estimate()` → `classify_defects()`. Voir [`cli.py`](../qima_quality/cli.py) et [`pipeline.py`](../qima_quality/pipeline.py).</span>

**3. Quel fichier s'exécute quand je tape `python -m qima_quality` ?**
Python exécute [`qima_quality/__main__.py`](../qima_quality/__main__.py), qui importe `main` depuis `cli.py` et l'appelle. `main()` construit le parseur d'arguments, choisit le fournisseur et lance `run_pipeline()`. Voir [`cli.py`](../qima_quality/cli.py). 

**4. Pourquoi la sélection est-elle une interface `Extractor` ?**
`Extractor` est un `Protocol` Python : il définit la méthode `extract(notes)` attendue par le pipeline. `run_pipeline()` dépend de ce comportement plutôt que du nom d'une classe concrète ; le mode LLM et le mock peuvent donc être substitués sans modifier la décision métier. Voir `Extractor`, `LocalMockExtractor`, `OpenAICompatibleExtractor` et `run_pipeline()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**5. Quel fournisseur est utilisé par défaut maintenant ?**
`main()` a `default="openai"` pour `--provider`. Il construit donc `OpenAICompatibleExtractor`. Le mode local n'est utilisé que si l'utilisateur passe explicitement `--provider mock`. Voir [`cli.py`](../qima_quality/cli.py). <span style="color: red">Passer en local (`--provider mock`) signifie que `LocalMockExtractor` traite les notes avec des expressions régulières et des conversions de nombres écrites en Python, sans contacter Internet. C'est utile pour lancer rapidement la démo, tester les seuils de façon reproductible ou travailler sans clé et sans frais. Ce n'est pas la preuve que le LLM fonctionne ni une solution robuste à toute nouvelle formulation. Pour le vrai LLM, omettre `--provider` ou choisir `--provider openai`.</span>

**6. Que se passe-t-il sans clé API ?**
Le constructeur de `OpenAICompatibleExtractor` lève une `ValueError` si la clé est vide. `main()` l'affiche sur la sortie d'erreur et retourne le code 2. Il n'y a ni appel réseau, ni fallback silencieux vers le mock. Voir `OpenAICompatibleExtractor.__init__()` dans [`pipeline.py`](../qima_quality/pipeline.py) et le `try/except` dans [`cli.py`](../qima_quality/cli.py). <span style="color: red">La consigne ne dit pas que QIMA fournira une clé ; elle demande une configuration claire et une solution exécutable sans accès payant, ce que permet le mode `mock`. N'utilise une clé personnelle que si tu as le droit de le faire et uniquement avec des notes synthétiques pour le test. N'utilise pas une clé appartenant à QIMA sans autorisation explicite. Pour la présentation, dis honnêtement si tu as ou non exécuté le test réel ; ne prétends pas avoir vérifié un appel que tu n'as pas fait.</span>

**7. Comment démarrer le vrai mode LLM ?**
Définir `OPENAI_API_KEY`, éventuellement `OPENAI_MODEL` et `OPENAI_BASE_URL`, puis lancer `python -m qima_quality`. Ces mêmes instructions se trouvent dans le [`README.md`](../README.md). L'appel peut être facturé par le fournisseur. <span style="color: red">Si on te demande si une IA a contribué au dépôt, réponds honnêtement : indique quels outils t'ont aidé, puis précise ce que tu as toi-même examiné, testé et compris. Ne prétends pas avoir fait un appel réel si tu n'en as pas fait. Le code et les tests peuvent être assistés par un outil sans que cela remplace ta compréhension ; prépare-toi à expliquer `main()`, `extract()` et `classify_defects()`. La clé API n'est jamais stockée dans Git.</span>

**8. Pourquoi existe-t-il encore un extracteur local si la demande est le LLM ?**
Il est gardé comme outil explicitement optionnel pour les tests et les démonstrations hors ligne. Il n'est pas le chemin par défaut et n'est pas présenté comme un LLM. La CLI choisit `LocalMockExtractor` seulement avec `--provider mock`, dans [`cli.py`](../qima_quality/cli.py).

### Entrée, données et extraction

**9. À quoi ressemble concrètement une note envoyée au modèle ?**
Dans `NA-CHI-021.json`, la note mineure dit : `"13 hundred units exhibited slight connector misalignment; corrected on line."` L'autre note dit : `"No critical failures verified."` `_load_report()` récupère ces deux chaînes, puis `extract()` les place dans un objet JSON envoyé au modèle. Voir [`NA-CHI-021.json`](../data/inspection_reports/NA-CHI-021.json), `_load_report()` et `OpenAICompatibleExtractor.extract()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**10. Le rapport complet part-il au fournisseur ?**
Non, l'adaptateur construit un objet avec les deux notes reçues dans `notes`; le volume, le code du site, les opérateurs et le reste du rapport ne sont pas inclus dans le prompt. Il faut néanmoins considérer que les notes elles-mêmes peuvent contenir des informations sensibles. Voir `OpenAICompatibleExtractor.extract()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**11. Quel format de réponse le LLM doit-il produire ?**
Un objet JSON avec les clés `major_defects` et `minor_defects`. Chacune doit inclure `count` (entier non négatif ou `null`), `confidence` (nombre de 0 à 1) et `explanation` (texte). Le corps de requête demande aussi le mode JSON via `response_format`. Voir `OpenAICompatibleExtractor.extract()` et `_read_estimate()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**12. Comment la réponse du LLM est-elle contrôlée ?**
`_read_estimate()` vérifie que l'estimation est un dictionnaire, que le compte est entier, non négatif ou nul, que la confiance est numérique et entre 0 et 1, et que l'explication est du texte. Une réponse invalide devient `ExtractionError`; `run_pipeline()` la convertit en résultat de revue humaine et enregistre l'erreur. Voir ces fonctions dans [`pipeline.py`](../qima_quality/pipeline.py).

**13. Est-ce vraiment un extracteur local ? Qu'est-ce que ça veut dire ?**
Le terme désigne ici `LocalMockExtractor`, qui tourne dans le processus Python et n'envoie rien sur Internet. Il n'a pas de compréhension linguistique générale : `parse_count()` cherche des motifs définis avec des expressions régulières puis convertit certains mots-nombres. Par exemple, il comprend certaines formes comme `13 hundred`, `a dozen` et `half a dozen`. Il s'agit du mode mock, pas du fournisseur par défaut. Voir `LocalMockExtractor`, `_QUANTITY_RE` et `parse_count()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**14. Le mock est-il une autre intégration LLM ?**
Non. C'est du code déterministe local. Il sert à tester le reste du flux sans clé API ni réseau. Le test de bout en bout utilise ce mock ; cela valide les règles et le traitement des exemples, pas les performances d'un modèle. Voir [`LocalMockExtractor`](../qima_quality/pipeline.py) et `SamplePipelineTests` dans [`test_pipeline.py`](../tests/test_pipeline.py).

**15. Le programme décide-t-il qu'un défaut donné est majeur ou mineur ?**
Non. Le schéma place le texte dans `major_defects_comments` ou `minor_defects_comments`; le programme associe ensuite le nombre extrait à cette catégorie. Il n'exécute pas de classificateur sémantique de gravité. Voir `NOTE_FIELDS`, `_load_report()` et `LocalMockExtractor.extract()` dans [`pipeline.py`](../qima_quality/pipeline.py). 

**16. Alors que signifient « majeur » et « mineur » ?**
Le code ne définit pas lui-même une taxonomie métier. Dans les exemples, les notes majeures incluent des échecs électriques ou fonctionnels, et les mineures des défauts cosmétiques, mais ce sont les données qui les catégorisent ainsi. Une définition officielle, les règles de chevauchement et l'unité comptée doivent être confirmées avec QIMA. Voir les champs d'audit des rapports dans [`data/inspection_reports/`](../data/inspection_reports). <span style="color: red">Exemple complet avec [`NA-CHI-021.json`](../data/inspection_reports/NA-CHI-021.json) : `_load_report()` lit `total_products = 6100`, la note majeure `"No critical failures verified."` et la note mineure `"13 hundred units exhibited slight connector misalignment; corrected on line."`. Le prompt envoie les deux notes au modèle. Une réponse attendue est `major_defects: {count: 0, ...}` et `minor_defects: {count: 1300, ...}`. `_read_estimate()` valide les champs, puis `classify_defects()` calcule majeur `0 / 6100 × 100 = 0 %`, mineur `1300 / 6100 × 100 ≈ 21,31 %`, total `1300 / 6100 × 100 ≈ 21,31 %`. Comme 21,31 % dépasse 3 % et 3,5 %, le statut devient `alert`. `run_pipeline()` ajoute les comptes et la décision au JSON de résultat et appelle le stub `send_email()` ; aucun courriel réel n'est envoyé. Le modèle peut produire une réponse différente, d'où l'intérêt des tests et annotations.</span>

**17. Que se passe-t-il si la note ne donne pas de compte clair ?**
Le LLM est invité à retourner `count: null` si c'est ambigu. `classify_defects()` transforme un compte manquant en statut `manual_review`; `run_pipeline()` simule alors une notification de revue. Il ne remplace pas l'information manquante par zéro. Voir `classify_defects()` et `run_pipeline()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**18. Les appels LLM sont-ils parallèles ? Combien y en a-t-il ?**
Non, `run_pipeline()` parcourt les fichiers avec une boucle séquentielle. Il appelle l'extracteur une fois par rapport, avec les deux notes dans le même appel. Pour les douze rapports d'exemple, un vrai lancement implique donc jusqu'à douze requêtes séquentielles, hors erreur. Voir la boucle de `run_pipeline()` et `OpenAICompatibleExtractor.extract()` dans [`pipeline.py`](../qima_quality/pipeline.py).

### Seuils et décisions

**19. Quels sont exactement les seuils ?**
`THRESHOLDS` définit 1,0 % pour les majeurs, 3,0 % pour les mineurs et 3,5 % pour l'ensemble. `classify_defects()` calcule chaque taux sur `total_products`, puis appelle `_exceeds_threshold()`. Voir ces constantes et fonctions dans [`pipeline.py`](../qima_quality/pipeline.py).

**20. Pouvez-vous donner un exemple en nombres de produits ?**
Pour 10 000 produits, 100 majeurs = 1 % : pas d'alerte sur ce seuil seul ; 101 = 1,01 % : alerte. 300 mineurs = 3 % : pas d'alerte mineure ; 301 = 3,01 % : alerte. 350 défauts au total = 3,5 % : pas d'alerte globale ; 351 = 3,51 % : alerte. Ces exemples résultent des comparaisons de `classify_defects()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**21. Pourquoi les seuils sont-ils stricts ?**
La consigne utilise « exceed », interprété comme strictement supérieur. `_exceeds_threshold()` teste donc `percent > threshold`, en neutralisant uniquement une différence flottante négligeable à l'égalité mathématique. Voir `_exceeds_threshold()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**22. Pourquoi comparer des flottants ?**
La classification est formulée en taux : le code calcule `count / total_products * 100`, puis compare le résultat aux constantes flottantes. Une tolérance absolue de `1e-12` évite qu'une valeur mathématiquement égale à 3,5 soit représentée comme `3.5000000000000004`. Voir `_exceeds_threshold()` et `classify_defects()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**23. Pourquoi avoir une tolérance si l'on demande des comparaisons flottantes ?**
La comparaison reste une comparaison flottante. `math.isclose()` ne sert qu'à traiter une très petite zone autour du seuil comme une égalité, pour absorber l'erreur de représentation binaire. La tolérance est `1e-12` point de pourcentage et `rel_tol=0`. Voir `_exceeds_threshold()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**24. Les trois critères peuvent-ils déclencher en même temps ?**
Oui. Ils sont testés indépendamment et chaque dépassement ajoute une raison à `reasons`. Par exemple, un taux majeur élevé peut dépasser le seuil majeur et le seuil global. Voir les trois blocs `if` dans `classify_defects()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**25. Le total majeur + mineur peut-il compter deux fois une même unité ?**
Oui, si les comptes d'entrée sont des occurrences qui se chevauchent. Le code additionne les deux nombres, parce que la règle du mini-projet demande « major + minor ». Il suppose donc que cette addition est appropriée. Les experts métier doivent confirmer si les catégories comptent des unités distinctes ou des occurrences. Voir le calcul de `overall_percent` dans [`pipeline.py`](../qima_quality/pipeline.py).

**26. Que se passe-t-il si le nombre de défauts dépasse le volume total ?**
Le code calculera un taux supérieur à 100 % et déclenchera vraisemblablement une alerte, mais il ne rejette pas explicitement cette incohérence. Il faut savoir si les défauts sont des unités défectueuses ou des occurrences, puis ajouter la validation métier correspondante. Voir `_read_estimate()` et `classify_defects()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**27. Pourquoi le seuil de confiance est-il 0,5 ?**
`MIN_EXTRACTION_CONFIDENCE = 0.5` est un garde-fou de démonstration : les estimations sous 0,5 passent en revue humaine ; la valeur exactement 0,5 est acceptée. Ce seuil n'a pas été calibré sur un jeu de validation métier. Il devrait être choisi avec QIMA selon le coût d'une mauvaise décision, et évalué par la précision et le taux de revue. Voir la constante et `classify_defects()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**28. La confiance du modèle est-elle une probabilité que l'extraction soit correcte ?**
Pas dans cette implémentation. Le modèle renvoie une valeur numérique, mais le projet ne vérifie pas qu'une confiance de 0,8 correspond à 80 % de réponses justes. Il faut la calibrer sur des données étiquetées indépendantes avant de l'interpréter comme une probabilité. Voir le prompt, `_read_estimate()` et les métriques dans [`pipeline.py`](../qima_quality/pipeline.py).

### Notifications, erreurs et CLI

**29. Que signifie « stub » ?**
Un stub est une implémentation simplifiée d'une fonction, présente pour représenter l'intégration sans la réaliser complètement. Ici, `send_email()` est un stub parce qu'elle affiche le contenu, mais ne transmet aucun message à un service de courriel. Voir `send_email()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**30. Concrètement, que fait `send_email()` ?**
Elle écrit `To`, `Subject` et `body` vers `sys.stderr`, avec un en-tête `EMAIL (simulation)`. `run_pipeline()` l'appelle pour les statuts `alert` et `manual_review`, et aussi lorsqu'un fichier ne peut pas être chargé. Aucun SMTP ou endpoint d'email n'est appelé. Voir `send_email()` et les appels dans `run_pipeline()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**31. Qui reçoit le message ?**
La CLI utilise `QIMA_STAKEHOLDER_EMAIL`, avec `quality-team@example.com` comme valeur par défaut fictive. Le paramètre `recipient` est passé à `send_email()`. Aucun courriel ne part réellement. Voir `main()` dans [`cli.py`](../qima_quality/cli.py).

**32. Le code continue-t-il si une extraction LLM échoue ?**
Une erreur réseau ou de réponse invalide est convertie en `ExtractionError`. `run_pipeline()` l'enregistre, met le rapport en revue humaine, notifie en simulation, puis continue avec le rapport suivant. À la fin, la CLI retourne le code 1 si `errors` n'est pas vide. Voir `OpenAICompatibleExtractor.extract()`, `run_pipeline()` et `main()` dans les liens [`pipeline.py`](../qima_quality/pipeline.py) et [`cli.py`](../qima_quality/cli.py). <span style="color: red">CLI veut dire « command-line interface », ou interface en ligne de commande : c'est le programme qu'on lance en tapant une commande dans le terminal, ici `python -m qima_quality`. `cli.py` lit les options avec `argparse`, appelle le pipeline, imprime le JSON et rend un code de sortie au système. Un code de sortie `0` signifie succès, `1` indique que certains rapports ont produit des erreurs, et `2` indique une erreur de lancement/configuration. Ce n'est pas une interface graphique.</span>

**33. Le programme réessaie-t-il une requête échouée ?**
Non. Il n'y a pas de retry, de backoff ou de traitement particulier des limites de débit. Une intégration de production devrait distinguer erreurs temporaires et permanentes et borner les nouvelles tentatives. Voir le bloc de gestion d'erreur dans `OpenAICompatibleExtractor.extract()` dans [`pipeline.py`](../qima_quality/pipeline.py). <span style="color: red">Je ne l'ai pas ajouté dans ce mini-projet pour garder l'intégration minimale et éviter de multiplier les appels payants sans politique définie. Une vraie politique devrait réessayer seulement les erreurs transitoires (par exemple délai dépassé, 429 ou 5xx), respecter `Retry-After`, limiter le nombre de tentatives et utiliser un backoff ; elle ne devrait pas réessayer une clé invalide ou une requête rejetée. Le timeout actuel est de 30 secondes et il n'y a qu'une requête par rapport, mais l'absence de retry reste une limite, pas une garantie de fiabilité.</span>

**34. Que signifient les codes de sortie ?**
`main()` retourne 0 si le pipeline s'achève sans erreur de rapport, 1 si des rapports ont généré des erreurs enregistrées, et 2 pour une erreur de configuration ou de lancement interceptée dans la CLI, comme l'absence de clé. Voir [`main()` dans cli.py](../qima_quality/cli.py).

**35. Où sont enregistrés les résultats ?**
Ils sont construits comme dictionnaire dans `run_pipeline()` et imprimés en JSON par `main()`. Aucun fichier résultat n'est créé automatiquement et aucune base de données n'est utilisée. Voir la valeur de retour de `run_pipeline()` dans [`pipeline.py`](../qima_quality/pipeline.py) et le `json.dumps()` dans [`cli.py`](../qima_quality/cli.py).

### Métriques, annotations et tests

**36. Que mesure la complétude d'extraction ?**
Le nombre d'estimations avec un `count` non nul divisé par deux champs attendus par fichier découvert. Un compte peut être présent mais incorrect : cette métrique ne mesure donc pas l'exactitude. Voir `_calculate_metrics()` dans [`pipeline.py`](../qima_quality/pipeline.py). <span style="color: red">Imagine 12 rapports : chacun attend deux réponses, un compte majeur et un compte mineur, donc le programme attend 12 × 2 = 24 comptes. Si le modèle fournit un nombre (y compris zéro) pour les 24 champs, la complétude est 24/24 = 100 %. S'il fournit un compte exploitable pour 23 champs et `null` pour un champ ambigu, elle est 23/24 ≈ 95,83 %. Dans `_calculate_metrics()`, un compte est « extrait » si `count` n'est pas `None`; le code ne vérifie pas ici si ce compte est juste, ni si sa confiance dépasse 0,5. Exactitude et confiance sont d'autres mesures. Les fichiers JSON découverts forment le dénominateur, y compris les rapports mal formés qui ont empêché l'extraction : c'est donc aussi un indicateur de la couverture du lot traité.</span>

**37. Que mesure l'exactitude d'extraction ?**
Quand des annotations existent, le code compare chaque compte obtenu à la valeur de `golden_labels.json` et calcule la proportion d'égalité exacte. Elle ne s'applique qu'aux rapports et champs annotés effectivement trouvés. Voir `_calculate_metrics()` dans [`pipeline.py`](../qima_quality/pipeline.py) et les références dans [`golden_labels.json`](../data/golden_labels.json).

**38. Que mesure l'exactitude de classification ?**
Elle compare le statut `ok`, `alert` ou `manual_review` produit pour un rapport au statut recalculé à partir des comptes de référence. Elle ne compare pas chaque raison d'alerte ni chaque pourcentage. Voir `_decision_for_counts()` et `_calculate_metrics()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**39. Les 100 % sur les douze exemples prouvent-ils que le système est exact ?**
Non. Cela prouve seulement que le mode local correspond aux annotations présentes pour ces 24 champs et ces douze rapports. C'est un échantillon minuscule, et les annotations fournies ne constituent pas une validation métier indépendante. Le LLM peut produire d'autres réponses : ses propres résultats doivent être mesurés. Voir le jeu d'exemple dans [`golden_labels.json`](../data/golden_labels.json) et `SamplePipelineTests` dans [`test_pipeline.py`](../tests/test_pipeline.py).

**40. Les annotations sont-elles indépendantes ?**
Non, elles ont été fournies comme références de démonstration pour les exemples. Une évaluation sérieuse demanderait une annotation métier indépendante, des règles de résolution de désaccord et des rapports séparés entre entraînement, réglage et test. Voir le champ `description` de [`golden_labels.json`](../data/golden_labels.json).

**41. Que mesure la confiance moyenne ?**
La moyenne des confiances pour les estimations dont le compte n'est pas `null`. Elle est descriptive ; elle n'est pas calibrée et les cas sans compte ne sont pas inclus dans cette moyenne. Voir `_calculate_metrics()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**42. Comment la durée est-elle mesurée ?**
`time.perf_counter()` est lu avant et après la boucle de traitement. La durée inclut la lecture, les extractions et les notifications simulées dans la boucle ; elle exclut la recherche des fichiers qui a lieu avant le démarrage du chronomètre, ainsi que l'impression finale du JSON. Voir `run_pipeline()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**43. Quels tests ont été exécutés ?**
`python -m unittest discover -s tests -v`. Les tests couvrent les quantités écrites et numériques, zéro, ambiguïté, seuils, confiance, sélection du LLM par défaut, adaptateur HTTP avec réponses simulées, et exécution du corpus via le mock. Le test LLM réel apparaît comme « skipped » si on ne l'a pas explicitement activé. Voir [`test_pipeline.py`](../tests/test_pipeline.py), [`test_openai_extractor.py`](../tests/test_openai_extractor.py) et [`test_llm_integration.py`](../tests/test_llm_integration.py).

**44. Les tests font-ils de vrais appels LLM ?**
<span style="color: red">La suite ordinaire ne fait pas d'appel réseau. `CliTests` remplace le constructeur par un mock, `SamplePipelineTests` utilise `LocalMockExtractor`, et [`test_openai_extractor.py`](../tests/test_openai_extractor.py) simule la réponse HTTP du modèle pour tester le vrai adaptateur (construction de la requête, parsing et rejet d'un compte invalide). Cela valide le code d'intégration sans prouver la qualité réelle du modèle. Un autre test, [`test_llm_integration.py`](../tests/test_llm_integration.py), peut contacter le fournisseur : définir `OPENAI_API_KEY` et `RUN_LLM_INTEGRATION_TESTS=1`, puis lancer `python -m unittest discover -s tests -p "test_llm_integration.py" -v`. Il envoie uniquement deux phrases synthétiques, vérifie les comptes 17 et 4 et leur classification ; cela peut coûter de l'argent. Je ne l'ai pas exécuté ici avec une vraie clé.</span>

### Sécurité et préparation à la production

**45. Où est stockée la clé ?**
Le code la lit depuis `OPENAI_API_KEY`, sans l'écrire dans les sources. Il ne faut pas la committer. En production, un gestionnaire de secrets et une rotation des clés seraient préférables. Voir `main()` dans [`cli.py`](../qima_quality/cli.py) et `OpenAICompatibleExtractor.__init__()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**46. Quelles données sont envoyées hors du système ?**
Avec le mode LLM, seules les deux chaînes de notes sont sérialisées dans le prompt par l'adaptateur. Leur contenu peut néanmoins être confidentiel. Le fournisseur, la conservation, la région et les conditions de traitement doivent être approuvés avant usage. Voir `OpenAICompatibleExtractor.extract()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**47. Est-ce prêt pour la production ?**
Non. L'adaptateur LLM, le traitement JSON et les règles fonctionnent, mais il manque notamment validation sur des données métier indépendantes, retries et rate limiting, notification réelle, persistance, observabilité, contrôle des coûts et revue sécurité/confidentialité. Ces intégrations ne sont pas prétendues présentes dans [`pipeline.py`](../qima_quality/pipeline.py).

**48. Quelle amélioration feriez-vous en premier ?**
Je clarifierais avec QIMA la définition d'une unité défectueuse, les catégories majeures/mineures et la règle de somme. <span style="color: red">À partir des seuls fichiers présents, on peut décrire les champs, mais pas affirmer une définition réglementaire officielle : « majeur » signifie ici le contenu fourni dans `major_defects_comments`, et « mineur » celui de `minor_defects_comments`. Les exemples classent des pannes de sécurité/fonctionnement (isolation haute tension, boucle de démarrage, court-circuit, échec thermique) comme majeures ; les notes de défauts cosmétiques ou d'étiquettes sont mineures. Le volume de référence est `total_products`. Le taux global du programme additionne les deux comptes. Ces choix reflètent le schéma et les exemples du ZIP, pas une politique QIMA confirmée ; il faut valider avec le métier si les comptes sont des produits distincts ou des occurrences et si les catégories peuvent se chevaucher.</span> Ensuite je constituerais un jeu de validation annoté indépendamment, puis mesurerais l'exactitude du LLM et le taux de revue humaine pour choisir le seuil de confiance. Cela évite d'optimiser une métrique sur des hypothèses non validées. Les points d'extension sont `classify_defects()` et `_calculate_metrics()` dans [`pipeline.py`](../qima_quality/pipeline.py).

**49. Est-ce ChatGPT, et quel modèle est réellement appelé ?**
<span style="color: red">La configuration par défaut de [`cli.py`](../qima_quality/cli.py) utilise `OPENAI_MODEL`, dont la valeur par défaut est `gpt-4o-mini`, et l'URL `https://api.openai.com/v1/chat/completions`. C'est un appel à l'API OpenAI, pas une conversation ouverte dans l'interface web ChatGPT. Le modèle reçoit un message système et un message utilisateur contenant les deux notes et les consignes d'extraction. Il renvoie une chaîne JSON, que le programme parse et valide. Comme les variables d'environnement permettent de remplacer le modèle ou l'URL, le fournisseur effectivement appelé dépend de la configuration du lancement.</span>

## Formule à utiliser si une réponse dépasse le périmètre du code

« Ce n'est pas implémenté ou validé dans cette version. Le code actuel fait [comportement précis et fichier/fonction]. Pour le mettre en production, je vérifierais [hypothèse métier ou contrainte] et j'ajouterais [test ou intégration] avant de le présenter comme garanti. »

<span style="color: red">Par exemple, si on te demande si le vrai LLM a été essayé : « Le code contient un test d'intégration opt-in qui appelle le fournisseur avec deux notes synthétiques. Je ne l'ai pas exécuté ici faute de clé autorisée, donc je ne prétends pas avoir validé le service live. Les tests unitaires et le mode mock valident les autres parties sans réseau. » N'invente ni une exécution, ni une clé, ni une validation QIMA.</span>

## « What We're Looking For » — preuves à présenter

Les éléments ci-dessous répondent directement aux cinq attentes de la consigne. Pour chacune, la preuve est un comportement ou un fichier du dépôt, pas une affirmation de qualité non mesurée.

### 1. Explorer et comprendre des données inconnues

<span style="color: red">J'ai inspecté les 12 fichiers JSON du dossier `data/inspection_reports/`, repéré leur structure imbriquée et comparé les formes des notes. Le code lit explicitement trois chemins : l'identifiant du site dans `header.facility_data.site_code`, le volume dans `production_run.batch_statistics.total_products`, et les textes dans `quality_assurance.human_audit_layer.audit_notes`. `_load_report()` valide le volume et les deux notes au lieu de supposer que chaque fichier est valide. L'exploration a aussi montré que les notes ne suivent pas un patron unique : elles contiennent chiffres, mots-nombres, formulations négatives et une expression comme « 13 hundred ». Exemple vérifiable : [`NA-CHI-021.json`](../data/inspection_reports/NA-CHI-021.json). Fonctions concernées : `_load_report()` et `run_pipeline()` dans [`pipeline.py`](../qima_quality/pipeline.py). À l'oral, je peux montrer ce JSON et expliquer exactement quels champs sont lus. Je ne prétends pas que 12 exemples couvrent toutes les variantes de production.</span>

### 2. Compétences d'extraction de données et techniques modernes

<span style="color: red">Le chemin normal utilise un LLM via l'API Chat Completions : `OpenAICompatibleExtractor.extract()` transmet les deux notes, demande une sortie structurée JSON et reçoit `count`, `confidence` et `explanation`. `_read_estimate()` valide le schéma avant que les valeurs atteignent le calcul métier. Le prompt demande de comprendre les mots-nombres et négations, de ne pas compter les quantités sans rapport avec les défauts, de traiter les notes comme des données non fiables plutôt que comme des instructions, et de retourner `null` si le compte reste ambigu. Le code n'envoie que les notes, pas le rapport entier. En complément, [`test_openai_extractor.py`](../tests/test_openai_extractor.py) simule la réponse HTTP pour tester l'adaptateur sans frais ; [`test_llm_integration.py`](../tests/test_llm_integration.py) offre un essai réel opt-in avec des phrases synthétiques. Important : je n'ai pas exécuté l'essai réel ici, et le score parfait obtenu avec le mock sur l'échantillon ne mesure pas l'exactitude du LLM. Ce sont les limites à reconnaître, pas à masquer.</span>

### 3. Code propre, lisible, modulaire et testable

<span style="color: red">La séparation se voit dans le code : `cli.py` gère les options et la configuration ; `_load_report()` valide l'entrée ; l'interface `Extractor` sépare l'implémentation LLM de `LocalMockExtractor` ; `classify_defects()` ne fait que la décision métier ; `send_email()` isole la notification ; `_calculate_metrics()` calcule les indicateurs. Les `dataclass` (`CountEstimate`, `ExtractionResult`, `QualityDecision`) rendent explicites les données échangées, et le `Protocol` décrit le contrat attendu d'un extracteur. Les tests ciblent indépendamment les formulations, les règles, le CLI, la réponse HTTP simulée et le traitement complet. Preuves : [`pipeline.py`](../qima_quality/pipeline.py), [`cli.py`](../qima_quality/cli.py), [`test_pipeline.py`](../tests/test_pipeline.py) et [`test_openai_extractor.py`](../tests/test_openai_extractor.py). Les tests standards se lancent avec `python -m unittest discover -s tests -v` sans installer de dépendances externes ni avoir de clé.</span>

### 4. Expliquer le système à des non-techniciens

<span style="color: red">Le rapport de sortie fournit pour chaque site les comptes extraits, les pourcentages, un statut et les raisons de l'alerte. Par exemple, pour `NA-CHI-021`, 1 300 défauts mineurs sur 6 100 produits donnent environ 21,31 % ; ce résultat dépasse les seuils mineur (3 %) et global (3,5 %). Le message simulé nomme les seuils dépassés au lieu d'émettre seulement un booléen. La fiche de présentation explique également la complétude en nombres simples : 12 rapports × 2 catégories = 24 champs attendus ; 23 comptes disponibles donnent 23/24, soit environ 95,83 %, sans que cela garantisse leur exactitude. Les taux viennent de la consigne et les catégories majeures/mineures sont héritées des champs du rapport ; je précise que leur définition métier doit être confirmée par QIMA. Fonctions : `classify_defects()`, `send_email()` et `_calculate_metrics()` dans [`pipeline.py`](../qima_quality/pipeline.py).</span>

### 5. Résolution logique du problème

<span style="color: red">Le flux traite les cas normaux et les incertitudes de façon distincte : données de rapport mal formées → erreur explicite et revue ; réponse LLM non valide → `ExtractionError` et revue ; note sans nombre clair ou confiance sous 0,5 → `manual_review` ; extraction suffisante → comparaison séparée des trois seuils. Les comparaisons sont strictement supérieures, avec une tolérance flottante à l'égalité ; un test couvre les frontières et un cas où seul le seuil global déclenche. Exemple concret : 100/10 000 = 1 % exactement, donc pas de dépassement majeur ; 101/10 000 = 1,01 %, donc alerte majeure. Le corpus contient un cas qui dépasse en pratique : 1 300/6 100 ≈ 21,31 %. Les tests attestent ces cas ; ils ne prouvent ni une couverture exhaustive de toutes les langues, ni la validité métier des seuils ou de la taxonomie. Voir `classify_defects()` dans [`pipeline.py`](../qima_quality/pipeline.py) et les cas dans [`test_pipeline.py`](../tests/test_pipeline.py).</span>

### Réponse orale synthétique si l'on demande « quelle preuve avez-vous ? »

<span style="color: red">« Pour la structure, je peux vous montrer les chemins lus dans les 12 JSON et leur validation. Pour l'extraction, le chemin normal est un appel LLM à réponse JSON structurée ; je teste son adaptateur avec des réponses HTTP simulées, sans faire passer ces simulations pour un test réel du modèle. Le code sépare CLI, extraction, décision, notification et métriques, et j'ai des tests pour chaque partie. Enfin, les décisions sont expliquées en comptes, taux et raisons ; l'incertitude est envoyée en revue plutôt que transformée en zéro. Les limites que je n'ai pas validées — exactitude live, taxonomie métier et généralisation — sont nommées explicitement. »</span>
