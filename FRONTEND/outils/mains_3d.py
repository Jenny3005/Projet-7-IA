"""Mains en 3D de la page d'accueil, à partir des points MediaPipe de vraies photos du groupe.

    python mains_3d.py POINTS.json     (numpy, scipy, scikit-image)

POINTS.json : sortie de ENGINE/dataset_public/points.py. Écrit public/gestes3d/<geste>.bin (maillage)
et src/components/vitrine/points.json (les 21 points). Aucune photo n'est copiée.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

RACINE = Path(__file__).resolve().parents[1]
# Numéro de la photo choisie pour chaque geste.
CHOIX = {"appel": 246, "coeur": 1186, "corne": 322, "deux_pouces": 1231, "main_ouverte": 681,
         "ok": 707, "poing": 1311, "pouce": 1329, "un_doigt": 1353, "v": 1376}
DOIGTS = [(1, 2, 3, 4), (5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20)]
PAUME = [(0, 1), (0, 5), (0, 9), (0, 13), (0, 17), (1, 5), (5, 9), (9, 13), (13, 17), (2, 5)]
PAS = 0.03


def segment(g, a, b, ra, rb):
    """Distance à un segment arrondi dont le rayon passe de ra à rb."""
    ab = b - a
    t = np.clip(((g - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(g - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def union(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def main_sdf(g, p):
    u = np.linalg.norm(p[9] - p[0])
    u = max(u, np.linalg.norm(p[5] - p[0]), np.linalg.norm(p[17] - p[0]))
    d = None
    for i, j in PAUME:
        s = segment(g, p[i], p[j], 0.17 * u, 0.15 * u)
        d = s if d is None else union(d, s, 0.13 * u)
    for a, b in ((1, 9), (1, 13), (1, 17)):  # milieu de la paume
        d = union(d, segment(g, p[0] * .4 + p[a] * .6, p[0] * .4 + p[b] * .6, 0.15 * u, 0.15 * u), 0.13 * u)
    bas = p[0] - (p[9] * .5 + p[13] * .5 - p[0]) * 0.34  # départ du poignet
    d = union(d, segment(g, p[0], bas, 0.18 * u, 0.19 * u), 0.14 * u)
    for n, doigt in enumerate(DOIGTS):
        r = [.15, .125, .112, .098] if n == 0 else [.125, .112, .1, .086]
        if n == 4:
            r = [x * .88 for x in r]
        f = None
        for (i, j), ri, rj in zip(zip(doigt, doigt[1:]), r, r[1:]):
            s = segment(g, p[i], p[j], ri * u, rj * u)
            f = s if f is None else union(f, s, 0.02 * u)
        d = union(d, f, 0.05 * u)
    return d


def main():
    photos, points = json.loads(Path(sys.argv[1]).read_text()), {}
    for geste, i in CHOIX.items():
        _, l, _, mains, z = photos[i]
        # Repère de Three.js : y vers le haut, z vers la caméra.
        mains = [np.c_[np.array(m)[:, 0], -np.array(m)[:, 1], -np.array(q) * l * 0.8] for m, q in zip(mains, z)]
        tout = np.concatenate(mains)
        milieu = (tout.min(0) + tout.max(0)) / 2
        echelle = min(1.72 / np.ptp(tout[:, 1]), 1.9 / np.ptp(tout[:, 0]))
        mains = [(m - milieu) * echelle for m in mains]
        bas, haut = np.concatenate(mains).min(0) - .5, np.concatenate(mains).max(0) + .5
        axes = [np.arange(a, b, PAS) for a, b in zip(bas, haut)]
        g = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
        d = None
        for m in mains:
            s = main_sdf(g, m)
            d = s if d is None else np.minimum(d, s)
        v, f, _, _ = marching_cubes(gaussian_filter(d, 0.7), 0, spacing=(PAS,) * 3)
        v = v + bas
        sol = v[:, 1].min()
        v[:, 1] -= sol
        points[geste] = [np.round(m - [0, sol, 0], 3).tolist() for m in mains]
        assert len(v) < 65536
        fichier = RACINE / "public/gestes3d" / f"{geste}.bin"
        fichier.write_bytes(np.array([len(v), len(f)], "<u4").tobytes()
                            + np.round(v * 8192).astype("<i2").tobytes() + f.astype("<u2").tobytes())
        print(geste, len(v), "sommets", fichier.stat().st_size // 1000, "ko", "hauteur", round(float(v[:, 1].max()), 2))
    (RACINE / "src/components/vitrine/points.json").write_text(json.dumps(points, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
