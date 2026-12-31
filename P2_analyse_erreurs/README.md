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

Le code P5 fourni prépare les images en RGB, les recadre au format carré et les redimensionne en 128 × 128. Le CNN comporte une couche interne `Rescaling(1/255)`. Le script transmet donc au modèle les pixels RGB en float32 dans l'intervalle 0–255. Il ne faut pas appliquer une deuxième normalisation.

Avant de comparer les résultats au rapport d'entraînement, vérifier que la base de test utilisée est exactement la même version et le même ensemble d'images. Le script imprime le nombre d'images réellement trouvées.

Le Grad-CAM est une explication visuelle indicative : les zones colorées correspondent à l'influence des activations sur la classe prédite, pas à une preuve de raisonnement du modèle.
