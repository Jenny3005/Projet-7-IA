import liste from '@depot/shared/gestes.json'
import resultats from '@/components/vitrine/resultats.json'
import type { GesteId } from '@/components/vitrine/squelette'

export const GESTES = liste
  .filter((g) => g.id !== 'aucun_geste')
  .map((g) => ({ ...g, id: g.id as GesteId, f1: resultats.classes.find((c) => c.id === g.id)!.f1 }))

export type Geste = (typeof GESTES)[number]
export const geste = (id: GesteId) => GESTES.find((g) => g.id === id)!
export const nombre = (v: number, d = 2) => v.toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })
