# Entraînement sur Kaggle (étapes 1 à 3)

- `entrainement.py` : nettoyage, recadrage sur la main, séparation par personne, entraînement.
- `../../shared/handvision_commun/recadrage.py` : recadrage commun à l’entraînement et au BACKEND.
- `entrainement_squelette.py` : CNN sur le squelette dessiné par `../../shared/handvision_commun/squelette.py`.
- `reduire.py` : réduit les photos avant l'envoi.
- `envoyer.sh` : envoi sur Kaggle, toujours en privé.

```bash
./envoyer.sh essai              # teste le code avec de fausses images
./envoyer.sh donnees DOSSIER    # DOSSIER contient les zips d'Images_brutes
./envoyer.sh entrainer          # CNN sur photos (1er essai : 12 % sur des personnes jamais vues)
./envoyer.sh squelette          # CNN sur le squelette de la main
kaggle kernels output lioneltoton/handvision-cnn -p resultats
```

Trois versions sont comparées sur les mêmes plis : `origine` (comme cnn_v3),
`redressee` (photos remises droites) et `main` (recadrée sur la main).
Chaque personne est testée par un modèle qui ne l'a jamais vue.

Sorties : `comparaison.csv`, `rapport_classification.txt`, `matrice_confusion.png`,
`planches/` (à regarder pour repérer les mauvaises étiquettes), `base_128.zip`, `cnn_v4.keras`.

Les identifiants restent dans `~/.kaggle`. Ne jamais les mettre dans ce dépôt.

## Mettre le nouveau modèle dans la démo

```bash
cd ../export_onnx && pip install -r requirements.txt
python exporter.py ../kaggle_entrainement/resultats/cnn_v4.keras --recadrage main \
  --precision 0.00 --protocole "personnes jamais vues à l'entraînement"
```

Remplacer `0.00` par la précision mesurée, et `main` par la version retenue par l'entraînement :
`centre` si c'est `origine` ou `redressee`. Les deux fichiers de `BACKEND/modele/` sont remplacés.
