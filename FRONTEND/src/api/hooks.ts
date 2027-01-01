import { useQuery } from '@tanstack/react-query'
import { useReglages } from '@/stores/reglages'
import { api } from './client'
import type { FicheModele, Geste, Prediction } from './types'

export function useSante() {
  const apiUrl = useReglages((s) => s.apiUrl)
  return useQuery({
    queryKey: ['sante', apiUrl],
    queryFn: () => api<{ ok: boolean; modele: string; collecte: boolean }>('/api/health'),
    refetchInterval: 15_000,
  })
}

export function useGestes() {
  const apiUrl = useReglages((s) => s.apiUrl)
  return useQuery({
    queryKey: ['gestes', apiUrl],
    queryFn: () => api<Geste[]>('/api/gestes'),
    staleTime: Infinity,
  })
}

export function useModele() {
  const apiUrl = useReglages((s) => s.apiUrl)
  return useQuery({
    queryKey: ['modele', apiUrl],
    queryFn: () => api<FicheModele>('/api/modele'),
    staleTime: 60_000,
  })
}

export function predire(image: Blob, signal?: AbortSignal) {
  const formulaire = new FormData()
  formulaire.append('image', image, 'image.jpg')
  return api<Prediction>('/api/predire', { formulaire, signal })
}
