
import json
import math
import time
import sys
from collections import Counter, deque
from pathlib import Path

import cv2
import customtkinter as ctk
import mediapipe as mp
import numpy as np
import tkinter as tk

from PIL import Image, ImageTk
from tensorflow import keras

from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision


# ============================================================
# CHEMINS
# ============================================================

DOSSIER = Path(__file__).resolve().parent

MODELE_MAIN_PATH = (
    DOSSIER.parent
    / "P3_preparation_base"
    / "hand_landmarker.task"
)

DOSSIER_P4 = DOSSIER.parent / "P4_pretraitement"
sys.path.insert(0, str(DOSSIER_P4))

from pretraitement import pretraiter_image

DOSSIER_RESULTATS = (
    DOSSIER.parent
    / "P5_cnn_construction"
    / "resultats_cnn"
)

MODELE_PATH = DOSSIER_RESULTATS / "cnn_v3.keras"
LABELS_PATH = DOSSIER_RESULTATS / "labels.json"


# ============================================================
# CONFIGURATION
# ============================================================

SEUIL_CONFIANCE = 0.35
NB_IMAGES_LISSAGE = 5
TAILLE_IMAGE = (128, 128)
INDEX_CAMERA = 0


GESTES = {
    "appel": ("🤙", "Appel", "Passer un appel"),
    "coeur": ("♥", "Cœur", "Exprimer son affection"),
    "corne": ("🤘", "Corne", "Geste des cornes"),
    "deux_pouces": ("👍👍", "Deux pouces", "Valider fortement"),
    "main_ouverte": ("✋", "Main ouverte", "Arrêter ou saluer"),
    "ok": ("👌", "OK", "Confirmer"),
    "poing": ("✊", "Poing", "Fermer la main"),
    "pouce": ("👍", "Pouce levé", "Approuver"),
    "un_doigt": ("☝", "Un doigt", "Pointer"),
    "v": ("✌", "V", "Faire le signe V"),
}


def _coordonnees_point(point, ratio_image):
    return point.x, point.y * ratio_image, point.z


def _distance_points(point_a, point_b, ratio_image):
    coordonnees_a = _coordonnees_point(point_a, ratio_image)
    coordonnees_b = _coordonnees_point(point_b, ratio_image)
    return math.sqrt(sum(
        (a - b) ** 2
        for a, b in zip(coordonnees_a, coordonnees_b)
    ))


def _angle_points(point_a, point_b, point_c, ratio_image):
    coordonnees_a = _coordonnees_point(point_a, ratio_image)
    coordonnees_b = _coordonnees_point(point_b, ratio_image)
    coordonnees_c = _coordonnees_point(point_c, ratio_image)
    vecteur_a = tuple(a - b for a, b in zip(coordonnees_a, coordonnees_b))
    vecteur_c = tuple(c - b for c, b in zip(coordonnees_c, coordonnees_b))
    norme_a = math.sqrt(sum(value ** 2 for value in vecteur_a))
    norme_c = math.sqrt(sum(value ** 2 for value in vecteur_c))
    if norme_a == 0 or norme_c == 0:
        return 0.0
    produit = sum(a * c for a, c in zip(vecteur_a, vecteur_c))
    cosinus = max(-1.0, min(1.0, produit / (norme_a * norme_c)))
    return math.degrees(math.acos(cosinus))


