# Université d'Abomey-Calavi
## Institut de Formation et de Recherche en Informatique

**Groupe 17 — Année académique 2026–2027**

# Développement d'un système intelligent de reconnaissance des gestes de la main
### HandVision AI

> **Version de travail.** Ce document reprend le plan de l'ancien rapport et
> intègre les résultats vérifiés dans le projet. Les informations encore à
> confirmer avant le rendu final sont signalées dans la dernière section.

## Résumé

Ce rapport présente la conception et la réalisation de HandVision AI, un
système de reconnaissance de configurations de la main à partir d'une webcam.
La base d'images, constituée par les dix membres du groupe à l'aide de leurs
téléphones, comprend **1 466 images** réparties en onze classes : dix gestes
et la classe `aucun_geste`. Les ensembles d'entraînement, de validation et de
test contiennent respectivement 1 021, 215 et 230 images.

Les images sont chargées en RGB, recadrées au centre en carré, redimensionnées
à 128 × 128 pixels et normalisées entre 0 et 1. Le CNN comprend quatre blocs
convolutifs et une couche Softmax à onze sorties. Évalué avec le chargeur
officiel du projet, le modèle `cnn_v3.keras` classe correctement 126 images du
jeu de test sur 230, soit **54,78 %**. Les essais de robustesse rapportent une
précision de 53,5 % sur les images normales, de 13,0 % en faible luminosité et
de 8,3 % en présence de bruit.

L'application utilise le CNN comme classifieur principal. MediaPipe détecte
les mains et fournit des points de repère ; lorsque la réponse du CNN est
`aucun_geste` ou que sa confiance est sous le seuil défini, des règles
géométriques tentent de reconnaître certaines poses. Le geste reconnu est
associé à une action prédéfinie.

**Mots-clés :** reconnaissance de gestes, vision par ordinateur, réseau de
neurones convolutif, interaction homme-machine, webcam, temps réel, TensorFlow,
Keras, OpenCV, MediaPipe.

## 1. Introduction

### 1.1 Contexte

La reconnaissance des gestes de la main est une application de la vision par
ordinateur et de l'interaction homme-machine. Elle consiste à identifier la
configuration de la main dans une image ou dans les images successives d'un
flux vidéo, afin de permettre une interaction sans contact physique.

Ce type d'interface peut servir, par exemple, à commander une présentation ou
un lecteur multimédia, à créer des interfaces sans contact, ou à enrichir des
jeux et des applications de réalité augmentée. Ces exemples décrivent des
usages possibles du domaine ; HandVision AI est un prototype limité aux gestes
et aux actions définis dans le projet.

Les réseaux de neurones convolutifs (CNN) sont largement utilisés pour la
classification d'images. À partir d'exemples, ils apprennent des
caractéristiques visuelles utiles, comme des contours et des formes, puis les
combinent pour produire une prédiction parmi les classes apprises.

### 1.2 Problématique

Comment concevoir un système capable d'identifier différentes configurations
de la main dans des images issues d'une webcam, de manière suffisamment fiable
face aux variations d'éclairage, d'orientation et d'arrière-plan, puis
d'associer le geste détecté à une action prédéfinie ?

### 1.3 Objectifs

Le projet poursuit les objectifs suivants :

- comprendre les principes du traitement d'images et des réseaux de neurones
  convolutifs ;
- constituer et organiser une base d'images représentant différents gestes ;
- prétraiter les images et augmenter la diversité des exemples d'entraînement ;
- concevoir, entraîner et évaluer un CNN pour classifier les gestes ;
- étudier les performances du modèle et sa sensibilité à certaines
  perturbations ;
- développer une application webcam qui utilise le CNN en premier recours et
  des règles géométriques basées sur MediaPipe en complément ;
- associer les gestes reconnus à des actions prédéfinies.

### 1.4 Organisation du travail

