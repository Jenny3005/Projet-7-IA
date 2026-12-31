# Robustesse (P8) – Onésimes

Ce script mesure la précision de `cnn_v3` quand les images sont dégradées.

## Fichiers
- `robustesse.py` : le code
- `tableau_robustesse.csv` : les résultats (précision en %)

## Fonctionnement du code
1. `preparer` : recadre l’image en carré au centre et la réduit à 128 × 128.
2. `charger` : lit les images ; le nom du dossier donne le geste.
3. `tests` : flou, lumière faible, rotation (±20°), zoom (×1,3) et bruit, avec OpenCV.
4. `mesurer` : calcule la précision du modèle (pixels de 0 à 1).
5. Le tableau est affiché et enregistré en CSV.

## Exécution
Ouvrir Google Colab, coller le script dans une cellule et lancer. Le Drive doit contenir un raccourci « Projet 7 IA » et le dossier `photos_extra` (un sous-dossier par geste).

## Conclusion
`cnn_v3` échoue en lumière faible, avec du bruit et sur de nouvelles photos.