def classer_geste_landmarks(mains, ratio_image):
    if len(mains) == 2:
        main_a, main_b = mains
        taille_paume = _distance_points(main_a[0], main_a[9], ratio_image)
        if (
            _distance_points(main_a[8], main_b[8], ratio_image) < 0.6 * taille_paume
            and _distance_points(main_a[4], main_b[4], ratio_image) < 0.6 * taille_paume
        ):
            return "coeur", 0.8

        gestes = [
            classer_geste_landmarks([main], ratio_image)
            for main in mains
        ]
        if all(geste and geste[0] == "pouce" for geste in gestes):
            return "deux_pouces", 0.85
        return None

    if len(mains) != 1:
        return None

    main = mains[0]
    largeur_paume = _distance_points(main[5], main[17], ratio_image)
    if largeur_paume == 0:
        return None

    points_paume = [
        _coordonnees_point(main[index], ratio_image)
        for index in (0, 5, 9, 13, 17)
    ]
    centre_paume = tuple(
        sum(point[axe] for point in points_paume) / len(points_paume)
        for axe in range(3)
    )
    coordonnees_pouce = _coordonnees_point(main[4], ratio_image)
    distance_pouce = math.sqrt(sum(
        (coordonnees_pouce[axe] - centre_paume[axe]) ** 2
        for axe in range(3)
    ))
    pouce_etendu = distance_pouce / largeur_paume > 1.2

    doigts_etendus = [
        _angle_points(main[mcp], main[pip], main[dip], ratio_image) > 150
        for mcp, pip, dip in (
            (5, 6, 7),
            (9, 10, 11),
            (13, 14, 15),
            (17, 18, 19),
        )
    ]
    index, majeur, annulaire, auriculaire = doigts_etendus

    if pouce_etendu and all(doigts_etendus):
        return "main_ouverte", 0.85
    if index and auriculaire and not majeur and not annulaire:
        return "corne", 0.8
    if pouce_etendu and auriculaire and not index and not majeur and not annulaire:
        return "appel", 0.85
    if (
        not index
        and majeur
        and annulaire
        and auriculaire
        and _distance_points(main[4], main[8], ratio_image) / largeur_paume < 0.6
    ):
        return "ok", 0.9
    if index and majeur and not annulaire and not auriculaire:
        return "v", 0.85
    if index and not majeur and not annulaire and not auriculaire:
        return "un_doigt", 0.8
    if (
        pouce_etendu
        and not any(doigts_etendus)
        and _angle_points(main[2], main[3], main[4], ratio_image) > 145
    ):
        axe_paume = tuple(
            a - b
            for a, b in zip(
                _coordonnees_point(main[9], ratio_image),
                _coordonnees_point(main[0], ratio_image)
            )
        )
        axe_pouce = tuple(
            a - b
            for a, b in zip(
                _coordonnees_point(main[4], ratio_image),
                _coordonnees_point(main[2], ratio_image)
            )
        )
        norme_axes = math.sqrt(
            sum(value ** 2 for value in axe_paume)
            * sum(value ** 2 for value in axe_pouce)
        )
        alignement_pouce = (
            sum(a * b for a, b in zip(axe_paume, axe_pouce)) / norme_axes
            if norme_axes
            else 1.0
        )
        if alignement_pouce < 0.75:
            return "pouce", 0.8
    if not pouce_etendu and not any(doigts_etendus):
        return "poing", 0.8

    return None


BG = ("#F3F5FC", "#090D1B")
PANEL = ("#FFFFFF", "#11182B")
PANEL_2 = ("#E8ECF8", "#17213A")
BORDER = ("#D5DCEC", "#263451")
TEXT = ("#141A30", "#F4F7FF")
MUTED = ("#5C6883", "#91A0BD")
SOFT = ("#47527A", "#B9C5E2")
HERO = ("#E9E6FF", "#171B3B")
CYAN = ("#087A94", "#35D7F2")
GREEN = ("#0F8F64", "#36D6A0")
RED = ("#D9364F", "#E5536B")
YELLOW = ("#B87A00", "#FFD166")

PURPLE = "#8067FF"
PURPLE_HOVER = "#6A51E8"


# ============================================================
# COMPOSANTS GRAPHIQUES
# ============================================================

def label(parent, text, size=13, color=TEXT, bold=False, **kwargs):
    return ctk.CTkLabel(
        parent,
        text=text,
        text_color=color,
        font=("Segoe UI", size, "bold" if bold else "normal"),
        **kwargs
    )


def panel(parent, color=PANEL, radius=18):
    return ctk.CTkFrame(
        parent,
        fg_color=color,
        corner_radius=radius,
        border_width=1,
        border_color=BORDER
    )


def action_button(parent, text, command, **kwargs):
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        height=46,
        corner_radius=14,
        fg_color=PURPLE,
        hover_color=PURPLE_HOVER,
        text_color="#FFFFFF",
        font=("Segoe UI", 14, "bold"),
        **kwargs
    )


# ============================================================
# APPLICATION
# ============================================================

