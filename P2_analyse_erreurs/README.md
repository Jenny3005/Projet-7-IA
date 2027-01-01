# P2 — Analyse des erreurs et visualisation (CNN v3)

Responsable : Destinos

## Référence
- Modèle principal : `cnn_v3.keras`
- Étiquettes : `labels.json` du même dossier `resultats_cnn`
- Base de test : `2_Base_nettoyee/test`
- Taille des images : 128 × 128 RGB
- Classes : 11, dans l'ordre défini dans `labels.json`

## Installation (Python 3.11.9)

```powershell
python -m pip install tensorflow numpy matplotlib pillow scikit-learn
```

## Commande depuis la racine de Projet-7-IA

```powershell
python P2_analyse_erreurs/analyse_erreurs.py `
  --modele "resultats_cnn/cnn_v3.keras" `
  --test "2_Base_nettoyee/test" `
  --labels "resultats_cnn/labels.json" `
  --sortie "P2_analyse_erreurs/resultats_cnn_v3"
```

Adapter `resultats_cnn` si le dossier est placé sous `Resultats/`.

## Fichiers produits

- `matrice_confusion_cnn_v3.png`
- `galerie_erreurs_cnn_v3.png`
- `images_mal_classees_cnn_v3.csv`
- `gestes_confondus_cnn_v3.csv`
- `principales_confusions_cnn_v3.png`
- `gradcam_cnn_v3.png`
- `rapport_classification_cnn_v3.txt`

## Prétraitement et précautions

Le code P5 fourni prépare les images en RGB, les recadre au format carré et les redimensionne en 128 × 128. Le CNN n'a pas de couche `Rescaling` : le script divise donc les pixels par 255 avant la prédiction. Les fichiers de `resultats_cnn_v3` (9,13 %) ont été produits sans cette division : ils sont faux et doivent être régénérés.

Avant de comparer les résultats au rapport d'entraînement, vérifier que la base de test utilisée est exactement la même version et le même ensemble d'images. Le script imprime le nombre d'images réellement trouvées.

Le Grad-CAM est une explication visuelle indicative : les zones colorées correspondent à l'influence des activations sur la classe prédite, pas à une preuve de raisonnement du modèle.
