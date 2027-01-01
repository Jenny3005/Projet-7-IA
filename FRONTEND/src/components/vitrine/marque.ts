export const DEPOT = 'https://github.com/Jenny3005/Projet-7-IA'
export const CODE = `${DEPOT}/blob/lionel/`
/** Archives servies par nginx, hors du dépôt Git (voir SCRIPTS/FRONTEND/envoyer_dataset.sh). */
export const ARCHIVES = {
  photos: '/donnees/handvision-photos.zip',
  squelettes: '/donnees/handvision-squelettes.zip',
}
export const RAPPORT = '/rapport/Rapport_HandVision_AI_Groupe_17.pdf'
export const MENU = [
  { nom: 'Les gestes', hash: 'gestes' },
  { nom: 'La méthode', hash: 'methode' },
  { nom: 'Les données', hash: 'donnees' },
] as const
