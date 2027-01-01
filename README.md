# Reconnaissance des gestes de la main par CNN

Projet 7 : système de reconnaissance de 10 gestes de la main en temps réel
avec un réseau de neurones convolutif (CNN), à partir d'une webcam.

## Gestes reconnus
poing, main_ouverte, pouce, v, un_doigt, coeur, appel, corne,
deux_pouces, ok, plus la classe aucun_geste.

## Données
Les images ne sont pas sur GitHub (trop lourdes).
Lien du Drive : https://drive.google.com/drive/folders/17HmZYGN5g2BV3bb-5zYFOv-6EGC93sul?usp=drive_link

## Installation
1. Installer Python 3.11
2. `pip install -r requirements.txt`
3. Télécharger `cnn_v3.keras` depuis le Drive (`Resultats/resultats_cnn/`)
   et le mettre dans `P5_cnn_construction/resultats_cnn/`
4. `python P9_application/handvision_app.py`

## Organisation du dépôt
- `P2_analyse_erreurs/` : analyse des erreurs et Grad-CAM
- `P3_preparation_base/` : collecte et préparation des images
- `P4_pretraitement/` : chargement, normalisation, augmentation, recadrage
- `P5_cnn_construction/` : construction et entraînement du CNN
- `P8_robustesse/` : tests de robustesse
- `P9_application/` : application webcam
- `kaggle_entrainement/` : nettoyage, test par personne et entraînement sur Kaggle

## Équipe
[Noms des membres et rôles]