Le projet a été réalisé par un groupe de dix étudiants. Le travail a été
réparti entre la préparation des données, le prétraitement, la construction et
l'optimisation du modèle, l'évaluation, les tests de robustesse, l'analyse des
erreurs, l'application, les actions et la rédaction du rapport. La répartition
détaillée des tâches est à présenter en annexe A.

Le code source a été partagé sur un dépôt GitHub. Les images, les modèles
entraînés et certains résultats ont été partagés sur un espace Google Drive
commun.

### 1.5 Plan du rapport

Le chapitre 2 présente les notions théoriques utiles. Le chapitre 3 décrit la
base d'images et sa préparation. Le chapitre 4 détaille la méthodologie de
conception et d'entraînement du CNN. Le chapitre 5 présente les résultats et
les tests de robustesse. Le chapitre 6 décrit l'application webcam et son
fonctionnement hybride. Le chapitre 7 expose les difficultés, les limites et
les perspectives. Le chapitre 8 conclut le rapport.

## 2. Notions théoriques

### 2.1 Image numérique et prétraitement

Une image numérique en couleur peut être représentée par un tableau de pixels
comportant trois canaux : rouge, vert et bleu (RGB). Dans les images d'origine,
chaque canal est généralement codé sur une plage de 0 à 255. Pour fournir au
réseau des entrées de taille constante, les images du projet sont recadrées,
redimensionnées à 128 × 128 pixels et normalisées : chaque valeur de pixel est
ramenée entre 0 et 1.

### 2.2 Réseaux de neurones convolutifs

Un CNN apprend des représentations visuelles en appliquant des couches
successives. Les convolutions détectent des motifs locaux ; la fonction ReLU
introduit de la non-linéarité ; le Max Pooling réduit progressivement la
dimension des cartes de caractéristiques. La normalisation par lots aide à
stabiliser l'apprentissage. En fin de réseau, les caractéristiques sont
agrégées puis transmises à une couche de sortie Softmax, qui produit un score
pour chacune des classes.

Le Dropout désactive aléatoirement une partie des unités pendant l'entraînement
afin de limiter le surapprentissage. Les poids du réseau sont ajustés pour
minimiser une fonction de perte ; dans ce projet, l'entraînement utilise
l'entropie croisée catégorielle et l'optimiseur Adam.

### 2.3 Augmentation des données

L'augmentation consiste à produire des variantes des images d'entraînement,
par exemple en modifiant légèrement leur rotation, leur position, leur zoom ou
leur luminosité. Ces transformations enrichissent les exemples présentés au
réseau et visent à améliorer sa capacité à généraliser. Elles sont appliquées
aux données d'entraînement, et non au jeu de test.

### 2.4 Métriques d'évaluation

Les principales métriques utilisées sont :

- **Exactitude (accuracy)** : proportion de toutes les images correctement
  classées ;
- **Précision** : proportion des prédictions d'une classe qui sont correctes ;
- **Rappel** : proportion des images d'une classe que le modèle retrouve ;
- **Score F1** : moyenne harmonique de la précision et du rappel ;
- **Matrice de confusion** : tableau qui compare les classes réelles et
  prédites, et met en évidence les confusions entre gestes.

## 3. Constitution de la base de données

### 3.1 Classes de gestes

La base comprend dix gestes et une classe `aucun_geste`. Deux gestes,
`coeur` et `deux_pouces`, sont réalisés avec les deux mains.

| Classe | Description |
|---|---|
| `appel` | Pouce et auriculaire écartés |
| `aucun_geste` | Absence de geste, main au repos ou transition |
| `coeur` | Cœur formé avec les deux mains |
| `corne` | Index et auriculaire levés |
| `deux_pouces` | Un pouce levé par main |
| `main_ouverte` | Main ouverte, doigts écartés |
| `ok` | Pouce et index formant un cercle |
| `poing` | Main fermée |
| `pouce` | Pouce levé, autres doigts fermés |
| `un_doigt` | Index levé |
| `v` | Index et majeur levés en V |

La classe `aucun_geste` permet au CNN de représenter les images ne montrant
pas l'un des gestes ciblés.

### 3.2 Collecte et organisation

