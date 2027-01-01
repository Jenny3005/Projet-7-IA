import type { Prediction } from '@/api/types'

/** Liaisons entre les 21 points de MediaPipe. */
const LIAISONS = [
  [0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11],
  [11, 12], [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [0, 17], [17, 18], [18, 19], [19, 20],
]

/** Dessine les mains et, avec `cadre`, la zone vue par le CNN. À poser sur l'image, dans un parent `relative` de même format. */
export function CalqueMain({
  prediction,
  largeur,
  hauteur,
  cadre = true,
}: {
  prediction: Prediction
  largeur: number
  hauteur: number
  cadre?: boolean
}) {
  const { mains, boite } = prediction
  const t = Math.max(largeur, hauteur) / 200
  return (
    <svg
      viewBox={`0 0 ${largeur} ${hauteur}`}
      className='pointer-events-none absolute inset-0 h-full w-full'
      aria-hidden
    >
      {cadre && (
        <rect
          x={boite.x * largeur}
          y={boite.y * hauteur}
          width={boite.largeur * largeur}
          height={boite.hauteur * hauteur}
          fill='none'
          stroke='#fbbf24'
          strokeWidth={t}
          strokeDasharray={`${t * 4} ${t * 3}`}
        />
      )}
      {mains.map((main, i) => (
        <g key={i}>
          {LIAISONS.map(([a, b]) => (
            <line
              key={`${a}-${b}`}
              x1={main[a][0] * largeur}
              y1={main[a][1] * hauteur}
              x2={main[b][0] * largeur}
              y2={main[b][1] * hauteur}
              stroke='#2dd4bf'
              strokeWidth={t}
            />
          ))}
          {main.map(([x, y], j) => (
            <circle key={j} cx={x * largeur} cy={y * hauteur} r={t * 1.3} fill='#fff' />
          ))}
        </g>
      ))}
    </svg>
  )
}
