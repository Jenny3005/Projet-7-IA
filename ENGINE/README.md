# ENGINE : le modèle

Lancer les commandes **depuis ce dossier** (`cd ENGINE`).

| Dossier | Contenu |
|---|---|
| `P2_analyse_erreurs/` | analyse des erreurs et Grad-CAM |
| `P3_preparation_base/` | collecte et préparation des images, détecteur de mains MediaPipe |
| `P4_pretraitement/` | chargement, normalisation, augmentation |
| `P5_cnn_construction/` | construction et entraînement du CNN |
| `P8_robustesse/` | tests de robustesse |
| `P9_application/` | application de bureau |
| `kaggle_entrainement/` | nettoyage, test par personne et entraînement sur Kaggle |
| `export_onnx/` | conversion d'un modèle `.keras` pour la démo web |
| `Resultats/`, `preparer_dataset.py` | résultats et découpage train / val / test |

## Application de bureau

1. Installer Python 3.11, puis `pip install -r requirements.txt`
2. Télécharger `cnn_v3.keras` depuis le Drive (`Resultats/resultats_cnn/`)
   et le mettre dans `P5_cnn_construction/resultats_cnn/`
3. `python P9_application/handvision_app.py`