Les images ont été collectées par les dix membres du groupe à l'aide de leurs
téléphones. La base nettoyée utilisée par le projet est nommée
`Base_nettoyee`. Les détails complets des conditions de prise de vue
(éclairage, arrière-plans et répartition exacte des images par contributeur)
restent à préciser dans la version finale.

### 3.3 Préparation et répartition des images

Le prétraitement utilisé par le projet charge les images en RGB, effectue un
recadrage carré centré, redimensionne chaque image à 128 × 128 pixels et
normalise les pixels entre 0 et 1.

La base est répartie en trois ensembles :

| Ensemble | Nombre d'images | Part approximative |
|---|---:|---:|
| Entraînement | 1 021 | 69,6 % |
| Validation | 215 | 14,7 % |
| Test | 230 | 15,7 % |
| **Total** | **1 466** | **100 %** |

La répartition est donc proche de 70 %, 15 % et 15 %. Le jeu de test est
utilisé pour évaluer le modèle séparément de son entraînement.

## 4. Méthodologie de conception du CNN

### 4.1 Environnement logiciel

Le projet utilise Python, TensorFlow et Keras pour le réseau de neurones,
NumPy pour le calcul numérique et OpenCV pour le traitement d'images et la
capture webcam. MediaPipe est employé par l'application pour détecter les mains
et extraire leurs points de repère.

### 4.2 Prétraitement et augmentation

Le chargeur d'images prépare les entrées au format attendu par le réseau :
RGB, recadrage carré centré, taille 128 × 128 et valeurs normalisées entre 0 et
1. L'augmentation est appliquée uniquement aux images d'entraînement :

- rotations d'environ ±15° ;
- translations horizontales et verticales jusqu'à 10 % ;
- zooms d'environ ±15 % ;
- variations de luminosité.

### 4.3 Architecture du CNN

Le modèle évalué est constitué de quatre blocs convolutifs successifs.
Chaque bloc comprend une convolution 2D de taille 3 × 3, une normalisation par
lots, une activation ReLU et un Max Pooling.

| Bloc | Nombre de filtres |
|---|---:|
| 1 | 32 |
| 2 | 64 |
| 3 | 128 |
| 4 | 256 |

Après l'extraction des caractéristiques, une couche Global Average Pooling
les agrège. Une couche Dropout de 0,4 est appliquée avant la couche de sortie,
une couche Dense de onze neurones avec activation Softmax.

### 4.4 Entraînement

L'entraînement utilise l'optimiseur Adam avec un taux d'apprentissage initial
de 0,001, la fonction de perte Categorical Crossentropy et des lots de
32 images. Le nombre maximal d'époques est fixé à 150.

Le script prévoit EarlyStopping sur la perte de validation, avec une patience
de 20 époques et restauration des meilleurs poids. ReduceLROnPlateau réduit le
taux d'apprentissage lorsque la perte de validation cesse de diminuer, tandis
que ModelCheckpoint sauvegarde le meilleur modèle selon cette perte.

## 5. Résultats et évaluation

### 5.1 Évaluation globale

Le modèle `cnn_v3.keras` a été évalué avec le chargeur officiel du projet sur
les 230 images du jeu de test. Il a correctement classé 126 images, soit une
exactitude de **54,78 %**.

### 5.2 Résultats par classe

| Classe | Précision | Rappel | F1-score | Images test |
|---|---:|---:|---:|---:|
| `appel` | 0,60 | 0,29 | 0,39 | 21 |
| `aucun_geste` | 0,59 | 0,68 | 0,63 | 19 |
| `coeur` | 0,65 | 0,72 | 0,68 | 18 |
| `corne` | 0,44 | 0,21 | 0,29 | 19 |
| `deux_pouces` | 0,74 | 0,74 | 0,74 | 19 |
| `main_ouverte` | 0,52 | 0,65 | 0,58 | 23 |
| `ok` | 0,52 | 0,55 | 0,53 | 22 |
| `poing` | 0,86 | 0,55 | 0,67 | 22 |
| `pouce` | 0,62 | 0,36 | 0,46 | 22 |
| `un_doigt` | 0,44 | 0,61 | 0,51 | 23 |
| `v` | 0,38 | 0,68 | 0,49 | 22 |

