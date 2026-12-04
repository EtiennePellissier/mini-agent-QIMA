# Mini-projet QIMA — pipeline de contrôle qualité

Ce projet lit les rapports JSON de `data/inspection_reports/`, extrait les défauts des notes d'audit, applique les seuils qualité et simule l'envoi d'un courriel.

## Démarrage rapide

Prérequis : Python 3.10 ou plus récent. Aucune dépendance externe n'est nécessaire.

```bash
python -m qima_quality
python -m qima_quality --provider mock
python -m unittest discover -s tests -v
```

Le mode par défaut est `openai` : l'extraction des notes est faite par un LLM via l'API configurée. Il faut configurer `OPENAI_API_KEY` avant de lancer le pipeline. Sans clé, le programme s'arrête explicitement avec une erreur plutôt que de basculer silencieusement sur un extracteur différent.

Le mode `mock` est disponible uniquement lorsqu'il est explicitement demandé, par exemple pour les tests ou une démonstration hors ligne. Il utilise un extracteur local simple et déterministe ; ce n'est pas un modèle de langage et il n'est pas conçu pour généraliser à toutes les notes. Une extraction ambiguë déclenche une notification de revue humaine plutôt qu'une décision automatique.

La suite normale inclut aussi des tests unitaires de `OpenAICompatibleExtractor` qui remplacent la réponse HTTP du fournisseur par des réponses JSON simulées. Ces tests vérifient la requête construite, l'authentification, le parsing et le rejet d'une réponse invalide, sans réseau, clé ou frais. Ils testent le contrat d'intégration, mais ne peuvent pas prouver la qualité ou la disponibilité d'un vrai modèle.

## Utiliser un LLM

L'adaptateur compatible avec l'API Chat Completions est le fournisseur par défaut. Les variables de configuration sont :

```bash
export OPENAI_API_KEY="..."
export OPENAI_MODEL="gpt-4o-mini" # facultatif
export OPENAI_BASE_URL="https://api.openai.com/v1/chat/completions" # facultatif
export QIMA_STAKEHOLDER_EMAIL="quality-team@example.com" # facultatif
python -m qima_quality
```

Seuls les deux champs de notes d'audit sont transmis au fournisseur. Le lancement par défaut entraîne des appels réseau et peut occasionner des frais selon le fournisseur. Les clés API ne doivent pas être inscrites dans le code ou commitées. Pour utiliser l'extracteur local hors ligne, choisir explicitement `--provider mock`.

Le destinataire est un placeholder configurable, et `send_email()` imprime le courriel simulé dans la sortie d'erreur : aucun courriel réel n'est envoyé.

### Test d'intégration qui appelle réellement le LLM

Le test ci-dessous envoie des notes synthétiques (aucune donnée QIMA ou rapport fourni) au fournisseur configuré. Il peut générer des frais. Il est désactivé par défaut ; il faut l'activer volontairement et utiliser une clé que tu es autorisé à employer :

```bash
export OPENAI_API_KEY="..."
export RUN_LLM_INTEGRATION_TESTS=1
python -m unittest discover -s tests -p "test_llm_integration.py" -v
```

Le test échoue si le fournisseur n'est pas joignable ou si les comptes extraits sont incorrects. Sans la variable `RUN_LLM_INTEGRATION_TESTS=1` et une clé, il est marqué « skipped » et aucun appel réseau n'est effectué. La clé doit venir d'un compte dont tu as l'autorisation ; ne demande pas ni n'utilise une clé QIMA sans accord explicite. L'environnement d'évaluation n'a pas exécuté ce test avec un vrai fournisseur.

## Règles métier

Une alerte est déclenchée si **au moins une** de ces conditions est vraie :

- défauts majeurs / produits fabriqués **> 1 %** ;
- défauts mineurs / produits fabriqués **> 3 %** ;
- (défauts majeurs + mineurs) / produits fabriqués **> 3,5 %**.

Les taux sont calculés puis comparés aux seuils en nombres flottants. Les comparaisons sont strictes : une valeur exactement égale au seuil ne déclenche pas d'alerte. Une tolérance numérique minuscule évite qu'un arrondi binaire ne fasse apparaître un dépassement à l'égalité mathématique. Si le nombre est manquant ou si sa confiance est inférieure à `MIN_EXTRACTION_CONFIDENCE` (0,5), le rapport est envoyé en revue humaine. Le seuil 0,5 est un choix de démonstration, pas un seuil validé ou calibré sur des données métier ; la valeur exacte 0,5 est acceptée.

