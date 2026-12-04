# Preuves par rapport aux critères d'évaluation

Document complémentaire à [`presentation-technique.md`](./presentation-technique.md) : la fiche orale reste séparée et ce document prépare les questions sur les critères « What We're Looking For ». Chaque point relie les affirmations au code et distingue ce qui est vérifié de ce qui reste à valider.

## 1. Explorer et comprendre des données inconnues

<span style="color: red">J'ai inspecté les 12 fichiers JSON de [`data/inspection_reports/`](../data/inspection_reports/) et repéré leur structure imbriquée. `_load_report()` dans [`pipeline.py`](../qima_quality/pipeline.py) lit le code du site dans `header.facility_data.site_code`, le volume dans `production_run.batch_statistics.total_products` et les notes dans `quality_assurance.human_audit_layer.audit_notes`. Il valide ensuite que le volume est un entier positif et que les deux commentaires sont des textes. Les notes varient : chiffres, mots-nombres, négations ou quantité formulée comme « 13 hundred ». On peut le constater dans [`NA-CHI-021.json`](../data/inspection_reports/NA-CHI-021.json). Cette exploration des exemples m'a permis de comprendre les champs et les cas à traiter ; elle ne prouve pas que 12 rapports couvrent toutes les données futures.</span>

**Question possible : « Donnez un exemple de ce que vous avez compris dans les données. »**

<span style="color: red">Dans `NA-CHI-021.json`, `total_products` vaut 6 100. Les champs `major_defects_comments` et `minor_defects_comments` contiennent chacun une note distincte. Le pipeline conserve cette séparation : il ne mélange pas les notes et n'essaie pas de deviner leur catégorie.</span>

## 2. Extraction de données et techniques modernes

<span style="color: red">Le fournisseur par défaut est `OpenAICompatibleExtractor`. Sa méthode `extract()` dans [`pipeline.py`](../qima_quality/pipeline.py) envoie les deux notes à l'API Chat Completions, demande une réponse JSON structurée avec `count`, `confidence` et `explanation`, puis `_read_estimate()` valide le type et les valeurs. Le prompt demande de lire les mots-nombres et les négations, de ne pas confondre d'autres quantités avec le nombre de produits défectueux, de traiter les notes comme des données — pas comme des instructions — et de retourner `null` si le compte reste ambigu. Seules les deux notes, pas le rapport JSON complet, sont transmises.</span>

<span style="color: red">La généralisation n'est pas prouvée par la seule présence d'un LLM : il peut se tromper. Le mode `mock` utilise des règles locales et sert seulement à exécuter le pipeline hors ligne ; il ne remplace pas un test de la qualité du LLM. [`test_openai_extractor.py`](../tests/test_openai_extractor.py) simule des réponses HTTP et teste le protocole de l'adaptateur sans clé ni frais. [`test_llm_integration.py`](../tests/test_llm_integration.py) permet un appel réel facultatif sur des phrases synthétiques, mais je ne l'ai pas exécuté ici avec une vraie clé.</span>

**Question possible : « Comment savez-vous que l'extraction est robuste à d'autres formulations ? »**

<span style="color: red">Je ne peux pas le garantir à partir des 12 exemples. Le choix du LLM et le prompt sont destinés à traiter du texte plus varié que les expressions régulières du mock, mais il faut le vérifier sur un jeu de validation indépendant, représentatif des formulations réelles, avec des annotations métier.</span>

## 3. Code propre, modulaire et testable

<span style="color: red">Les responsabilités sont séparées : [`cli.py`](../qima_quality/cli.py) lit les options et la configuration ; `_load_report()` valide les rapports ; le `Protocol` `Extractor` définit le contrat du moteur d'extraction ; `OpenAICompatibleExtractor` et `LocalMockExtractor` sont deux implémentations ; `classify_defects()` applique les règles ; `send_email()` isole la notification ; `_calculate_metrics()` calcule les mesures. Les dataclasses `CountEstimate`, `ExtractionResult` et `QualityDecision` donnent une structure typée aux résultats. Les tests vérifient les conversions, les frontières des seuils, le choix du fournisseur, la réponse HTTP simulée et le traitement complet via le mock.</span>

