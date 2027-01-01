# CNN sur le squelette de la main, comparé au CNN sur photos dans les mêmes conditions.
# envoyer.sh place avant ce fichier : recadrage.py, squelette.py et entrainement.py (sans son appel à main).
#
# Durée d'entraînement fixe, sans arrêt anticipé : rien n'est réglé sur les personnes testées.
EPOQUES_SQUELETTE = 2 if ESSAI else 60
EPOQUES_PHOTO = 2 if ESSAI else 60
GRAINES = (0, 1, 2)


def lire_mains(base, racine):
    detecteur = creer_detecteur()

    def detecter_rgb(rgb):
        return detecteur.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)).hand_landmarks

    mains = []
    for fichier in base.fichier:
        rgb = np.array(ImageOps.exif_transpose(Image.open(racine / fichier)).convert("RGB"))
        mains.append(trouver_deux_mains(detecter_rgb, rgb))
    detecteur.close()
    return mains


def varier_points(mains, alea):
    """Autre main (miroir), rotation, étirement et petites erreurs de position."""
    p = np.concatenate(mains)
    p = p - (p.min(0) + p.max(0)) / 2
    p = p / max(np.ptp(p, axis=0).max(), 1e-6)
    if alea.random() < 0.5:
        p = p * (-1, 1)
    a = np.deg2rad(alea.uniform(-25, 25))
    forme = np.array([[alea.uniform(0.85, 1.15), alea.uniform(-0.12, 0.12)], [0, 1]])
    p = p @ forme.T @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    p = p + alea.normal(0, 0.012, p.shape)
    return [q.astype(np.float32) for q in np.split(p * 1000, len(mains))]


