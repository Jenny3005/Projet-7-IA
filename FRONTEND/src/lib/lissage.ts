import type { Prediction } from '@/api/types'

const TAILLE = 5
const MAJORITE = 3

export interface GesteStable {
  geste: string
  confiance: number
}

/**
 * Même règle que l'application de bureau : un geste s'affiche s'il revient au moins
 * 3 fois dans les 5 dernières réponses assez sûres. Trois réponses faibles de suite effacent tout.
 */
export class Lissage {
  private recentes: GesteStable[] = []
  private faibles = 0
  private stable: GesteStable | null = null

  vider() {
    this.recentes = []
    this.faibles = 0
    this.stable = null
  }

  ajouter(p: Prediction, seuil: number): GesteStable | null {
    if (p.mains.length === 0) {
      this.vider()
      return null
    }
    if (p.confiance < seuil) {
      if (++this.faibles >= MAJORITE) this.vider()
      return this.stable
    }
    this.faibles = 0
    this.recentes = [...this.recentes, { geste: p.geste, confiance: p.confiance }].slice(-TAILLE)
    for (const { geste } of this.recentes) {
      const memes = this.recentes.filter((r) => r.geste === geste)
      if (memes.length >= MAJORITE) {
        this.stable = { geste, confiance: memes.reduce((s, r) => s + r.confiance, 0) / memes.length }
        break
      }
    }
    return this.stable
  }
}
