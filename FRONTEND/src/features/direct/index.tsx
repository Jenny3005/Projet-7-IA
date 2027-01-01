import { useEffect, useState } from 'react'
import { IconCamera, IconCameraRotate, IconPlayerStop } from '@tabler/icons-react'
import { useGestes } from '@/api/hooks'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { CalqueMain } from '@/components/vision/calque-main'
import { Page } from '@/components/vision/page'
import { Probabilites } from '@/components/vision/probabilites'
import { cn } from '@/lib/utils'
import { useCamera } from './use-camera'

export default function Direct() {
  const { data: gestes = [] } = useGestes()
  const c = useCamera()
  const [historique, setHistorique] = useState<{ id: string; heure: string }[]>([])
  const trouver = (id: string) => gestes.find((g) => g.id === id)

  const idStable = c.stable?.geste
  useEffect(() => {
    if (!idStable || idStable === 'aucun_geste') return
    const heure = new Date().toLocaleTimeString('fr-FR')
    setHistorique((h) => [{ id: idStable, heure }, ...h].slice(0, 6))
  }, [idStable])

  const geste = idStable ? trouver(idStable) : undefined
  const active = c.etat === 'active'
  const consigne = !active
    ? 'Caméra arrêtée'
    : !c.prediction
      ? 'En attente du serveur…'
      : c.prediction.mains.length === 0
        ? 'Montre ta main à la caméra'
        : 'Geste pas assez sûr'

  return (
    <Page titre='En direct' description='Montre un geste à la caméra : le CNN le reconnaît.'>
      {c.erreur && (
        <Alert variant='destructive' className='mb-4'>
          <AlertTitle>Problème</AlertTitle>
          <AlertDescription>{c.erreur}</AlertDescription>
        </Alert>
      )}
      <div className='grid gap-4 lg:grid-cols-3'>
        <div className='lg:col-span-2'>
          <div
            className='relative mx-auto max-h-[70svh] overflow-hidden rounded-xl bg-[var(--brand)]'
            style={{ aspectRatio: `${c.format.largeur} / ${c.format.hauteur}` }}
          >
            {/* Effet miroir pour la caméra avant seulement ; l'image envoyée n'est jamais retournée. */}
            <div className={cn('absolute inset-0', c.cote === 'user' && '-scale-x-100')}>
              <video ref={c.video} muted playsInline className={cn('h-full w-full', !active && 'invisible')} />
              {active && c.prediction && (
                <CalqueMain prediction={c.prediction} largeur={c.format.largeur} hauteur={c.format.hauteur} />
              )}
            </div>
            {!active && (
              <div className='absolute inset-0 flex items-center justify-center'>
                <Button size='lg' disabled={c.etat === 'demarrage'} onClick={() => c.demarrer({ cote: c.cote })}>
                  <IconCamera />
                  {c.etat === 'demarrage' ? 'Ouverture…' : 'Activer la caméra'}
                </Button>
              </div>
            )}
          </div>
          {active && (
            <div className='mt-3 flex flex-wrap items-center gap-2'>
              <Button variant='outline' onClick={c.arreter}>
                <IconPlayerStop /> Arrêter
              </Button>
              <Button variant='outline' onClick={() => c.demarrer({ cote: c.cote === 'user' ? 'environment' : 'user' })}>
                <IconCameraRotate /> Changer de caméra
              </Button>
              {c.prediction && (
                <span className='text-muted-foreground ml-auto text-sm tabular-nums'>
                  {c.cadence.toFixed(1)} images/s · calcul {c.prediction.duree_ms.toFixed(0)} ms
                </span>
              )}
            </div>
          )}
          <p className='text-muted-foreground mt-3 text-xs'>
            Le CNN reconnaît le geste à partir de la main dans le cadre pointillé. Les images sont envoyées au serveur pour le calcul et ne
            sont pas enregistrées.
          </p>
        </div>

        <div className='space-y-4'>
          <Card>
            <CardContent className='flex min-h-44 flex-col items-center justify-center text-center' aria-live='polite'>
              {geste && c.stable ? (
                <>
                  <span className='text-6xl'>{geste.emoji}</span>
                  <span className='mt-3 text-2xl font-semibold'>{geste.nom}</span>
                  <span className='text-muted-foreground text-sm'>
                    {geste.action} · confiance {Math.round(c.stable.confiance * 100)} %
                  </span>
                </>
              ) : (
                <span className='text-muted-foreground'>{consigne}</span>
              )}
            </CardContent>
          </Card>
          {active && c.prediction && c.prediction.mains.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Réponses du CNN</CardTitle>
              </CardHeader>
              <CardContent>
                <Probabilites prediction={c.prediction} gestes={gestes} />
              </CardContent>
            </Card>
          )}
          {historique.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Derniers gestes</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className='space-y-2 text-sm'>
                  {historique.map((h, i) => (
                    <li key={`${h.heure}-${i}`} className='flex justify-between'>
                      <span>
                        {trouver(h.id)?.emoji} {trouver(h.id)?.nom}
                      </span>
                      <span className='text-muted-foreground tabular-nums'>{h.heure}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </Page>
  )
}
