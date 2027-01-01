import { create } from 'zustand'
import { persist } from 'zustand/middleware'

/** Réglages de la démo, gardés dans le navigateur (localStorage). */
interface Reglages {
  apiUrl: string
  /** Confiance minimale (0 à 1) pour afficher un geste. */
  seuil: number
  modifier: (r: Partial<Omit<Reglages, 'modifier'>>) => void
}

export const API_PAR_DEFAUT = import.meta.env.VITE_API_URL ?? 'http://localhost:8710'

export const useReglages = create<Reglages>()(
  persist(
    (set) => ({
      apiUrl: API_PAR_DEFAUT,
      seuil: 0.5, // provisoire : à régler avec des essais réels
      modifier: (r) => set(r),
    }),
    { name: 'handvision-reglages' }
  )
)