def varier_photo(image, alea):
    a, zoom = alea.uniform(-20, 20), alea.uniform(0.85, 1.2)
    m = cv2.getRotationMatrix2D((64, 64), a, zoom)
    m[:, 2] += alea.uniform(-12, 12, 2)
    image = cv2.warpAffine(image, m, (128, 128), borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    if alea.random() < 0.5:
        image = image[:, ::-1]
    moyenne = image.mean()
    image = (image - moyenne) * alea.uniform(0.7, 1.3) + moyenne * alea.uniform(0.5, 1.2)
    image = image + alea.normal(0, alea.uniform(0, 8), image.shape)
    return np.clip(image, 0, 255).astype(np.uint8)


def entree(images):
    return np.stack(images).astype(np.float32) / 255.0


def apprendre(fabriquer, y, epoques, graine):
    """`fabriquer(alea)` redonne toutes les images, modifiées au hasard, à chaque époque."""
    tf.keras.backend.clear_session()
    tf.keras.utils.set_random_seed(graine)
    alea = np.random.default_rng(graine)
    modele = construire_cnn()
    effectifs = np.bincount(y, minlength=len(CLASSES))
    poids = {k: len(y) / (np.count_nonzero(effectifs) * n) for k, n in enumerate(effectifs) if n}
    for e in range(epoques):
        modele.optimizer.learning_rate.assign(max(1e-3 * 0.5 * (1 + np.cos(np.pi * e / epoques)), 1e-5))
        h = modele.fit(fabriquer(alea), y, batch_size=LOT, verbose=0, class_weight=poids)
    return modele, h.history["accuracy"][0]


def probas_squelette(modele, mains):
    """Moyenne sur le dessin et son miroir."""
    droit = entree([dessiner(m) for m in mains])
    miroir = entree([dessiner([q * (-1, 1) for q in m]) for m in mains])
    return (modele.predict(droit, verbose=0) + modele.predict(miroir, verbose=0)) / 2


def evaluer_squelette(mains, y, pli, nb, trouvee):
    """Main non trouvée : réponse « aucun_geste », comme le fera l'application."""
    resultats = []
    for graine in GRAINES:
        predit = np.full(len(y), CLASSES.index("aucun_geste"))
        for k in range(nb):
            train, test = np.flatnonzero((pli != k) & trouvee), np.flatnonzero((pli == k) & trouvee)
            modele, appris = apprendre(
                lambda alea: entree([dessiner(varier_points(mains[i], alea)) for i in train]),
                y[train], EPOQUES_SQUELETTE, graine)
            predit[test] = probas_squelette(modele, [mains[i] for i in test]).argmax(1)
            print(f"squelette graine {graine} pli {k + 1}/{nb} : {(predit == y)[test].mean():.1%} "
                  f"(entraînement {appris:.1%})", flush=True)
        resultats.append(predit)
    return resultats


def evaluer_photo(images, y, pli, nb):
    predit = np.zeros(len(y), int)
    for k in range(nb):
        train, test = np.flatnonzero(pli != k), np.flatnonzero(pli == k)
        modele, appris = apprendre(lambda alea: entree([varier_photo(images[i], alea) for i in train]),
                                   y[train], EPOQUES_PHOTO, GRAINE)
        predit[test] = modele.predict(entree(images[test]), verbose=0).argmax(1)
        print(f"photo pli {k + 1}/{nb} : {(predit == y)[test].mean():.1%} (entraînement {appris:.1%})", flush=True)
    return predit


def main_squelette():
    racine = Path("/kaggle/input")
    base, images = preparer(racine)
    y = base.geste.map(CLASSES.index).to_numpy()
    pli, plis, nb = faire_plis(base)
    mains = lire_mains(base, racine)
    trouvee = np.array([len(m) > 0 for m in mains])
    base["pli"], base["mains_trouvees"] = pli, [len(m) for m in mains]
    print("Images :", len(base), "| main trouvée :", f"{trouvee.mean():.1%}", "| plis :", plis)
    print(pd.Series(trouvee).groupby(base.geste).mean().round(2).to_string(), flush=True)
    enregistrer_base(base, [dessiner(m) if m else np.zeros((128, 128, 3), np.uint8) for m in mains])

    lignes = []

    def noter(nom, predit):
        juste = predit == y
        lignes.append(dict(methode=nom, precision=juste.mean(), precision_main_trouvee=juste[trouvee].mean(),
                           f1_macro=f1_score(y, predit, average="macro"),
                           **{f"pli_{k + 1}": juste[pli == k].mean() for k in range(nb)}))
        pd.DataFrame(lignes).to_csv(SORTIE / "comparaison_squelette.csv", index=False)

    essais = evaluer_squelette(mains, y, pli, nb, trouvee)
    for graine, predit in zip(GRAINES, essais):
        noter(f"squelette_graine_{graine}", predit)
    predit = essais[0]
    base["prediction_squelette"] = [CLASSES[k] for k in predit]
    base.to_csv(SORTIE / "base.csv")
    for titre, choix in (("toutes les images", np.ones(len(y), bool)), ("main trouvée", trouvee)):
        rapport = classification_report(y[choix], predit[choix], labels=range(len(CLASSES)),
                                        target_names=CLASSES, zero_division=0)
        print(f"\nSquelette, {titre}\n{rapport}")
        with open(SORTIE / "rapport_squelette.txt", "a", encoding="utf-8") as f:
            f.write(f"CNN sur squelette, personnes jamais vues, {titre}\n\n{rapport}\n")
    print(pd.Series(predit == y).groupby(base.personne).mean().round(3).to_string())
    fig, ax = plt.subplots(figsize=(10, 9))
    ConfusionMatrixDisplay.from_predictions(y[trouvee], predit[trouvee], labels=range(len(CLASSES)),
                                            display_labels=CLASSES, xticks_rotation=45, cmap="Blues", ax=ax)
    fig.tight_layout()
    fig.savefig(SORTIE / "matrice_squelette.png", dpi=150)

    # Modèle pour l'application : toutes les personnes, même durée que pendant le test.
    ids = np.flatnonzero(trouvee)
    modele, _ = apprendre(lambda alea: entree([dessiner(varier_points(mains[i], alea)) for i in ids]),
                          y[ids], EPOQUES_SQUELETTE, 0)
    modele.save(SORTIE / "cnn_v4_squelette.keras")
    (SORTIE / "labels.json").write_text(json.dumps(CLASSES, indent=4), encoding="utf-8")

    noter("photo_main_recadree", evaluer_photo(images["main"], y, pli, nb))
    print("\n" + pd.DataFrame(lignes).round(3).to_string(index=False))


main_squelette()
