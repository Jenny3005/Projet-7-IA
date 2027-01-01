# Instructions agent : entraînement et modèle

`ENGINE/P1…P10` est le travail des membres du groupe : ne pas le modifier sans demande.

## 1. Entraîner sur Kaggle

Dans `ENGINE/kaggle_entrainement/` (voir son `README.md`) :

```bash
python reduire.py DOSSIER_DES_ZIPS SORTIE.zip   # photos réduites avant l'envoi
./envoyer.sh essai                              # fausses images, pour tester le code
./envoyer.sh squelette                          # CNN sur squelette, environ 50 min
```

Variable `KAGGLE` : chemin de la commande `kaggle` si elle n'est pas dans le `PATH`. Tout est privé.
Les résultats vont dans `resultats/`, ignoré par Git.

## 2. Règles de mesure

- Validation croisée **par personne** : une personne n'est jamais dans l'entraînement et dans le test.
- Durée d'entraînement fixe, sans arrêt choisi sur les personnes testées.
- Main non trouvée = réponse `aucun_geste`, comptée dans le score.

## 3. Résultats (1er janvier 2027, 1 636 photos, 9 personnes, 4 groupes)

| Modèle | Score |
|---|---|
| CNN sur photos recadrées | 21 % |
| **CNN sur squelette** (`cnn_v4_squelette`, en service) | **69 %** (71 % quand la main est trouvée) |

`cnn_v3` : 54,8 %, mais les mêmes personnes pouvaient être dans l'entraînement et le test. Ce chiffre
n'est **pas comparable** aux autres. Sur les photos de Lionel, jamais vues : 23 % pour `cnn_v3`, 87 % pour
le squelette.

Points faibles : `aucun_geste` (confondu avec `main_ouverte`), `coeur`, `deux_pouces`, `un_doigt`.
Pistes : plus de personnes, refaire ces gestes, retirer les mains ouvertes de `aucun_geste`.

## 4. Mettre un modèle en service

```bash
python ENGINE/export_onnx/exporter.py MODELE.keras --recadrage squelette --precision 0.69 \
    --protocole "comment le score a été mesuré" --labels labels.json
```

Puis les tests du BACKEND. La précision donnée est affichée sur le site : mettre le vrai score.
