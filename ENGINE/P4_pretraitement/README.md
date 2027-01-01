# Dossier de P4 : chargement, normalisation et augmentation
# README --- Prétraitement des images pour la reconnaissance de gestes

## 1. Présentation

Le fichier `pretraitement.py` met en place le chargement, le
prétraitement, la normalisation et l'augmentation des images utilisées
dans un projet de reconnaissance de gestes de la main comportant **11
classes**.

Il fournit deux fonctions principales :

-   `charger_donnees(racine)` : charge les ensembles d'entraînement, de
    validation et de test depuis une arborescence de dossiers.
-   `pretraiter_image(image_bgr)` : prépare une image provenant d'OpenCV
    afin de la transmettre au modèle en prédiction.

**Périmètre :** ce fichier définit la préparation des données. Il ne
définit pas l'architecture du modèle ni tous les hyperparamètres de son
entraînement (par exemple le nombre d'époques, l'optimiseur ou le taux
d'apprentissage).

## 2. Classes reconnues

L'ordre des classes est explicitement fixé dans le code par la constante
`CLASSES` :

1.  `appel`
2.  `aucun_geste`
3.  `coeur`
4.  `corne`
5.  `deux_pouces`
6.  `main_ouverte`
7.  `ok`
8.  `poing`
9.  `pouce`
10. `un_doigt`
11. `v`

Les étiquettes sont chargées avec `label_mode="categorical"` : elles
sont donc représentées sous forme catégorielle (one-hot).

## 3. Paramètres exacts définis dans le code

### 3.1 Paramètres généraux

  ------------------------------------------------------------------------
  Paramètre                            Valeur exacte Rôle
  --------------------- ---------------------------- ---------------------
  `TAILLE`                              `(128, 128)` Dimensions finales
                                                     des images : 128 ×
                                                     128 pixels

  `CLASSES`                  11 classes, ordre listé Noms et ordre des
                                           ci-dessus classes

  `BATCH`                                       `32` Nombre d'images par
                                                     lot après
                                                     regroupement

  `GRAINE`                                      `42` Graine utilisée pour
                                                     les opérations de
                                                     mélange
  ------------------------------------------------------------------------

### 3.2 Chargement des images

La fonction `tf.keras.utils.image_dataset_from_directory()` est appelée
avec les paramètres suivants :

  -----------------------------------------------------------------------
  Paramètre                           Valeur exacte
  ----------------------------------- -----------------------------------
  `class_names`                       `CLASSES`

  `label_mode`                        `"categorical"`

  `color_mode`                        `"rgb"`

  `image_size`                        `TAILLE`, soit `(128, 128)`

  `crop_to_aspect_ratio`              `True`

  `batch_size`                        `None` au chargement initial

  `shuffle`                           Valeur de `entrainement` : `True`
                                      pour train, `False` pour validation
                                      et test

  `seed`                              `GRAINE`, soit `42`
  -----------------------------------------------------------------------

Le recadrage adapté au ratio d'image est activé afin d'obtenir le format
demandé sans étirer directement l'image pour lui faire changer de
proportions.

### 3.3 Normalisation

La normalisation est définie par :

``` python
normalisation = layers.Rescaling(1.0 / 255)
```

Chaque valeur de pixel est divisée par 255. Les pixels passent ainsi de
l'échelle habituelle `[0, 255]` à l'intervalle `[0, 1]`.

Formule :

\[ pixel\_{normalisé} = `\frac{pixel_{original}}{255}`{=tex} \]

Cette opération est appliquée aux trois ensembles : entraînement,
validation et test.

### 3.4 Augmentation des données

Les transformations sont regroupées dans une séquence Keras nommée
`augmentation`. Les paramètres exacts sont :

  ----------------------------------------------------------------------------------------------------
  Transformation          Paramètre exact dans le code                         Effet configuré
  ----------------------- ---------------------------------------------------- -----------------------
  Rotation aléatoire      `RandomRotation(0.04, fill_mode="nearest")`          Facteur de rotation de
                                                                               0,04, soit environ
                                                                               ±14,4° (arrondi à ±15°)

  Translation aléatoire   `RandomTranslation(0.1, 0.1, fill_mode="nearest")`   Déplacement horizontal
                                                                               et vertical jusqu'à 10
                                                                               %

  Zoom aléatoire          `RandomZoom((-0.15, 0.15), fill_mode="nearest")`     Variation de zoom selon
                                                                               le facteur compris
                                                                               entre −0,15 et +0,15

  Luminosité aléatoire    `RandomBrightness(0.2, value_range=(0.0, 1.0))`      Facteur de variation de
                                                                               luminosité de 0,2, avec
                                                                               une plage de référence
                                                                               `[0, 1]`
  ----------------------------------------------------------------------------------------------------

Pour les transformations géométriques, `fill_mode="nearest"` indique que
les zones créées aux bords sont remplies à partir des valeurs de pixels
les plus proches.

**Aucun retournement horizontal n'est appliqué.** Le code le précise
explicitement : `pas de retournement horizontal`.

L'augmentation est exécutée avec `training=True` dans `_augmenter()`,
puis les valeurs sont limitées à l'intervalle `[0, 1]` par
`tf.clip_by_value(images, 0.0, 1.0)`.

### 3.5 Mélange, lots, cache et préchargement

Après la normalisation, le pipeline applique `cache()` aux données. Pour
l'ensemble d'entraînement uniquement, il applique ensuite :

-   `shuffle(2000, seed=42)` : mélange avec une taille de buffer de 2
    000 et une graine de 42 ;
-   `batch(32)` : constitution de lots de 32 images ;
-   l'augmentation des images après le regroupement en lots.

Enfin, les trois ensembles utilisent `prefetch(tf.data.AUTOTUNE)` pour
permettre le préchargement des lots.

## 4. Traitement appliqué à chaque ensemble

  ---------------------------------------------------------------------------
  Opération          Entraînement         Validation             Test
  --------------- ------------------- ------------------- -------------------
  Chargement en           Oui                 Oui                 Oui
  RGB                                                     

  Dimensions 128          Oui                 Oui                 Oui
  × 128                                                   

  Recadrage selon         Oui                 Oui                 Oui
  le ratio                                                

  Normalisation           Oui                 Oui                 Oui
  par 1/255                                               

  Mise en cache           Oui                 Oui                 Oui
  (`cache`)                                               

  Mélange initial         Oui                 Non                 Non
  (`shuffle` du                                           
  chargeur)                                               

  Mélange avec            Oui                 Non                 Non
  buffer de 2 000                                         

  Lots de 32              Oui                 Oui                 Oui
  (`batch`)                                               

  Rotation                Oui                 Non                 Non
  aléatoire                                               

  Translation             Oui                 Non                 Non
  aléatoire                                               

  Zoom aléatoire          Oui                 Non                 Non

  Variation de            Oui                 Non                 Non
  luminosité                                              

  Limitation des          Oui             Sans objet          Sans objet
  pixels à                                                
  `[0, 1]` après                                          
  augmentation                                            

  Préchargement           Oui                 Oui                 Oui
  (`prefetch`)                                            
  ---------------------------------------------------------------------------

L'augmentation est donc réservée à l'entraînement. Les données de
validation et de test ne subissent pas ces transformations aléatoires.

## 5. Organisation attendue des dossiers

La fonction `charger_donnees()` recherche les dossiers d'entraînement
sous le nom `train` ou `entrainement`, le dossier de validation sous le
nom `val` ou `validation`, ainsi que le dossier `test`.

Exemple d'organisation :

``` text
2_Base_nettoyee/
├── train/
│   ├── appel/
│   ├── aucun_geste/
│   ├── coeur/
│   ├── corne/
│   ├── deux_pouces/
│   ├── main_ouverte/
│   ├── ok/
│   ├── poing/
│   ├── pouce/
│   ├── un_doigt/
│   └── v/
├── val/
│   ├── appel/
│   ├── ... (les autres classes)
│   └── v/
└── test/
    ├── appel/
    ├── ... (les autres classes)
    └── v/
```

Chaque dossier de classe doit contenir les images correspondantes. Les
noms des sous-dossiers doivent correspondre exactement aux noms et à
l'ordre définis dans `CLASSES`.

## 6. Utilisation pour charger les données

Placer `pretraitement.py` dans un emplacement accessible depuis le
script d'entraînement, puis importer la fonction :

``` python
from pretraitement import charger_donnees

train, val, test = charger_donnees("chemin/vers/2_Base_nettoyee")
```

Les trois objets retournés sont des jeux de données TensorFlow
(`tf.data.Dataset`) prêts à être consommés par le modèle.

Exemple de vérification :

``` python
images, labels = next(iter(train))

print("Forme des images :", images.shape)
print("Forme des labels :", labels.shape)
print("Minimum :", float(tf.reduce_min(images)))
print("Maximum :", float(tf.reduce_max(images)))
```

Avec un lot complet, la forme attendue des images est généralement
`(32, 128, 128, 3)` et celle des étiquettes `(32, 11)`.

## 7. Prétraitement d'une image provenant d'OpenCV

La fonction `pretraiter_image(image_bgr)` applique un chemin de
traitement destiné à l'inférence en temps réel :

1.  reçoit une image OpenCV au format BGR, avec des valeurs de pixels de
    0 à 255 ;
2.  calcule un recadrage carré au centre de l'image ;
3.  convertit l'image de BGR vers RGB avec `cv2.COLOR_BGR2RGB` ;
4.  redimensionne l'image à `(128, 128)` avec `cv2.INTER_AREA` ;
5.  convertit les valeurs en `float32` ;
6.  divise les pixels par 255 ;
7.  ajoute une dimension de lot.

Exemple :

``` python
proba = modele.predict(pretraiter_image(zone_main), verbose=0)
```

La forme du tableau retourné est `(1, 128, 128, 3)`, correspondant à une
image RGB normalisée prête à être transmise au modèle.

## 8. Dépendances

Le code importe les bibliothèques suivantes :

-   Python ;
-   TensorFlow (`tensorflow`) et ses couches Keras ;
-   OpenCV (`cv2`) ;
-   NumPy (`numpy`).

Le bloc de test du fichier utilise également Matplotlib
(`matplotlib.pyplot`) pour enregistrer une planche d'exemples augmentés.

Installation indicative des dépendances :

``` bash
pip install tensorflow opencv-python numpy matplotlib
```

## 9. Test rapide du script

Le fichier peut être exécuté directement avec le chemin du dossier de
données :

``` bash
python pretraitement.py chemin/vers/2_Base_nettoyee
```

Le test charge les trois ensembles, récupère un lot d'entraînement,
affiche sa forme et les valeurs minimale et maximale, puis enregistre
une planche de neuf exemples augmentés sous le nom
`exemples_augmentation.png` (si le lot contient suffisamment d'images).

## 10. Paramètres d'entraînement non définis dans ce fichier

Il est important de ne pas confondre les paramètres de prétraitement
ci-dessus avec les hyperparamètres de l'apprentissage du modèle.

Le fichier `pretraitement.py` ne précise pas :

-   l'architecture du réseau neuronal ;
-   l'optimiseur (Adam, SGD, etc.) ;
-   le taux d'apprentissage (`learning rate`) ;
-   le nombre d'époques (`epochs`) ;
-   la fonction de perte utilisée lors de la compilation du modèle ;
-   les métriques d'évaluation ;
-   les mécanismes d'arrêt anticipé ou de sauvegarde du meilleur modèle.

Le commentaire du code indique `categorical_crossentropy` comme perte
associée aux labels catégoriels, mais la compilation effective du modèle
doit être vérifiée dans le script d'entraînement.

## 11. Récapitulatif des valeurs à retenir

  Élément                                        Valeur
  ---------------------------------------------- -------------------------
  Nombre de classes                              11
  Taille des images                              128 × 128
  Canaux                                         RGB (3)
  Normalisation                                  Division par 255
  Intervalle des pixels                          `[0, 1]`
  Rotation                                       `0.04` (environ ±14,4°)
  Translation horizontale                        `0.1` (10 %)
  Translation verticale                          `0.1` (10 %)
  Zoom                                           `(-0.15, 0.15)`
  Luminosité                                     `0.2`
  Remplissage des transformations géométriques   `nearest`
  Retournement horizontal                        Désactivé
  Batch size                                     `32`
  Graine aléatoire                               `42`
  Buffer de mélange d'entraînement               `2000`
  Augmentation                                   Entraînement uniquement
  Préchargement                                  `tf.data.AUTOTUNE`

**Source des paramètres :** constantes, fonctions et pipeline définis
dans `pretraitement.py`. Les valeurs de ce README reprennent les
paramètres présents dans ce fichier ; elles ne constituent pas une
supposition sur les hyperparamètres définis ailleurs dans le projet.

Responsable : [Jaurès]

