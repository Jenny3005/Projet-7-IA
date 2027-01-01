import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { useMouvement } from './contexte'
import points from './points.json'
import { DOIGTS, OS_PAUME, type GesteId, type Vue } from './squelette'

const Scene = lazy(() => import('./scene'))

/** Dessin plat des mêmes points : visible avant le chargement de la 3D, ou sans WebGL. */
function Secours({ geste, vue }: { geste: GesteId; vue: Vue }) {
  return (
    <svg viewBox='-1.6 -2.3 3.2 2.6' className='objet-secours' fill='none' strokeLinecap='round' strokeLinejoin='round'>
      {(points[geste] as number[][][]).map((p, m) => (
        <g key={m} strokeWidth={vue === 'main' ? 0.17 : 0.05}>
          {vue === 'main' && <polygon points={[0, 1, 5, 9, 13, 17].map((i) => `${p[i][0]},${-p[i][1]}`).join(' ')} fill='#0f766e' stroke='#0f766e' />}
          {[...DOIGTS, { os: OS_PAUME, couleur: '#c8c8c8' }].map((d) => (
            <polyline key={d.couleur} points={d.os.map((i) => `${p[i][0]},${-p[i][1]}`).join(' ')} stroke={vue === 'cnn' ? d.couleur : '#0f766e'} />
          ))}
        </g>
      ))}
    </svg>
  )
}

export function Main3D({ geste, nom, vue = 'main', tourne = false }: { geste: GesteId; nom: string; vue?: Vue; tourne?: boolean }) {
  const hote = useRef<HTMLDivElement>(null)
  const [proche, setProche] = useState(false)
  const { paused } = useMouvement()
  useEffect(() => {
    const observer = new IntersectionObserver(([e]) => setProche(e.isIntersecting), { rootMargin: '160px' })
    if (hote.current) observer.observe(hote.current)
    return () => observer.disconnect()
  }, [])
  return (
    <div ref={hote} className='object-drawing' role='img' aria-label={`Geste « ${nom} » en 3D, construit à partir des 21 points de la main`}>
      <div className='object-alternative' aria-hidden='true'>
        <Secours geste={geste} vue={vue} />
      </div>
      {proche && (
        <Suspense>
          <Scene geste={geste} vue={vue} tourne={tourne} paused={paused} />
        </Suspense>
      )}
    </div>
  )
}
