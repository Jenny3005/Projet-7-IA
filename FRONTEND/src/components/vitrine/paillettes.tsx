import { useEffect, useRef } from 'react'
import { useMouvement } from './contexte'

const COULEURS = ['#f5c542', '#ffe9a3', '#d99a1c', '#fff8dc', '#4fb3a6', '#0f766e']

type Grain = { x: number; y: number; vx: number; vy: number; t: number; a: number; va: number; f: number; c: string; rond: boolean }

/**
 * Paillettes qui tombent en tournant sur elles-mêmes. `ecran` : pluie de quelques secondes sur toute
 * la page, relancée quand `vague` change ; sinon, pluie légère et continue dans le bloc parent.
 */
export function Paillettes({ ecran = false, vague = 0 }: { ecran?: boolean; vague?: number }) {
  const toile = useRef<HTMLCanvasElement>(null)
  const { paused } = useMouvement()

  useEffect(() => {
    const c = toile.current
    const ctx = c?.getContext('2d')
    if (!c || !ctx || paused) return
    let raf = 0
    let avant = 0
    let visible = true
    let l = 0
    let h = 0
    const taille = () => {
      const k = Math.min(devicePixelRatio, 2)
      l = c.clientWidth
      h = c.clientHeight
      c.width = l * k
      c.height = h * k
      ctx.setTransform(k, 0, 0, k, 0, 0)
    }
    taille()
    const hasard = (a: number, b: number) => a + Math.random() * (b - a)
    const creer = (y: number): Grain => ({
      x: hasard(0, l),
      y,
      vx: hasard(-14, 14),
      vy: ecran ? hasard(170, 340) : hasard(16, 46),
      t: ecran ? hasard(3, 8) : hasard(1.5, 4.5),
      a: hasard(0, 6.3),
      va: hasard(1.5, 6),
      f: hasard(0, 6.3),
      c: COULEURS[Math.floor(Math.random() * COULEURS.length)],
      rond: Math.random() < 0.4,
    })
    const nombre = ecran ? Math.min(260, Math.round(l / 5)) : Math.min(90, Math.round(l / 8))
    let grains = Array.from({ length: nombre }, () => creer(ecran ? hasard(-h * 0.8, -10) : hasard(0, h)))
    const dessiner = (temps: number) => {
      raf = 0
      const dt = Math.min((temps - avant) / 1000 || 0, 0.05)
      avant = temps
      ctx.clearRect(0, 0, l, h)
      for (const g of grains) {
        g.y += g.vy * dt
        g.a += g.va * dt
        g.x += (g.vx + Math.sin(g.a * 0.7 + g.f) * 22) * dt
        if (!ecran && g.y > h + 8) Object.assign(g, creer(-8))
        const face = Math.cos(g.a) // la paillette se présente de face puis de profil
        ctx.save()
        ctx.translate(g.x, g.y)
        ctx.rotate(g.f + g.a * 0.25)
        ctx.scale(1, Math.max(Math.abs(face), 0.08))
        ctx.globalAlpha = 0.55 + 0.45 * Math.abs(face)
        ctx.fillStyle = Math.abs(face) > 0.96 ? '#ffffff' : g.c // éclat
        ctx.beginPath()
        if (g.rond) ctx.arc(0, 0, g.t * 0.6, 0, 7)
        else ctx.rect(-g.t / 2, -g.t / 2, g.t, g.t)
        ctx.fill()
        ctx.restore()
      }
      if (ecran) grains = grains.filter((g) => g.y < h + 10)
      if (grains.length && visible) raf = requestAnimationFrame(dessiner)
    }
    const lancer = () => {
      avant = performance.now()
      if (!raf && visible) raf = requestAnimationFrame(dessiner)
    }
    const observer = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting
      if (visible) lancer()
    })
    observer.observe(c)
    addEventListener('resize', taille)
    return () => {
      cancelAnimationFrame(raf)
      observer.disconnect()
      removeEventListener('resize', taille)
      ctx.clearRect(0, 0, l, h)
    }
  }, [ecran, vague, paused])

  return <canvas ref={toile} className={ecran ? 'paillettes ecran' : 'paillettes'} aria-hidden='true' />
}
