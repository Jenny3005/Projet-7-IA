import { useCallback, useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { IconCamera, IconPlayerPlay, IconPlayerStop, IconTrash } from '@tabler/icons-react'
import { toast } from 'sonner'
import { useGestes, useSante } from '@/api/hooks'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { CalqueMain } from '@/components/vision/calque-main'
import { Page } from '@/components/vision/page'
import { messageCamera, useCamera } from '@/features/direct/use-camera'
import { versJpeg } from '@/lib/images'
import { cn } from '@/lib/utils'
import { adressePhoto, enregistrer, retirer, usePhotos } from './api'

const PERSONNE = 'Lionel'
const OBJECTIF = 25 // comme la plupart des membres du groupe
const PAR_SERIE = 8 // ensuite, changer de fond ou de lumière
const PAUSE_S = 3
const DEUX_MAINS = ['coeur', 'deux_pouces']

/** Une consigne différente à chaque photo : des photos variées valent mieux que beaucoup de photos pareilles. */
const CONSIGNES = [
  'De face, main au centre',
  'Recule un peu la main',
  'Main à gauche du cadre',
  'Penche légèrement la main à gauche',
  'Approche la main, poignet visible',
  'Main à droite du cadre',
  'Penche légèrement la main à droite',
  'Main plus haut dans le cadre',
  'Tourne un peu la main de profil',
  'Main plus bas dans le cadre',
]
const CONSIGNES_AUCUN = [
  'Main détendue, sans geste',
  'Aucune main, seulement toi',
  'Main posée sur la joue',
  'Main à moitié fermée',
  'Tiens un stylo ou un téléphone',
  "Seulement le fond, sors de l'image",
  'Trois doigts levés',
  'Bras croisés',
]

function consigne(geste: string, n: number) {
  if (geste === 'aucun_geste') return CONSIGNES_AUCUN[n % CONSIGNES_AUCUN.length]
  const texte = CONSIGNES[n % CONSIGNES.length]
  if (DEUX_MAINS.includes(geste)) return texte.replace(/la main/g, 'les mains').replace(/^Main /, 'Mains ')
  return n % 2 ? `${texte} (main gauche)` : `${texte} (main droite)`
}

let audio: AudioContext | null = null
function bip(frequence: number) {
  audio ??= new AudioContext()
  const o = audio.createOscillator()
  const volume = audio.createGain()
  volume.gain.value = 0.1
  o.frequency.value = frequence
  o.connect(volume).connect(audio.destination)
  o.start()
  o.stop(audio.currentTime + 0.12)
}

const attendre = (ms: number) => new Promise((r) => setTimeout(r, ms))

export default function Collecte() {
  const { data: sante } = useSante()
  const { data: gestes = [] } = useGestes()
  const qc = useQueryClient()
  const { data: liste, error } = usePhotos(PERSONNE, !!sante?.collecte)
  const c = useCamera({ hd: true })
  const [cameras, setCameras] = useState<MediaDeviceInfo[]>([])
  const [cameraId, setCameraId] = useState('')
  const [probleme, setProbleme] = useState<string | null>(null)
  const [geste, setGeste] = useState('appel')
  const [serie, setSerie] = useState(false)
  const [compte, setCompte] = useState<string | null>(null)
  const [eclair, setEclair] = useState(false)
  const occupe = useRef(false)

  const photos = liste?.photos[geste] ?? []
  const nombre = photos.length
  const infos = gestes.find((g) => g.id === geste)
  const active = c.etat === 'active'
  const mainVue = (c.prediction?.mains.length ?? 0) > 0
  const sansMain = geste === 'aucun_geste'

  // Valeurs lues par la série, qui dure plusieurs secondes.
  const vivant = useRef({ mainVue, nombre })
  useEffect(() => {
    vivant.current = { mainVue, nombre }
  }, [mainVue, nombre])

  const { demarrer, arreter, video } = c
  const ouvrir = async () => {
    setProbleme(null)
    try {
      // Les noms des caméras ne sont connus qu'après l'autorisation.
      const flux = await navigator.mediaDevices.getUserMedia({ video: true })
      flux.getTracks().forEach((p) => p.stop())
      const trouvees = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput')
      setCameras(trouvees)
      const choisie = trouvees.find((d) => /brio/i.test(d.label)) ?? trouvees[0]
      if (!choisie) throw new DOMException('', 'NotFoundError')
      setCameraId(choisie.deviceId)
      await demarrer({ deviceId: choisie.deviceId })
    } catch (e) {
      setProbleme(messageCamera(e))
    }
  }

  const photographier = useCallback(async () => {
    const v = video.current
    if (!v?.videoWidth || occupe.current) return false
    occupe.current = true
    try {
      // Pleine résolution, sans effet miroir.
      const jpeg = await versJpeg(v, v.videoWidth, v.videoHeight, 4096, undefined, 0.95)
      setEclair(true)
      setTimeout(() => setEclair(false), 150)
      bip(880)
      const { mains } = await enregistrer(PERSONNE, geste, jpeg)
      if (mains === 0 && geste !== 'aucun_geste')
        toast.warning('Main non détectée sur cette photo : vérifie-la, et retire-la si elle est ratée.')
      await qc.invalidateQueries({ queryKey: ['collecte'] })
      return true
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Photo non enregistrée')
      return false
    } finally {
      occupe.current = false
    }
  }, [geste, qc, video])

  // Série automatique : les deux mains restent libres.
  useEffect(() => {
    if (!serie) return
    let fini = false
    void (async () => {
      for (let i = 0; i < PAR_SERIE && !fini; i++) {
        if (vivant.current.nombre >= OBJECTIF) break
        for (let s = PAUSE_S; s > 0 && !fini; s--) {
          setCompte(String(s))
          bip(440)
          await attendre(1000)
        }
        while (!fini && !sansMain && !vivant.current.mainVue) {
          setCompte('Montre ta main')
          await attendre(200)
        }
        if (fini || !(await photographier())) break
      }
      if (fini) return
      setSerie(false)
      toast.success('Série terminée. Change de fond ou de lumière avant la suivante.')
    })()
    return () => {
      fini = true
      setCompte(null)
    }
  }, [serie, sansMain, photographier])

  useEffect(() => {
    const touche = (e: KeyboardEvent) => {
      if (e.code !== 'Space' || e.repeat || !active || serie) return
      if (e.target instanceof HTMLElement && e.target.closest('input, select, [role=dialog]')) return
      e.preventDefault()
      void photographier()
    }
    window.addEventListener('keydown', touche)
    return () => window.removeEventListener('keydown', touche)
  }, [active, serie, photographier])

  const supprimer = async (nom: string) => {
    try {
      await retirer(PERSONNE, geste, nom)
      await qc.invalidateQueries({ queryKey: ['collecte'] })
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Photo non retirée')
    }
  }

  if (sante && !sante.collecte)
    return (
      <Page titre='Collecte'>
        <p className='text-muted-foreground'>Cette page ne fonctionne qu'en local (COLLECTE_DOSSIER dans BACKEND/.env).</p>
      </Page>
    )

  const total = Object.values(liste?.photos ?? {}).reduce((s, l) => s + l.length, 0)
  const message = probleme ?? c.erreur ?? error?.message

  return (
    <Page
      titre='Collecte'
      description={`Photos de ${PERSONNE} : ${total} sur ${OBJECTIF * 11}.`}
      actions={
        cameras.length > 0 && (
          <select
            aria-label='Caméra'
            className='bg-background h-9 rounded-md border px-3 text-sm'
            value={cameraId}
            disabled={serie}
            onChange={(e) => {
              setCameraId(e.target.value)
              void demarrer({ deviceId: e.target.value })
            }}
          >
            {cameras.map((d) => (
              <option key={d.deviceId} value={d.deviceId}>
                {d.label || 'Caméra'}
              </option>
            ))}
          </select>
        )
      }
    >
      {message && (
        <Alert variant='destructive' className='mb-4'>
          <AlertTitle>Problème</AlertTitle>
          <AlertDescription>{message}</AlertDescription>
        </Alert>
      )}

      <div className='mb-4 flex flex-wrap gap-2'>
        {gestes.map((g) => {
          const n = liste?.photos[g.id]?.length ?? 0
          return (
            <Button
              key={g.id}
              variant={g.id === geste ? 'default' : 'outline'}
              disabled={serie}
              aria-pressed={g.id === geste}
              onClick={(e) => {
                setGeste(g.id)
                e.currentTarget.blur() // la barre d'espace doit prendre une photo
              }}
            >
              {g.emoji} {g.nom}
              <span className={cn('tabular-nums', n >= OBJECTIF ? 'font-bold' : 'opacity-70')}>
                {n >= OBJECTIF ? '✓' : `${n}/${OBJECTIF}`}
              </span>
            </Button>
          )
        })}
      </div>

      <div className='grid gap-4 lg:grid-cols-3'>
        <div className='lg:col-span-2'>
          <div
            className='relative mx-auto max-h-[65svh] overflow-hidden rounded-xl bg-[var(--brand)]'
            style={{ aspectRatio: `${c.format.largeur} / ${c.format.hauteur}` }}
          >
            <div className='absolute inset-0 -scale-x-100'>
              <video ref={c.video} muted playsInline className={cn('h-full w-full', !active && 'invisible')} />
              {active && c.prediction && (
                <CalqueMain
                  prediction={c.prediction}
                  largeur={c.format.largeur}
                  hauteur={c.format.hauteur}
                  cadre={false}
                />
              )}
            </div>
            {!active && (
              <div className='absolute inset-0 flex items-center justify-center'>
                <Button size='lg' disabled={c.etat === 'demarrage'} onClick={ouvrir}>
                  <IconCamera /> {c.etat === 'demarrage' ? 'Ouverture…' : 'Ouvrir la caméra'}
                </Button>
              </div>
            )}
            {active && (
              <div className='absolute inset-x-0 top-0 bg-black/60 p-3 text-center text-lg font-semibold text-white'>
                {infos?.emoji} {infos?.nom} : {consigne(geste, nombre)}
              </div>
            )}
            {active && compte && (
              <div className='absolute inset-0 flex items-center justify-center text-7xl font-bold text-white [text-shadow:0_2px_12px_#000]'>
                {compte}
              </div>
            )}
            {eclair && <div className='absolute inset-0 bg-white/80' />}
          </div>

          {active && (
            <div className='mt-3 flex flex-wrap items-center gap-2'>
              <Button
                size='lg'
                disabled={serie}
                onClick={(e) => {
                  e.currentTarget.blur()
                  void photographier()
                }}
              >
                <IconCamera /> Photo (espace)
              </Button>
              <Button
                size='lg'
                variant='outline'
                disabled={!serie && nombre >= OBJECTIF}
                onClick={() => setSerie(!serie)}
              >
                {serie ? <IconPlayerStop /> : <IconPlayerPlay />}
                {serie ? 'Arrêter la série' : `Série de ${PAR_SERIE} photos`}
              </Button>
              <Button variant='ghost' disabled={serie} onClick={arreter}>
                Fermer la caméra
              </Button>
              <span className='ml-auto flex items-center gap-2 text-sm'>
                <span className={cn('size-2.5 rounded-full', mainVue ? 'bg-emerald-500' : 'bg-amber-500')} />
                {mainVue ? 'Main détectée' : 'Main non détectée'} · {c.format.largeur} × {c.format.hauteur}
              </span>
            </div>
          )}
          <ul className='text-muted-foreground mt-4 list-disc space-y-1 pl-5 text-sm'>
            <li>Garde la main à 40 cm ou plus de la caméra, avec le poignet visible.</li>
            <li>Change de fond, de lumière et si possible de vêtement entre les séries.</li>
            <li>Les points affichés sur la main ne sont pas enregistrés sur la photo.</li>
          </ul>
        </div>

        <div>
          <h2 className='mb-2 font-semibold'>
            {infos?.nom} : {nombre} photo{nombre > 1 && 's'}
          </h2>
          <div className='grid max-h-[65svh] grid-cols-2 gap-2 overflow-y-auto'>
            {photos.map((nom) => (
              <div key={nom} className='relative'>
                <img
                  src={adressePhoto(PERSONNE, geste, nom)}
                  alt=''
                  loading='lazy'
                  className='aspect-video w-full rounded-md object-cover'
                />
                <Button
                  size='icon'
                  variant='secondary'
                  className='absolute top-1 right-1 size-7'
                  aria-label='Retirer cette photo'
                  onClick={(e) => {
                    e.currentTarget.blur()
                    void supprimer(nom)
                  }}
                >
                  <IconTrash />
                </Button>
              </div>
            ))}
          </div>
          {liste && <p className='text-muted-foreground mt-3 text-xs break-all'>Dossier : {liste.dossier}</p>}
        </div>
      </div>
    </Page>
  )
}
