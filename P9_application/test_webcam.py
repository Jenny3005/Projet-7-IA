
import cv2
import numpy as np

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Impossible d'ouvrir la webcam.")
    exit()

TAILLE = 400

while True:
    ret, image = camera.read()

    if not ret:
        break

    hauteur, largeur = image.shape[:2]

    # Zone de capture centrale
    x1 = (largeur - TAILLE) // 2
    y1 = (hauteur - TAILLE) // 2
    x2 = x1 + TAILLE
    y2 = y1 + TAILLE

    # Dessiner le rectangle
    cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)

    # Récupérer uniquement la zone
    zone = image[y1:y2, x1:x2]

    # Conversion BGR vers RGB
    zone_rgb = cv2.cvtColor(zone, cv2.COLOR_BGR2RGB)

    # Redimensionnement en 128x128
    zone_128 = cv2.resize(zone_rgb, (128, 128))

    # Normalisation entre 0 et 1
    zone_norm = zone_128.astype(np.float32) / 255.0

    cv2.imshow("Webcam", image)
    cv2.imshow("Zone preparee", cv2.cvtColor(zone_128, cv2.COLOR_RGB2BGR))

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()