Exemple avec 10 000 produits : 100 défauts majeurs correspondent exactement à 1 % et ne déclenchent pas seuls une alerte majeure ; 101 dépassent le seuil. De même, 300 défauts mineurs correspondent à 3 % et 301 le dépassent ; 350 défauts au total correspondent à 3,5 % et 351 le dépassent. Les trois règles sont indépendantes : les défauts majeurs et mineurs doivent être examinés séparément et ensemble.

Le code ne déduit pas la gravité d'un défaut à partir du texte : il utilise le champ d'audit majeur ou mineur dans lequel la note se trouve. Les exemples du corpus suggèrent que des problèmes fonctionnels ou électriques sont souvent consignés dans les notes majeures et que des défauts cosmétiques figurent dans les notes mineures, mais cette catégorisation doit être confirmée par la définition métier QIMA.

## Mesures du pipeline

La sortie JSON présente :

- **complétude d'extraction** : champs de défauts ayant un nombre extrait / champs attendus ;
- **confiance moyenne** : confiance rapportée par l'extracteur pour les nombres obtenus (estimation du modèle, pas une probabilité calibrée) ;
- **temps moyen et total** : durée de traitement des rapports ;
- **exactitude d'extraction et de classification du benchmark**, lorsqu'un fichier d'annotations est fourni.

`data/golden_labels.json` annote les 12 rapports fournis. Le score obtenu mesure uniquement la correspondance sur ce petit échantillon et ne prédit pas la performance sur des rapports futurs. Les taux de défauts figurant dans les décisions sont des mesures de production, pas des métriques de qualité du pipeline.

Pour désactiver les annotations d'exemple ou fournir les vôtres :

```bash
python -m qima_quality --golden /chemin/vers/annotations.json
python -m qima_quality --golden /chemin/inexistant.json
```

Le fichier d'annotations doit avoir la forme :

```json
{
  "labels": {
    "EU-BER-002": { "major_defects": 0, "minor_defects": 31 }
  }
}
```

## Organisation

- `qima_quality/pipeline.py` : extracteurs, validation, règles métier, notifications et métriques ;
- `qima_quality/cli.py` : options de lancement et configuration ;
- `data/inspection_reports/` : rapports fournis ;
- `data/golden_labels.json` : annotations de référence du corpus d'exemple ;
- `tests/` : tests unitaires des formulations, seuils et du traitement complet ;
- `tests/test_openai_extractor.py` : tests hors ligne de l'adaptateur API avec réponses simulées ;
- `tests/test_llm_integration.py` : test réel facultatif du fournisseur LLM, activé par variables d'environnement ;
- `docs/presentation-technique.md` : présentation orale de cinq minutes et réponses détaillées aux questions techniques ;
- `docs/preuves-criteres-evaluation.md` : document complémentaire avec les preuves reliées à chaque critère d'évaluation.

## Explication pour la présentation

1. **Chargement** : chaque fichier est validé ; le pipeline récupère l'identifiant du site, le volume produit et les deux notes d'audit.
2. **Extraction** : un extracteur remplit les comptes de défauts majeurs et mineurs. Le mode LLM renvoie aussi confiance et justification. Un compte incertain n'est jamais remplacé silencieusement par zéro.
3. **Décision** : les pourcentages sont calculés à partir du volume produit, puis comparés individuellement aux trois seuils.
4. **Action** : une alerte est simulée si un seuil est dépassé ; une revue humaine est simulée si le rapport ou son extraction n'est pas exploitable.
5. **Évaluation** : les métriques jugent le comportement du pipeline (exhaustivité, confiance, latence, concordance avec des annotations), et non la qualité de fabrication.

Sur les données fournies, le mode local extrait les 24 comptes annotés et déclenche une alerte pour `NA-CHI-021`, où 1 300 défauts mineurs sont rapportés sur 6 100 produits. Ce résultat valide le mode de démonstration local ; les résultats LLM dépendent du fournisseur et doivent être évalués avec les annotations avant usage.
