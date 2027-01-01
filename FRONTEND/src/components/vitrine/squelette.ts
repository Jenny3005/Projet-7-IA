import type points from './points.json'

export type GesteId = keyof typeof points
export type Vue = 'main' | 'points' | 'cnn'

/** Mêmes liaisons et mêmes couleurs que shared/handvision_commun/squelette.py. */
export const DOIGTS = [
  { os: [0, 1, 2, 3, 4], couleur: '#ff5050' },
  { os: [0, 5, 6, 7, 8], couleur: '#50ff50' },
  { os: [0, 9, 10, 11, 12], couleur: '#508cff' },
  { os: [0, 13, 14, 15, 16], couleur: '#ffff50' },
  { os: [0, 17, 18, 19, 20], couleur: '#ff50ff' },
]
export const OS_PAUME = [5, 9, 13, 17]
