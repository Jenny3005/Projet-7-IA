import { useQuery } from '@tanstack/react-query'
import { api } from '@/api/client'
import { useReglages } from '@/stores/reglages'

const ENTETES = { 'X-Collecte': '1' }
const chemin = (...parties: string[]) => ['/api/collecte', ...parties.map(encodeURIComponent)].join('/')

export function usePhotos(personne: string, active: boolean) {
  const apiUrl = useReglages((s) => s.apiUrl)
  return useQuery({
    queryKey: ['collecte', apiUrl, personne],
    queryFn: () => api<{ dossier: string; photos: Record<string, string[]> }>(chemin(personne)),
    enabled: active,
  })
}

export function enregistrer(personne: string, geste: string, jpeg: Blob) {
  const formulaire = new FormData()
  formulaire.append('image', jpeg, 'photo.jpg')
  return api<{ nom: string; mains: number }>(chemin(personne, geste), { formulaire, entetes: ENTETES })
}

export const retirer = (personne: string, geste: string, nom: string) =>
  api<void>(chemin(personne, geste, nom), { methode: 'DELETE', entetes: ENTETES })

export const adressePhoto = (personne: string, geste: string, nom: string) =>
  useReglages.getState().apiUrl.replace(/\/$/, '') + chemin(personne, geste, nom)
