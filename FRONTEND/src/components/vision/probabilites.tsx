import type { Geste, Prediction } from '@/api/types'

/** Les réponses les plus probables du CNN, de la plus forte à la plus faible. */
export function Probabilites({ prediction, gestes, nombre = 5 }: { prediction: Prediction; gestes: Geste[]; nombre?: number }) {
  const noms = new Map(gestes.map((g) => [g.id, g.nom]))
  const lignes = Object.entries(prediction.probabilites)
    .sort((a, b) => b[1] - a[1])
    .slice(0, nombre)
  return (
    <ul className='space-y-3 text-sm'>
      {lignes.map(([id, p], i) => (
        <li key={i}>
          <div className='mb-1 flex justify-between gap-2'>
            <span>{noms.get(id) ?? id}</span>
            <span className='text-muted-foreground tabular-nums'>{Math.round(p * 100)} %</span>
          </div>
          <div className='bg-muted h-1.5 rounded-full'>
            <div
              className='bg-primary h-full rounded-full transition-[width] duration-200'
              style={{ width: `${p * 100}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  )
}
