/** Dessine une source dans un canvas (côté le plus long ≤ coteMax) et la compresse en JPEG. */
export async function versJpeg(
  source: CanvasImageSource,
  largeur: number,
  hauteur: number,
  coteMax: number,
  canvas = document.createElement('canvas'),
  qualite = 0.85
): Promise<Blob> {
  const echelle = Math.min(1, coteMax / Math.max(largeur, hauteur))
  canvas.width = Math.round(largeur * echelle)
  canvas.height = Math.round(hauteur * echelle)
  canvas.getContext('2d')!.drawImage(source, 0, 0, canvas.width, canvas.height)
  return new Promise((ok, echec) =>
    canvas.toBlob((b) => (b ? ok(b) : echec(new Error('Image impossible à lire'))), 'image/jpeg', qualite)
  )
}