Les meilleurs F1-scores de cette évaluation concernent `deux_pouces` (0,74),
`coeur` (0,68) et `poing` (0,67). Les rappels les plus faibles concernent
`corne` (0,21), `appel` (0,29) et `pouce` (0,36). Ces résultats mesurent la
classification d'images de test ; ils ne garantissent pas la même performance
avec une webcam.

![Matrice de confusion du CNN](P5_cnn_construction/resultats_cnn/matrice_confusion.png)

Les courbes d'apprentissage peuvent compléter cette analyse :

![Évolution de l'exactitude](P5_cnn_construction/resultats_cnn/courbe_accuracy.png)

![Évolution de la perte](P5_cnn_construction/resultats_cnn/courbe_loss.png)

### 5.3 Tests de robustesse

Les essais de robustesse appliquent des perturbations aux images de test sans
réentraîner le CNN.

| Condition | Perturbation | Exactitude rapportée |
|---|---|---:|
| Images normales | Aucune | 53,5 % |
| Flou | Filtre gaussien 5 × 5 | 53,9 % |
| Faible luminosité | Intensité multipliée par 0,4 | 13,0 % |
| Rotation | +20° | 45,7 % |
| Rotation | −20° | 49,6 % |
| Zoom | ×1,3 | 54,8 % |
| Bruit | Bruit gaussien, écart-type 25 | 8,3 % |
| Photos supplémentaires | 20 photos | 10,0 % |

Les tests de robustesse et l'évaluation principale utilisent le même fichier
`cnn_v3.keras`. Toutefois,
les deux protocoles rapportent des exactitudes de référence différentes sur
les images normales : 53,5 % pour les essais de robustesse et 54,78 % pour
l'évaluation officielle. Ces valeurs sont donc présentées séparément ; l'écart
entre les résultats des deux scripts reste à expliquer.

Les résultats de robustesse indiquent une forte baisse en faible luminosité
et en présence de bruit. La légère hausse constatée pour le flou ou le zoom ne
permet pas, à elle seule, de conclure à une amélioration de la performance.
Les 20 photos supplémentaires sont un jeu distinct des 230 images de test.

## 6. Application temps réel

### 6.1 Fonctionnement hybride

L'application capture les images de la webcam avec OpenCV. MediaPipe détecte
les mains et fournit leurs points de repère. Le CNN du projet classe ensuite
l'image ; il constitue le classifieur principal.

Si le CNN prédit `aucun_geste` ou si sa confiance est sous le seuil défini dans
l'application, des règles géométriques fondées sur les points de repère
MediaPipe tentent de reconnaître certaines poses. Si aucune règle ne
s'applique, la prédiction du CNN est conservée.

Les rôles des deux composants sont distincts : le CNN a été entraîné sur
`Base_nettoyee`, tandis que MediaPipe utilise un détecteur pré-entraîné et des
règles géométriques qui n'ont pas appris les classes à partir de la base du
projet. Les scores de confiance attribués par ces règles ne sont pas des
probabilités produites par le CNN.

### 6.2 Association geste-action

L'application associe les gestes reconnus aux actions suivantes :

| Geste | Action associée |
|---|---|
| `appel` | Passer un appel |
| `coeur` | Exprimer son affection |
| `corne` | Geste des cornes |
| `deux_pouces` | Valider fortement |
| `main_ouverte` | Arrêter ou saluer |
| `ok` | Confirmer |
| `poing` | Fermer la main |
| `pouce` | Approuver |
| `un_doigt` | Pointer |
| `v` | Faire le signe V |
| `aucun_geste` | Aucune action |

Une capture d'écran de l'application en fonctionnement pourra être ajoutée
ici, avec un geste effectivement reconnu.

### 6.3 Observations en temps réel

Les essais webcam transmis montrent que certaines poses sont reconnues par le
CNN et que d'autres peuvent être reconnues par les règles MediaPipe. Les
résultats varient selon le geste et la pose présentée ; les observations
effectuées jusqu'ici ne permettent pas de garantir une reconnaissance fiable
dans toutes les conditions. Il serait utile de préciser l'ordinateur utilisé
et la fluidité observée lors des essais.

## 7. Difficultés, limites et perspectives

### 7.1 Difficultés et limites

- L'exactitude du CNN sur le jeu de test est de 54,78 %, ce qui montre que la
  classification reste perfectible.
- La base finale comprend 1 466 images réparties sur onze classes. Même après
  son enrichissement, elle reste limitée pour apprendre toutes les variations
  de poses, de personnes, d'éclairages et d'arrière-plans.
- Les performances sont inégales selon les classes : le rappel est notamment
  faible pour `corne`, `appel` et `pouce`.
- Les essais de robustesse rapportent une forte dégradation en faible
  luminosité et en présence de bruit.
- Les résultats sur des images statiques ne suffisent pas à caractériser les
  performances en webcam.
- Les règles géométriques MediaPipe ne couvrent que certaines poses et ne sont
  pas apprises à partir de la base du projet.
- Le système reconnaît des configurations statiques de la main ; il n'analyse
  pas la trajectoire de gestes dynamiques.
- Les métriques des scripts d'évaluation principaux et de robustesse diffèrent
  légèrement sur les images normales et méritent une vérification commune.

### 7.2 Perspectives

Les améliorations possibles sont d'enrichir la base avec davantage de
personnes, de conditions d'éclairage et d'arrière-plans, puis de réévaluer le
modèle sur des images collectées séparément. Il serait également utile
d'améliorer la robustesse aux images sombres et bruitées, de compléter les
règles pour les poses moins bien reconnues et de tester de façon systématique
les performances webcam. Une extension future pourrait porter sur la
reconnaissance de gestes dynamiques à partir de séquences vidéo.

## 8. Conclusion

HandVision AI réunit une base d'images de onze classes, un CNN entraîné sur
cette base et une application webcam qui complète la classification du CNN
par des règles géométriques fondées sur MediaPipe. Le modèle `cnn_v3.keras`
obtient une exactitude de 54,78 % sur le jeu de test. Les essais de robustesse
mettent en évidence une forte sensibilité à la faible luminosité et au bruit,
tandis que les essais webcam montrent des résultats variables selon les
gestes.

Le projet a permis de parcourir les principales étapes d'un système de
classification d'images, de la préparation des données à l'intégration dans
une application. L'enrichissement des données et la vérification des
protocoles d'évaluation constituent des étapes importantes pour améliorer et
documenter les performances du système.

## Références

- LeCun, Y., Bottou, L., Bengio, Y. et Haffner, P. (1998).
  *Gradient-based learning applied to document recognition*.
  Proceedings of the IEEE, 86(11), 2278–2324.
- Kingma, D. P. et Ba, J. (2015).
  *Adam: A Method for Stochastic Optimization*. ICLR.
- Documentation TensorFlow et Keras : <https://www.tensorflow.org/>
  et <https://keras.io/>.
- Documentation OpenCV : <https://docs.opencv.org/>.
- Documentation MediaPipe : <https://ai.google.dev/edge/mediapipe>.
- Documentation scikit-learn : <https://scikit-learn.org/>.

## Éléments à compléter avant le rendu final

- Les conditions de collecte des images et, si possible, les effectifs par
  contributeur.
- La répartition détaillée du travail en annexe A.
- Une capture d'écran de l'application et une planche d'exemples des onze
  classes.
- Les conditions matérielles des essais webcam et la fluidité observée.
- La réconciliation de l'écart entre les exactitudes normales de 53,5 % et
  54,78 %, obtenues par les deux scripts d'évaluation.
- Les liens du dépôt GitHub et de l'espace de données, selon les règles de
  diffusion de l'équipe.
