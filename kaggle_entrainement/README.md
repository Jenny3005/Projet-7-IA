# Entraînement sur Kaggle (étapes 1 à 3)

- `entrainement.py` : nettoyage, recadrage sur la main, séparation par personne, entraînement.
- `../P4_pretraitement/recadrage.py` : recadrage commun à l'entraînement et à l'application.
- `envoyer.sh` : envoi sur Kaggle, toujours en privé.

```bash
./envoyer.sh essai              # teste le code avec de fausses images
./envoyer.sh donnees DOSSIER    # DOSSIER contient les zips d'Images_brutes
./envoyer.sh entrainer          # entraînement réel
kaggle kernels output lioneltoton/handvision-cnn -p resultats
```

Trois versions sont comparées sur les mêmes plis : `origine` (comme cnn_v3),
`redressee` (photos remises droites) et `main` (recadrée sur la main).
Chaque personne est testée par un modèle qui ne l'a jamais vue.

Sorties : `comparaison.csv`, `rapport_classification.txt`, `matrice_confusion.png`,
`planches/` (à regarder pour repérer les mauvaises étiquettes), `base_128.zip`, `cnn_v4.keras`.

Les identifiants restent dans `~/.kaggle`. Ne jamais les mettre dans ce dépôt.
