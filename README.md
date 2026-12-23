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
1. Installer Python 3.10 ou 3.11
2. pip install -r requirements.txt

## Organisation du dépôt
- donnees/ : préparation et découpage de la base
- pretraitement/ : chargement, normalisation, augmentation
- modeles/ : CNN et MobileNet
- evaluation/ : métriques, analyse des erreurs, robustesse
- application/ : webcam et actions
- rapport/ : rapport et figures

## Équipe
[Noms des membres et rôles]