class HandVisionApp(ctk.CTk):

    def __init__(self):

        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=BG)

        self.title("HandVision AI")
        self.geometry("1200x720")
        self.minsize(900, 560)

        # Modèles
        self.modele = None
        self.detecteur_main = None
        self.timestamp_mp = 0

        # Classes du CNN
        self.classes = []

        # Caméra
        self.camera = None
        self.camera_active = False
        self.compteur_images = 0
        self.images_fps = 0

        # Historique
        self.historique = deque(maxlen=NB_IMAGES_LISSAGE)
        self.historique_actions = deque(maxlen=6)

        # Résultats
        self.geste_actuel = None
        self.dernier_geste = None
        self.seuil = SEUIL_CONFIANCE
        self.confiance = 0.0
        self.predictions_faibles = 0

        self.temps_precedent = time.time()
        self.dernier_affichage = None

        # Interface
        self.construire_interface()

        self.protocol("WM_DELETE_WINDOW", self.fermer)

        # Chargement des modèles
        self.after(400, self.charger_modele)

    # ========================================================
    # STRUCTURE DE L'INTERFACE
    # ========================================================

    def construire_interface(self):

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # SIDEBAR

        side = ctk.CTkFrame(
            self,
            width=230,
            corner_radius=0,
            fg_color=PANEL
        )

        side.grid(row=0, column=0, sticky="nsew")
        side.pack_propagate(False)

        label(
            side,
            "✦  HANDVISION",
            20,
            bold=True
        ).pack(anchor="w", padx=22, pady=(28, 4))

        label(
            side,
            "ARTIFICIAL INTELLIGENCE",
            9,
            CYAN,
            True
        ).pack(anchor="w", padx=50, pady=(0, 34))

        self.nav_buttons = {}

        for name, icon in (
            ("Accueil", "⌂"),
            ("En direct", "◎"),
            ("Bibliothèque", "▦"),
            ("À propos", "ⓘ")
        ):

            btn = ctk.CTkButton(
                side,
                text=f"   {icon}     {name}",
                anchor="w",
                height=48,
                corner_radius=12,
                fg_color="transparent",
                hover_color=PANEL_2,
                text_color=MUTED,
                font=("Segoe UI", 14, "bold"),
                command=lambda n=name: self.afficher_page(n)
            )

            btn.pack(fill="x", padx=14, pady=4)
            self.nav_buttons[name] = btn

        label(
            side,
            "PROJET 7  •  GROUPE 17",
            10,
            MUTED,
            True
        ).pack(side="bottom", pady=(0, 22))

        self.status_dot = label(
            side,
            "●  Chargement...",
            12,
            YELLOW,
            True
        )

        self.status_dot.pack(side="bottom", pady=12)

        # ZONE PRINCIPALE

        main = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0
        )

        main.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=24,
            pady=20
        )

        main.grid_rowconfigure(1, weight=1)
        main.grid_columnconfigure(0, weight=1)

        # Barre supérieure

        top = ctk.CTkFrame(
            main,
            fg_color="transparent"
        )

        top.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 16)
        )

        self.page_title = label(
            top,
            "",
            25,
            bold=True
        )

        self.page_title.pack(side="left")

        self.theme_btn = ctk.CTkButton(
            top,
            text="☼  Mode clair",
            width=140,
            height=38,
            corner_radius=12,
            fg_color=PANEL,
            hover_color=PANEL_2,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            command=self.changer_theme
        )

        self.theme_btn.pack(side="right")

        # Contenu des pages

        content = ctk.CTkFrame(
            main,
            fg_color=BG
        )

        content.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)

        self.pages = {}

        constructeurs = (
            ("Accueil", self.page_accueil),
            ("En direct", self.page_direct),
            ("Bibliothèque", self.page_bibliotheque),
            ("À propos", self.page_apropos)
        )

        for name, builder in constructeurs:

            if name == "En direct":

                frame = ctk.CTkFrame(
                    content,
                    fg_color=BG,
                    corner_radius=0
                )

            else:

                frame = ctk.CTkScrollableFrame(
                    content,
                    fg_color=BG,
                    corner_radius=0
                )

            builder(frame)
            self.pages[name] = frame

        self.afficher_page("Accueil")

    def afficher_page(self, name):

        if name != "En direct":
            self.arreter_camera()

        for page in self.pages.values():
            page.grid_forget()

        self.pages[name].grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.page_title.configure(text=name)

        for nav_name, btn in self.nav_buttons.items():

            selected = nav_name == name

            btn.configure(
                fg_color=PANEL_2 if selected else "transparent",
                text_color=CYAN if selected else MUTED
            )

    def changer_theme(self):

        sombre = ctk.get_appearance_mode() == "Dark"

        ctk.set_appearance_mode(
            "light" if sombre else "dark"
        )

        self.theme_btn.configure(
            text="☾  Mode sombre" if sombre else "☼  Mode clair"
        )

    # ========================================================
    # PAGE ACCUEIL
    # ========================================================

    def page_accueil(self, page):

        page.grid_columnconfigure((0, 1, 2), weight=1)

        hero = panel(page, HERO, 24)

        hero.grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(0, 16)
        )

        label(
            hero,
            "Un geste.\nUne nouvelle interaction.",
            34,
            bold=True,
            justify="left"
        ).pack(anchor="w", padx=30, pady=(26, 0))

        label(
            hero,
            "HandVision AI transforme les gestes de la main en "
            "commandes simples grâce à MediaPipe et au CNN.",
            13,
            SOFT,
            wraplength=600,
            justify="left"
        ).pack(anchor="w", padx=30, pady=(10, 16))

        action_button(
            hero,
            "▶   Lancer la reconnaissance",
            lambda: self.afficher_page("En direct"),
            width=245
        ).pack(anchor="w", padx=30, pady=(0, 24))

        informations = (
            ("10", "GESTES CONFIGURÉS", PURPLE),
            ("128 × 128", "TAILLE DES IMAGES", CYAN),
            ("CNN", "MODÈLE D'APPRENTISSAGE", GREEN)
        )

        for i, (value, caption, color) in enumerate(informations):

            card = panel(page)

            card.grid(
                row=1,
                column=i,
                sticky="nsew",
                padx=6
            )

            label(
                card,
                value,
                27,
                color,
                True
            ).pack(anchor="w", padx=20, pady=(18, 6))

            label(
                card,
                caption,
                10,
                MUTED,
                True
            ).pack(anchor="w", padx=20, pady=(0, 18))

        info = panel(page)

        info.grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(16, 0)
        )

        label(
            info,
            "Comment ça fonctionne ?",
            13,
            CYAN,
            True
        ).pack(anchor="w", padx=20, pady=(16, 6))

        label(
            info,
            "MediaPipe détecte la présence de la main et ses points "
            "caractéristiques. Le CNN entraîné sur la base classe le geste. "
            "Si sa réponse est « aucun geste » ou sous le seuil, les règles "
            "MediaPipe servent de repli pour les poses reconnues. "
            "Un lissage stabilise la prédiction.",
            12,
            MUTED,
            wraplength=650,
            justify="left"
        ).pack(anchor="w", padx=20, pady=(0, 18))

    # ========================================================
    # PAGE RECONNAISSANCE EN DIRECT
    # ========================================================

    def page_direct(self, page):

        page.grid_columnconfigure(0, weight=3)
        page.grid_columnconfigure(1, weight=2)
        page.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(
            page,
            fg_color="transparent"
        )

        left.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 14)
        )

        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self.camera_badge = label(
            left,
            "●  HORS LIGNE",
            10,
            RED,
            True
        )

        self.camera_badge.grid(
            row=0,
            column=0,
            sticky="e"
        )

        scene = ctk.CTkFrame(
            left,
            fg_color="#050914",
            corner_radius=22
        )

        scene.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        scene.grid_propagate(False)
        scene.grid_rowconfigure(0, weight=1)
        scene.grid_columnconfigure(0, weight=1)

        self.video = tk.Label(
            scene,
            bg="#050914",
            fg="#AAB7D2",
            font=("Segoe UI", 16),
            text="Caméra en veille"
        )

        self.video.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=10,
            pady=10
        )

        controls = ctk.CTkFrame(
            left,
            fg_color="transparent"
        )

        controls.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(12, 0)
        )

        self.btn_camera = action_button(
            controls,
            "▶  Démarrer la caméra",
            self.basculer_camera,
            width=230
        )

        self.btn_camera.pack(side="left")

        self.lbl_fps = label(
            controls,
            "0 FPS",
            11,
            MUTED,
            True
        )

        self.lbl_fps.pack(side="right", padx=8)

        # Partie droite

        right = ctk.CTkScrollableFrame(
            page,
            fg_color="transparent"
        )

        right.grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        result = panel(right, HERO, 22)
        result.pack(fill="x", pady=(0, 12))

        self.lbl_emoji = label(
            result,
            "⌖",
            60,
            YELLOW
        )

        self.lbl_emoji.pack(pady=(14, 0))

        self.lbl_geste = label(
            result,
            "En attente",
            25,
            bold=True
        )

        self.lbl_geste.pack()

        self.lbl_action = label(
            result,
            "Aucun geste confirmé",
            12,
            SOFT
        )

        self.lbl_action.pack(pady=(4, 10))

        self.lbl_confiance = label(
            result,
            "Confiance  0%",
            11,
            bold=True
        )

        self.lbl_confiance.pack(
            anchor="w",
            padx=20
        )

        self.jauge = ctk.CTkProgressBar(
            result,
            height=10,
            progress_color=CYAN,
            fg_color=BORDER
        )

        self.jauge.set(0)

        self.jauge.pack(
            fill="x",
            padx=20,
            pady=(6, 18)
        )

        # Seuil de confiance

        settings = panel(right)
        settings.pack(fill="x", pady=(0, 12))

        self.lbl_seuil = label(
            settings,
            f"Seuil minimum : {self.seuil:.0%}",
            12,
            bold=True
        )

        self.lbl_seuil.pack(
            anchor="w",
            padx=18,
            pady=(12, 0)
        )

        slider = ctk.CTkSlider(
            settings,
            from_=0.10,
            to=0.80,
            number_of_steps=14,
            progress_color=PURPLE,
            button_color=PURPLE,
            button_hover_color=PURPLE_HOVER,
            command=self.regler_seuil
        )

        slider.set(self.seuil)

        slider.pack(
            fill="x",
            padx=18,
            pady=(8, 14)
        )

        # Historique

        history = panel(right)
        history.pack(fill="x")

        label(
            history,
            "Dernières détections",
            12,
            CYAN,
            True
        ).pack(anchor="w", padx=18, pady=(10, 4))

        self.history_list = ctk.CTkFrame(
            history,
            fg_color="transparent"
        )

        self.history_list.pack(
            fill="x",
            padx=14,
            pady=(0, 10)
        )

        self.rafraichir_historique()

    # ========================================================
    # PAGE BIBLIOTHÈQUE
    # ========================================================

    def page_bibliotheque(self, page):

        page.grid_columnconfigure(
            (0, 1, 2, 3, 4),
            weight=1,
            uniform="g"
        )

        for i, (emoji, name, command) in enumerate(GESTES.values()):

            card = panel(page)

            card.grid(
                row=i // 5,
                column=i % 5,
                sticky="nsew",
                padx=6,
                pady=6
            )

            label(
                card,
                emoji,
                35,
                CYAN
            ).pack(pady=(24, 4))

            label(
                card,
                name,
                14,
                bold=True
            ).pack()

            label(
                card,
                command,
                10,
                MUTED,
                wraplength=110
            ).pack(pady=(0, 24))

    # ========================================================
    # PAGE À PROPOS
    # ========================================================

    def page_apropos(self, page):

        label(
            page,
            "Un projet au croisement de l'IA et de la vision",
            23,
            bold=True,
            wraplength=600,
            justify="left"
        ).pack(anchor="w", pady=(0, 16))

        informations = (
            (
                "Objectif",
                "Reconnaître des gestes de la main et associer une action à chacun."
            ),
            (
                "Données",
                "Images organisées par classe et redimensionnées en 128 × 128 pixels."
            ),
            (
                "Méthode",
                "MediaPipe localise les points de la main. Un réseau de neurones "
                "convolutif (CNN) apprend les caractéristiques des gestes."
            ),
            (
                "Technologies",
                "Python, TensorFlow / Keras, MediaPipe, OpenCV, NumPy, "
                "CustomTkinter et Pillow."
            ),
            (
                "Limites",
                "La précision dépend des images, de l'éclairage, du fond "
                "et de la position de la main."
            )
        )

        for title, description in informations:

            card = panel(page, radius=16)
            card.pack(fill="x", pady=6)

            label(
                card,
                title,
                13,
                CYAN,
                True
            ).pack(anchor="w", padx=20, pady=(12, 2))

            label(
                card,
                description,
                12,
                wraplength=650,
                justify="left"
            ).pack(anchor="w", padx=20, pady=(0, 12))

    # ========================================================
    # CHARGEMENT DU CNN
    # ========================================================

    def charger_modele(self):

        try:

            if not MODELE_PATH.exists():
                raise FileNotFoundError(
                    f"Modèle introuvable : {MODELE_PATH}"
                )

            if not LABELS_PATH.exists():
                raise FileNotFoundError(
                    f"Fichier des classes introuvable : {LABELS_PATH}"
                )

            with open(
                LABELS_PATH,
                "r",
                encoding="utf-8"
            ) as fichier:

                self.classes = json.load(fichier)

            self.modele = keras.models.load_model(MODELE_PATH)

            if self.modele.output_shape[-1] != len(self.classes):
                raise ValueError(
                    "labels.json ne correspond pas au modèle CNN."
                )

            self.status_dot.configure(
                text="●  CNN chargé",
                text_color=GREEN
            )

            print("CNN : modèle chargé avec succès.")
            print("Classes :", self.classes)

            self.charger_detecteur_main()

        except Exception as erreur:

            self.modele = None

            self.status_dot.configure(
                text="●  Modèle indisponible",
                text_color=RED
            )

            print("Erreur de chargement du CNN :", erreur)

    # ========================================================
    # CHARGEMENT DE MEDIAPIPE
    # ========================================================

    def charger_detecteur_main(self):

        try:

            if not MODELE_MAIN_PATH.exists():

                raise FileNotFoundError(
                    f"Fichier MediaPipe introuvable : {MODELE_MAIN_PATH}"
                )

            options = mp_vision.HandLandmarkerOptions(

                base_options=mp_python.BaseOptions(
                    model_asset_path=str(MODELE_MAIN_PATH)
                ),

                running_mode=mp_vision.RunningMode.VIDEO,

                num_hands=2,

                min_hand_detection_confidence=0.3,

                min_hand_presence_confidence=0.3,

                min_tracking_confidence=0.3
            )

            self.detecteur_main = (
                mp_vision.HandLandmarker.create_from_options(options)
            )

            print("MediaPipe : détecteur de main prêt.")

        except Exception as erreur:

            self.detecteur_main = None

            print("Erreur MediaPipe :", erreur)

            print(
                "Le CNN continuera à fonctionner sans les points de la main."
            )

    # ========================================================
    # DÉTECTION ET DESSIN DES POINTS DE LA MAIN
    # ========================================================

    def dessiner_points_main(self, frame):

        hauteur, largeur = frame.shape[:2]

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        rgb = np.ascontiguousarray(rgb)

        image_mp = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        maintenant = time.monotonic_ns() // 1_000_000

        self.timestamp_mp = max(
            maintenant,
            self.timestamp_mp + 1
        )

        resultat = self.detecteur_main.detect_for_video(
            image_mp,
            self.timestamp_mp
        )

        if not resultat.hand_landmarks:
            return None, []

        connexions = (
            mp_vision.HandLandmarksConnections.HAND_CONNECTIONS
        )

        meilleure_zone = None
        meilleure_surface = 0

        for main in resultat.hand_landmarks:

            points = []

            for point in main:

                px = int(point.x * largeur)
                py = int(point.y * hauteur)

                px = max(0, min(px, largeur - 1))
                py = max(0, min(py, hauteur - 1))

                points.append((px, py))

            xs = [point[0] for point in points]
            ys = [point[1] for point in points]
            x1, x2 = min(xs), max(xs)
            y1, y2 = min(ys), max(ys)
            surface = (x2 - x1) * (y2 - y1)

            if surface > meilleure_surface:
                meilleure_surface = surface
                meilleure_zone = (x1, y1, x2, y2)

            # Dessin des connexions
            for connexion in connexions:

                debut = points[connexion.start]
                fin = points[connexion.end]

                cv2.line(
                    frame,
                    debut,
                    fin,
                    (0, 220, 255),
                    2,
                    cv2.LINE_AA
                )

            # Dessin des 21 points
            for px, py in points:

                cv2.circle(
                    frame,
                    (px, py),
                    5,
                    (255, 255, 255),
                    -1,
                    cv2.LINE_AA
                )

                cv2.circle(
                    frame,
                    (px, py),
                    3,
                    (150, 70, 255),
                    -1,
                    cv2.LINE_AA
                )

        return meilleure_zone, resultat.hand_landmarks

    # ========================================================
    # PRÉDICTION CNN
    # ========================================================

    def predire(self, zone):

        # Même prétraitement que pendant l'entraînement
        entree = pretraiter_image(zone)

        probas = self.modele.predict(
            entree,
            verbose=0
        )[0]

        index = int(np.argmax(probas))

        classe = self.classes[index]
        confiance = float(probas[index])

        return classe, confiance

    # ========================================================
    # GESTION DES PRÉDICTIONS
    # ========================================================

    def reinitialiser(self):

        self.historique.clear()
        self.geste_actuel = None
        self.dernier_geste = None
        self.predictions_faibles = 0

    def traiter_prediction(self, classe, confiance):

        if confiance < self.seuil:
            self.predictions_faibles += 1
            if self.predictions_faibles >= 3:
                self.reinitialiser()
                self.confiance = 0.0
            return

        self.predictions_faibles = 0
        self.historique.append((classe, confiance))

        if len(self.historique) < 3:
            return

        geste, nombre = Counter(
            classe_historique
            for classe_historique, _ in self.historique
        ).most_common(1)[0]

        if nombre < 3:
            return

        self.geste_actuel = geste
        self.confiance = float(np.mean([
            confiance_historique
            for classe_historique, confiance_historique
            in self.historique
            if classe_historique == geste
        ]))

        if geste == "aucun_geste":
            self.dernier_geste = None
            return

        if geste != self.dernier_geste:

            self.dernier_geste = geste

            _, nom, action = GESTES.get(
                geste,
                ("•", geste, "Action inconnue")
            )

            self.historique_actions.appendleft(
                (
                    time.strftime("%H:%M:%S"),
                    nom,
                    action
                )
            )

            self.rafraichir_historique()

            print("GESTE :", nom)
            print("ACTION :", action)

    def regler_seuil(self, valeur):

        self.seuil = float(valeur)

        self.lbl_seuil.configure(
            text=f"Seuil minimum : {self.seuil:.0%}"
        )

        self.reinitialiser()

    # ========================================================
    # GESTION DE LA CAMÉRA
    # ========================================================

    def basculer_camera(self):

        if self.camera_active:

            self.arreter_camera()
            return

        if self.modele is None:

            self.video.configure(
                image="",
                text="Le modèle CNN n'est pas disponible."
            )

            return

        self.camera = cv2.VideoCapture(INDEX_CAMERA)

        if not self.camera.isOpened():

            self.camera.release()
            self.camera = None

            self.video.configure(
                image="",
                text="Impossible d'ouvrir la webcam."
            )

            return

        self.camera_active = True

        self.compteur_images = 0
        self.images_fps = 0
        self.timestamp_mp = 0

        self.temps_precedent = time.time()

        self.reinitialiser()
        self.confiance = 0.0
        self.dernier_affichage = None

        self.btn_camera.configure(
            text="■  Arrêter la caméra",
            fg_color=RED
        )

        self.camera_badge.configure(
            text="●  EN DIRECT",
            text_color=GREEN
        )

        self.boucle_camera()

    def arreter_camera(self):

        self.camera_active = False

        if self.camera is None:
            return

        self.camera.release()
        self.camera = None

        self.video.configure(
            image="",
            text="Caméra en veille"
        )

        self.video.image = None

        self.btn_camera.configure(
            text="▶  Démarrer la caméra",
            fg_color=PURPLE
        )

        self.camera_badge.configure(
            text="●  HORS LIGNE",
            text_color=RED
        )

        self.lbl_fps.configure(text="0 FPS")

        self.reinitialiser()
        self.confiance = 0.0
        self.dernier_affichage = None

        self.afficher_resultat()

    # ========================================================
    # BOUCLE VIDÉO
    # ========================================================

    def boucle_camera(self):

        if not self.camera_active:
            return

        ok, frame = self.camera.read()

        if not ok:

            self.arreter_camera()
            return

        hauteur, largeur = frame.shape[:2]

        # Zone carrée au centre
        cote = min(hauteur, largeur)

        x = (largeur - cote) // 2
        y = (hauteur - cote) // 2

        self.compteur_images += 1

        # Image originale conservée pour le CNN
        frame_original = frame.copy()

        # --------------------------------------------
        # 1. MEDIAPIPE : DÉTECTION ET POINTS
        # --------------------------------------------

        zone_main = None
        mains_detectees = []

        if self.detecteur_main is not None:

            try:

                zone_main, mains_detectees = self.dessiner_points_main(frame)

            except Exception as erreur:

                print(
                    "Erreur de détection MediaPipe :",
                    erreur
                )

                try:
                    self.detecteur_main.close()
                except Exception:
                    pass

                self.detecteur_main = None

                print(
                    "MediaPipe désactivé. "
                    "Le CNN continue indépendamment."
                )

        # --------------------------------------------
        # 2. CNN principal, avec MediaPipe en repli si sa réponse est faible
        # --------------------------------------------

        if (
            self.compteur_images % 2 == 0
            and (zone_main is not None or self.detecteur_main is None)
        ):

            try:
                hauteur_originale, largeur_originale = frame_original.shape[:2]
                cote_original = min(hauteur_originale, largeur_originale)
                x_original = (largeur_originale - cote_original) // 2
                y_original = (hauteur_originale - cote_original) // 2
                zone = frame_original[
                    y_original:y_original + cote_original,
                    x_original:x_original + cote_original
                ]

                classe_cnn, confiance_cnn = self.predire(zone)
                print(f"CNN seul : {classe_cnn} ({confiance_cnn:.0%})")
                if (
                    classe_cnn == "aucun_geste"
                    or confiance_cnn < self.seuil
                ):
                    prediction_geometrique = classer_geste_landmarks(
                        mains_detectees,
                        hauteur / largeur
                    )
                    if prediction_geometrique is None:
                        classe, confiance = classe_cnn, confiance_cnn
                        methode = "CNN"
                    else:
                        classe, confiance = prediction_geometrique
                        methode = "MediaPipe"
                else:
                    classe, confiance = classe_cnn, confiance_cnn
                    methode = "CNN"

                self.traiter_prediction(
                    classe,
                    confiance
                )

                if self.compteur_images % 30 == 0:

                    print(
                        f"Prédiction : {classe} "
                        f"({confiance:.1%}) | "
                        f"Méthode : {methode} | "
                        f"Main détectée : {zone_main is not None}"
                    )

            except Exception as erreur:

                print(
                    "Erreur de classification :",
                    erreur
                )

        elif self.compteur_images % 2 == 0:

            self.reinitialiser()
            self.confiance = 0.0

        # --------------------------------------------
        # 3. CADRE VISUEL
        # --------------------------------------------
        cv2.rectangle(
            frame,
            (x, y),
            (x + cote - 1, y + cote - 1),
            (242, 215, 53),
            2,
            cv2.LINE_AA
        )

        # --------------------------------------------
        # 4. AFFICHAGE DE LA WEBCAM
        # --------------------------------------------

        image = Image.fromarray(
            cv2.cvtColor(
                cv2.flip(frame, 1),
                cv2.COLOR_BGR2RGB
            )
        )

        image.thumbnail(
            (
                max(self.video.winfo_width() - 4, 320),
                max(self.video.winfo_height() - 4, 240)
            )
        )

        photo = ImageTk.PhotoImage(image)

        self.video.configure(
            image=photo,
            text=""
        )

        self.video.image = photo

        # --------------------------------------------
        # 5. MISE À JOUR DES RÉSULTATS
        # --------------------------------------------

        self.afficher_resultat()

        # --------------------------------------------
        # 6. CALCUL DES FPS
        # --------------------------------------------

        maintenant = time.time()

        ecoule = maintenant - self.temps_precedent

        if ecoule >= 0.5:

            images = (
                self.compteur_images - self.images_fps
            )

            fps = max(images, 0) / ecoule

            self.lbl_fps.configure(
                text=f"{fps:.0f} FPS"
            )

            self.images_fps = self.compteur_images
            self.temps_precedent = maintenant

        self.after(20, self.boucle_camera)

    # ========================================================
    # AFFICHAGE DES RÉSULTATS
    # ========================================================

    def afficher_resultat(self):

        if self.geste_actuel == "aucun_geste":

            emoji = "⌖"
            nom = "Aucun geste"
            action = "Position neutre détectée"
            confiance = round(self.confiance, 2)

        elif self.geste_actuel is None:

            emoji = "⌖"
            nom = "Aucun geste"
            action = "Présentez un geste devant la caméra"
            confiance = 0.0

        else:

            emoji, nom, action = GESTES.get(
                self.geste_actuel,
                ("•", self.geste_actuel, "Action détectée")
            )

            confiance = round(
                self.confiance,
                2
            )

        etat = (nom, confiance)

        if etat == self.dernier_affichage:
            return

        self.dernier_affichage = etat

        self.lbl_emoji.configure(text=emoji)
        self.lbl_geste.configure(text=nom)
        self.lbl_action.configure(text=action)

        self.jauge.set(confiance)

        self.lbl_confiance.configure(
            text=f"Confiance  {confiance:.0%}"
        )

    # ========================================================
    # HISTORIQUE
    # ========================================================

    def rafraichir_historique(self):

        for widget in self.history_list.winfo_children():
            widget.destroy()

        if not self.historique_actions:

            label(
                self.history_list,
                "Les gestes reconnus apparaîtront ici.",
                11,
                MUTED,
                wraplength=230
            ).pack(anchor="w")

            return

        for heure, geste, action in self.historique_actions:

            row = ctk.CTkFrame(
                self.history_list,
                fg_color=PANEL_2,
                corner_radius=10
            )

            row.pack(fill="x", pady=4)

            label(
                row,
                f"{geste}  ·  {heure}",
                12,
                bold=True
            ).pack(anchor="w", padx=10)

            label(
                row,
                action,
                10,
                MUTED
            ).pack(anchor="w", padx=10)

    # ========================================================
    # FERMETURE
    # ========================================================

    def fermer(self):

        self.arreter_camera()

        if self.detecteur_main is not None:

            try:
                self.detecteur_main.close()
            except Exception as erreur:
                print(
                    "Erreur fermeture MediaPipe :",
                    erreur
                )

            self.detecteur_main = None

        self.destroy()


# ============================================================
# LANCEMENT
# ============================================================

if __name__ == "__main__":

    app = HandVisionApp()
    app.mainloop()
