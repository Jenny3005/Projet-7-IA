import { useEffect, useRef, useState } from 'react'
import { ContexteMouvement } from './contexte'

/** Apparitions au défilement et effets de profondeur ; respecte « réduire les animations ». */
export function Mouvement({ children }: { children: React.ReactNode }) {
  const [paused, setPaused] = useState(() => matchMedia('(prefers-reduced-motion: reduce)').matches)
  const racine = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const media = matchMedia('(prefers-reduced-motion: reduce)')
    const sync = () => setPaused(media.matches)
    media.addEventListener('change', sync)
    return () => media.removeEventListener('change', sync)
  }, [])

  useEffect(() => {
    if (paused || !racine.current) return
    const nodes = [...racine.current.querySelectorAll<HTMLElement>('[data-reveal]')]
    const observer = new IntersectionObserver(
      (entries) =>
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return
          entry.target.classList.add('is-visible')
          observer.unobserve(entry.target)
        }),
      { threshold: 0.08 }
    )
    nodes.forEach((el, i) => {
      el.style.setProperty('--delay', `${(i % 3) * 70}ms`)
      el.classList.add('will-reveal')
      observer.observe(el)
    })
    const scenes = [...racine.current.querySelectorAll<HTMLElement>('[data-scroll]')]
    let raf = 0
    const update = () => {
      raf = 0
      scenes.forEach((el) => {
        const r = el.getBoundingClientRect()
        if (r.bottom <= 0 || r.top >= innerHeight) return
        const p = (innerHeight - r.top) / (innerHeight + r.height)
        el.style.setProperty('--shift', `${(p - 0.5) * 65}px`)
        el.style.setProperty('--turn', `${(p - 0.5) * 50}deg`)
      })
    }
    const scroll = () => {
      if (!raf) raf = requestAnimationFrame(update)
    }
    scroll()
    addEventListener('scroll', scroll, { passive: true })
    addEventListener('resize', scroll)
    return () => {
      observer.disconnect()
      cancelAnimationFrame(raf)
      removeEventListener('scroll', scroll)
      removeEventListener('resize', scroll)
      nodes.forEach((el) => el.classList.remove('will-reveal'))
    }
  }, [paused])

  return (
    <ContexteMouvement value={{ paused, toggle: () => setPaused((v) => !v) }}>
      <div ref={racine} className='vitrine' data-motion={paused ? 'paused' : 'on'}>
        {children}
      </div>
    </ContexteMouvement>
  )
}
