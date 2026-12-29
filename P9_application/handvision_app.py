import json
import time
from collections import Counter, deque
from pathlib import Path

import cv2
import customtkinter as ctk
import numpy as np
import tkinter as tk
from PIL import Image, ImageTk
from tensorflow import keras

DOSSIER = Path(__file__).parent
MODELE_PATH = DOSSIER / "handvision_cnn.keras"
LABELS_PATH = DOSSIER / "labels.json"

SEUIL_CONFIANCE = 0.70
NB_IMAGES_LISSAGE = 7
TAILLE_IMAGE = (128, 128)
INDEX_CAMERA = 0

GESTES = {
    "appel": ("🤙", "Appel", "Appeler"),
    "coeur": ("♥", "Cœur", "Ajouter aux favoris"),
    "corne": ("🤘", "Corne", "Mode musique"),
    "deux_pouces": ("👍👍", "Deux pouces", "Approuver"),
    "main_ouverte": ("✋", "Main ouverte", "Lecture"),
    "ok": ("👌", "OK", "Confirmer"),
    "poing": ("✊", "Poing", "Pause"),
    "pouce": ("👍", "Pouce levé", "Valider"),
    "un_doigt": ("☝", "Un doigt", "Sélectionner"),
    "v": ("✌", "V", "Diapositive suivante"),
}

# Palette : (mode clair, mode sombre)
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


def label(parent, text, size=13, color=TEXT, bold=False, **kwargs):
    return ctk.CTkLabel(
        parent, text=text, text_color=color,
        font=("Segoe UI", size, "bold" if bold else "normal"), **kwargs
    )


def panel(parent, color=PANEL, radius=18):
    return ctk.CTkFrame(
        parent, fg_color=color, corner_radius=radius,
        border_width=1, border_color=BORDER
    )


def action_button(parent, text, command, **kwargs):
    return ctk.CTkButton(
        parent, text=text, command=command, height=46, corner_radius=14,
        fg_color=PURPLE, hover_color=PURPLE_HOVER, text_color="#FFFFFF",
        font=("Segoe UI", 14, "bold"), **kwargs
    )