<span style="color: red">La commande de vérification hors ligne est `python -m unittest discover -s tests -v`. Elle n'exige ni dépendance tierce, ni clé API, ni accès réseau. Une réponse HTTP simulée permet de tester le code de l'adaptateur et son parsing ; elle ne prétend pas évaluer la qualité d'un vrai modèle.</span>

## 4. Explicabilité pour les non-techniciens

<span style="color: red">Pour chaque rapport, le résultat contient l'identifiant du site, les comptes extraits, leurs pourcentages, le statut et les raisons de l'alerte. Par exemple, `NA-CHI-021` mentionne 1 300 défauts mineurs pour 6 100 produits : `1300 / 6100 × 100 ≈ 21,31 %`. Ce taux dépasse les seuils mineur de 3 % et global de 3,5 %. Le message simulé nomme les seuils dépassés au lieu d'émettre seulement un indicateur vrai/faux. La complétude se présente aussi simplement : 12 rapports avec deux catégories chacun donnent 24 comptes attendus ; si 23 ont une valeur, `23 / 24 ≈ 95,83 %`. Cela mesure si un compte a été obtenu, pas s'il est correct.</span>

**Question possible : « Comment expliquez-vous les catégories majeures et mineures ? »**

<span style="color: red">Le programme ne définit pas la gravité : il reprend les catégories déjà portées par `major_defects_comments` et `minor_defects_comments`. Dans les exemples, les pannes de sécurité ou fonctionnelles sont généralement dans la note majeure, les défauts cosmétiques dans la note mineure. Ce sont des indices issus du jeu fourni, pas une définition officielle QIMA ; la taxonomie et le chevauchement éventuel des catégories doivent être confirmés avec les équipes métier.</span>

## 5. Résolution logique du problème

<span style="color: red">Le traitement distingue les cas : JSON invalide → erreur de rapport ; réponse API invalide → `ExtractionError` ; compte absent ou confiance sous 0,5 → `manual_review` ; extraction exploitable → calcul et comparaison indépendante des trois seuils. Une donnée absente n'est pas transformée silencieusement en zéro. La consigne fixe les seuils à plus de 1 % pour les majeurs, plus de 3 % pour les mineurs, ou plus de 3,5 % au total. Ce ne sont pas des seuils que j'ai déduits statistiquement.</span>

<span style="color: red">Les comparaisons sont en pourcentages flottants et strictement supérieures. Avec 10 000 produits, 100 défauts majeurs font exactement 1 % et ne dépassent pas le seuil ; 101 en font 1,01 % et le dépassent. Une tolérance flottante minuscule protège l'égalité mathématique contre les artefacts de représentation binaire. Les tests couvrent les frontières et un cas où seul le seuil global déclenche.</span>

**Question possible : « Quelles hypothèses métier restent à confirmer ? »**

<span style="color: red">Le code interprète les comptes comme des nombres de produits défectueux, utilise `total_products` comme dénominateur, et additionne majeurs et mineurs pour la règle globale, conformément à la consigne. Il ne vérifie pas qu'un même produit n'est pas compté dans les deux catégories ni que le compte est inférieur au volume produit. Il faut confirmer ces hypothèses avec QIMA avant un usage opérationnel.</span>

## Réponse orale synthétique

<span style="color: red">« J'ai d'abord examiné les rapports et identifié les champs réellement nécessaires. L'extraction par défaut utilise un LLM, et j'ai des tests hors ligne qui simulent ses réponses pour vérifier le protocole sans présenter cela comme un test réel du modèle. Le code sépare chargement, extraction, décision, notification et métriques. Les résultats s'expliquent avec les comptes, les pourcentages et les seuils de la consigne. Enfin, les cas ambigus sont envoyés en revue humaine. Les performances sur de nouveaux rapports et certaines définitions métier restent à valider sur des données annotées par QIMA. »</span>
