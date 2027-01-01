export interface Geste {
  id: string
  emoji: string
  nom: string
  action: string
}

export interface FicheModele {
  nom: string
  recadrage: 'centre' | 'main' | 'squelette'
  precision: number
  protocole: string
  classes: string[]
}

export interface Prediction {
  geste: string
  confiance: number
  probabilites: Record<string, number>
  /** 21 points [x, y] par main, entre 0 et 1. */
  mains: [number, number][][]
  /** Zone donnée au CNN, entre 0 et 1. */
  boite: { x: number; y: number; largeur: number; hauteur: number }
  duree_ms: number
}