class HandVisionApp(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=BG)
        self.title("HandVision AI")
        self.geometry("1200x720")
        self.minsize(900, 560)

        self.modele = None
        self.classes = []
        self.camera = None
        self.camera_active = False
        self.compteur_images = 0
        self.historique = deque(maxlen=NB_IMAGES_LISSAGE)
        self.historique_actions = deque(maxlen=6)
        self.geste_actuel = None
        self.dernier_geste = None
        self.seuil = SEUIL_CONFIANCE
        self.confiance = 0.0
        self.temps_precedent = time.time()

        self.construire_interface()
        self.protocol("WM_DELETE_WINDOW", self.fermer)
        self.after(400, self.charger_modele)

    # ---------- Structure ----------
    def construire_interface(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        side = ctk.CTkFrame(self, width=230, corner_radius=0, fg_color=PANEL)
        side.grid(row=0, column=0, sticky="nsew")
        side.pack_propagate(False)
        label(side, "✦  HANDVISION", 20, bold=True).pack(
            anchor="w", padx=22, pady=(28, 4))
        label(side, "ARTIFICIAL INTELLIGENCE", 9, CYAN, True).pack(
            anchor="w", padx=50, pady=(0, 34))

        self.nav_buttons = {}
        for name, icon in (("Accueil", "⌂"), ("En direct", "◎"),
                           ("Bibliothèque", "▦"), ("À propos", "ⓘ")):
            btn = ctk.CTkButton(
                side, text=f"   {icon}     {name}", anchor="w", height=48,
                corner_radius=12, fg_color="transparent", hover_color=PANEL_2,
                text_color=MUTED, font=("Segoe UI", 14, "bold"),
                command=lambda n=name: self.afficher_page(n))
            btn.pack(fill="x", padx=14, pady=4)
            self.nav_buttons[name] = btn

        label(side, "PROJET 7  •  GROUPE 17", 10, MUTED, True).pack(
            side="bottom", pady=(0, 22))
        self.status_dot = label(side, "●  Chargement...", 12, YELLOW, True)
        self.status_dot.pack(side="bottom", pady=12)

        main = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew", padx=24, pady=20)
        main.grid_rowconfigure(1, weight=1)
        main.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(main, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self.page_title = label(top, "", 25, bold=True)
        self.page_title.pack(side="left")
        self.theme_btn = ctk.CTkButton(
            top, text="☼  Mode clair", width=140, height=38, corner_radius=12,
            fg_color=PANEL, hover_color=PANEL_2, border_width=1,
            border_color=BORDER, text_color=TEXT, command=self.changer_theme)
        self.theme_btn.pack(side="right")

        content = ctk.CTkFrame(main, fg_color=BG)
        content.grid(row=1, column=0, sticky="nsew")
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)

        self.pages = {}
        for name, builder in (("Accueil", self.page_accueil),
                              ("En direct", self.page_direct),
                              ("Bibliothèque", self.page_bibliotheque),
                              ("À propos", self.page_apropos)):
            if name == "En direct":
                frame = ctk.CTkFrame(content, fg_color=BG, corner_radius=0)
            else:
                frame = ctk.CTkScrollableFrame(content, fg_color=BG, corner_radius=0)
            builder(frame)
            self.pages[name] = frame

        self.afficher_page("Accueil")

    def afficher_page(self, name):
        if name != "En direct":
            self.arreter_camera()
        for page in self.pages.values():
            page.grid_forget()
        self.pages[name].grid(row=0, column=0, sticky="nsew")
        self.page_title.configure(text=name)
        for nav_name, btn in self.nav_buttons.items():
            selected = nav_name == name
            btn.configure(fg_color=PANEL_2 if selected else "transparent",
                          text_color=CYAN if selected else MUTED)

    def changer_theme(self):
        sombre = ctk.get_appearance_mode() == "Dark"
        ctk.set_appearance_mode("light" if sombre else "dark")
        self.theme_btn.configure(
            text="☾  Mode sombre" if sombre else "☼  Mode clair")

    # ---------- Pages ----------
    def page_accueil(self, page):
        page.grid_columnconfigure((0, 1, 2), weight=1)

        hero = panel(page, HERO, 24)
        hero.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 16))
        label(hero, "Un geste.\nUne nouvelle interaction.", 34, bold=True,
              justify="left").pack(anchor="w", padx=30, pady=(26, 0))
        label(hero, "HandVision AI transforme les gestes de la main en "
              "commandes simples grâce à un CNN.", 13, SOFT,
              wraplength=600, justify="left").pack(
            anchor="w", padx=30, pady=(10, 16))
        action_button(hero, "▶   Lancer la reconnaissance",
                      lambda: self.afficher_page("En direct"), width=245).pack(
            anchor="w", padx=30, pady=(0, 24))

        for i, (value, caption, color) in enumerate((
                ("10", "GESTES CONFIGURÉS", PURPLE),
                ("128 × 128", "TAILLE DES IMAGES", CYAN),
                ("CNN", "MODÈLE D'APPRENTISSAGE", GREEN))):
            card = panel(page)
            card.grid(row=1, column=i, sticky="nsew", padx=6)
            label(card, value, 27, color, True).pack(anchor="w", padx=20, pady=(18, 6))
            label(card, caption, 10, MUTED, True).pack(anchor="w", padx=20, pady=(0, 18))

        info = panel(page)
        info.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(16, 0))
        label(info, "Comment ça fonctionne ?", 13, CYAN, True).pack(
            anchor="w", padx=20, pady=(16, 6))
        label(info, "La webcam capture une image, OpenCV la prépare, puis le "
              "réseau de neurones estime le geste. Un seuil de confiance et un "
              "lissage stabilisent la prédiction.", 12, MUTED,
              wraplength=600, justify="left").pack(anchor="w", padx=20, pady=(0, 18))

    def page_direct(self, page):
        page.grid_columnconfigure(0, weight=3)
        page.grid_columnconfigure(1, weight=2)
        page.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(page, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self.camera_badge = label(left, "●  HORS LIGNE", 10, RED, True)
        self.camera_badge.grid(row=0, column=0, sticky="e")

        scene = ctk.CTkFrame(left, fg_color="#050914", corner_radius=22)
        scene.grid(row=1, column=0, sticky="nsew")
        scene.grid_propagate(False)
        scene.grid_rowconfigure(0, weight=1)
        scene.grid_columnconfigure(0, weight=1)
        self.video = tk.Label(scene, bg="#050914", fg="#AAB7D2",
                              font=("Segoe UI", 16), text="Caméra en veille")
        self.video.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        controls = ctk.CTkFrame(left, fg_color="transparent")
        controls.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        self.btn_camera = action_button(
            controls, "▶  Démarrer la caméra", self.basculer_camera, width=230)
        self.btn_camera.pack(side="left")
        self.lbl_fps = label(controls, "0 FPS", 11, MUTED, True)
        self.lbl_fps.pack(side="right", padx=8)

        right = ctk.CTkScrollableFrame(page, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")

        result = panel(right, HERO, 22)
        result.pack(fill="x", pady=(0, 12))
        self.lbl_emoji = label(result, "⌖", 60, YELLOW)
        self.lbl_emoji.pack(pady=(14, 0))
        self.lbl_geste = label(result, "En attente", 25, bold=True)
        self.lbl_geste.pack()
        self.lbl_action = label(result, "Aucun geste confirmé", 12, SOFT)
        self.lbl_action.pack(pady=(4, 10))
        self.lbl_confiance = label(result, "Confiance  0%", 11, bold=True)
        self.lbl_confiance.pack(anchor="w", padx=20)
        self.jauge = ctk.CTkProgressBar(
            result, height=10, progress_color=CYAN, fg_color=BORDER)
        self.jauge.set(0)
        self.jauge.pack(fill="x", padx=20, pady=(6, 18))

        settings = panel(right)
        settings.pack(fill="x", pady=(0, 12))
        self.lbl_seuil = label(
            settings, f"Seuil de confiance : {self.seuil:.0%}", 12, bold=True)
        self.lbl_seuil.pack(anchor="w", padx=18, pady=(12, 0))
        slider = ctk.CTkSlider(
            settings, from_=0.30, to=0.95, number_of_steps=13,
            progress_color=PURPLE, button_color=PURPLE,
            button_hover_color=PURPLE_HOVER, command=self.regler_seuil)
        slider.set(self.seuil)
        slider.pack(fill="x", padx=18, pady=(8, 14))

        history = panel(right)
        history.pack(fill="x")
        label(history, "Dernières détections", 12, CYAN, True).pack(
            anchor="w", padx=18, pady=(10, 4))
        self.history_list = ctk.CTkFrame(history, fg_color="transparent")
        self.history_list.pack(fill="x", padx=14, pady=(0, 10))
        self.rafraichir_historique()

    def page_bibliotheque(self, page):
        page.grid_columnconfigure((0, 1, 2, 3, 4), weight=1, uniform="g")
        for i, (emoji, name, command) in enumerate(GESTES.values()):
            card = panel(page)
            card.grid(row=i // 5, column=i % 5, sticky="nsew", padx=6, pady=6)
            label(card, emoji, 35, CYAN).pack(pady=(24, 4))
            label(card, name, 14, bold=True).pack()
            label(card, command, 10, MUTED, wraplength=110).pack(pady=(0, 24))

    def page_apropos(self, page):
        label(page, "Un projet au croisement de l'IA et de la vision",
              23, bold=True, wraplength=600, justify="left").pack(
            anchor="w", pady=(0, 16))
        for title, description in (
            ("Objectif", "Reconnaître des gestes de la main et associer une action à chacun."),
            ("Données", "Images organisées par classe, redimensionnées en 128 × 128 pixels."),
            ("Méthode", "Un réseau de neurones convolutif (CNN) apprend les caractéristiques des gestes."),
            ("Technologies", "Python, TensorFlow / Keras, OpenCV, NumPy, CustomTkinter, Pillow."),
            ("Limites", "La précision dépend des images, de l'éclairage, du fond et de la position de la main."),
        ):
            card = panel(page, radius=16)
            card.pack(fill="x", pady=6)
            label(card, title, 13, CYAN, True).pack(anchor="w", padx=20, pady=(12, 2))
            label(card, description, 12, wraplength=600, justify="left").pack(
                anchor="w", padx=20, pady=(0, 12))

    # ---------- Modèle et prédiction ----------
    def charger_modele(self):
        try:
            with open(LABELS_PATH, "r", encoding="utf-8") as f:
                self.classes = json.load(f)
            self.modele = keras.models.load_model(MODELE_PATH)
            if self.modele.output_shape[-1] != len(self.classes):
                raise ValueError("labels.json ne correspond pas au modèle.")
            self.status_dot.configure(text="●  Modèle prêt", text_color=GREEN)
        except Exception as erreur:
            self.modele = None
            self.status_dot.configure(text="●  Modèle indisponible", text_color=RED)
            print("Erreur de chargement :", erreur)

    def predire(self, zone):
        rgb = cv2.cvtColor(cv2.resize(zone, TAILLE_IMAGE), cv2.COLOR_BGR2RGB)
        entree = np.expand_dims(rgb.astype(np.float32), axis=0)
        probas = self.modele(entree, training=False).numpy()[0]
        index = int(np.argmax(probas))
        return self.classes[index], float(probas[index])

    def reinitialiser(self):
        self.historique.clear()
        self.geste_actuel = None
        self.dernier_geste = None

    def traiter_prediction(self, classe, confiance):
        self.confiance = confiance
        if confiance < self.seuil or classe == "aucun_geste":
            self.reinitialiser()
            return
        self.historique.append(classe)
        if len(self.historique) < self.historique.maxlen:
            self.geste_actuel = None
            return
        geste, nombre = Counter(self.historique).most_common(1)[0]
        if nombre < 4:
            self.geste_actuel = None
            self.dernier_geste = None
            return
        self.geste_actuel = geste
        if geste != self.dernier_geste:
            self.dernier_geste = geste
            _, nom, action = GESTES.get(geste, ("•", geste, "Action inconnue"))
            self.historique_actions.appendleft(
                (time.strftime("%H:%M:%S"), nom, action))
            self.rafraichir_historique()
            print("ACTION :", action)

    def regler_seuil(self, valeur):
        self.seuil = float(valeur)
        self.lbl_seuil.configure(text=f"Seuil de confiance : {self.seuil:.0%}")
        self.reinitialiser()

    # ---------- Caméra ----------
    def basculer_camera(self):
        if self.camera_active:
            self.arreter_camera()
            return
        if self.modele is None:
            self.video.configure(image="", text="Le modèle n'est pas disponible.")
            return
        self.camera = cv2.VideoCapture(INDEX_CAMERA)
        if not self.camera.isOpened():
            self.camera.release()
            self.camera = None
            self.video.configure(image="", text="Impossible d'ouvrir la webcam.")
            return
        self.camera_active = True
        self.compteur_images = 0
        self.temps_precedent = time.time()
        self.reinitialiser()
        self.btn_camera.configure(text="■  Arrêter la caméra", fg_color=RED)
        self.camera_badge.configure(text="●  EN DIRECT", text_color=GREEN)
        self.boucle_camera()

    def arreter_camera(self):
        self.camera_active = False
        if self.camera is None:
            return
        self.camera.release()
        self.camera = None
        self.video.configure(image="", text="Caméra en veille")
        self.video.image = None
        self.btn_camera.configure(text="▶  Démarrer la caméra", fg_color=PURPLE)
        self.camera_badge.configure(text="●  HORS LIGNE", text_color=RED)
        self.lbl_fps.configure(text="0 FPS")
        self.reinitialiser()
        self.afficher_resultat()

    def boucle_camera(self):
        if not self.camera_active:
            return
        ok, frame = self.camera.read()
        if not ok:
            self.arreter_camera()
            return

        hauteur, largeur = frame.shape[:2]
        cote = min(hauteur, largeur)
        x, y = (largeur - cote) // 2, (hauteur - cote) // 2

        self.compteur_images += 1
        if self.compteur_images % 2 == 0:
            try:
                self.traiter_prediction(*self.predire(frame[y:y + cote, x:x + cote]))
            except Exception as erreur:
                print("Erreur de prédiction :", erreur)

        couleur = (242, 215, 53) if self.geste_actuel else (255, 103, 128)
        cv2.rectangle(frame, (x + 5, y + 5), (x + cote - 5, y + cote - 5),
                      couleur, 3, cv2.LINE_AA)

        image = Image.fromarray(cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB))
        image.thumbnail((max(self.video.winfo_width() - 4, 320),
                         max(self.video.winfo_height() - 4, 240)))
        photo = ImageTk.PhotoImage(image)
        self.video.configure(image=photo, text="")
        self.video.image = photo

        self.afficher_resultat()
        maintenant = time.time()
        ecoule = maintenant - self.temps_precedent
        if ecoule >= 0.5:
            images = self.compteur_images - getattr(self, "images_fps", 0)
            self.lbl_fps.configure(text=f"{max(images, 0) / ecoule:.0f} FPS")
            self.images_fps = self.compteur_images
            self.temps_precedent = maintenant
        self.after(20, self.boucle_camera)

    # ---------- Résultats ----------
    def afficher_resultat(self):
        if self.geste_actuel is None:
            emoji, nom, action = "⌖", "En attente", "Aucun geste confirmé"
            confiance = 0.0
        else:
            emoji, nom, action = GESTES.get(
                self.geste_actuel, ("•", self.geste_actuel, "Action détectée"))
            confiance = round(self.confiance, 2)

        etat = (nom, confiance)
        if etat == getattr(self, "dernier_affichage", None):
            return
        self.dernier_affichage = etat

        self.lbl_emoji.configure(text=emoji)
        self.lbl_geste.configure(text=nom)
        self.lbl_action.configure(text=action)
        self.jauge.set(confiance)
        self.lbl_confiance.configure(text=f"Confiance  {confiance:.0%}")

    def rafraichir_historique(self):
        for widget in self.history_list.winfo_children():
            widget.destroy()
        if not self.historique_actions:
            label(self.history_list, "Les gestes reconnus apparaîtront ici.",
                  11, MUTED, wraplength=230).pack(anchor="w")
            return
        for heure, geste, action in self.historique_actions:
            row = ctk.CTkFrame(self.history_list, fg_color=PANEL_2, corner_radius=10)
            row.pack(fill="x", pady=4)
            label(row, f"{geste}  ·  {heure}", 12, bold=True).pack(anchor="w", padx=10)
            label(row, action, 10, MUTED).pack(anchor="w", padx=10)

    def fermer(self):
        self.arreter_camera()
        self.destroy()


if __name__ == "__main__":
    app = HandVisionApp()
    app.mainloop()