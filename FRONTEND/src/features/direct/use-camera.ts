import { useCallback, useEffect, useRef, useState } from 'react'
import { predire } from '@/api/hooks'
import type { Prediction } from '@/api/types'
import { versJpeg } from '@/lib/images'
import { type GesteStable, Lissage } from '@/lib/lissage'
import { useReglages } from '@/stores/reglages'

const COTE_ENVOI = 480 // suffisant pour MediaPipe, environ 30 ko par image
const INTERVALLE_MIN_MS = 120 // 8 images par seconde au plus

type Cote = 'user' | 'environment'
/** La caméra avant ou arrière, ou une caméra précise. */
type Choix = { cote: Cote } | { deviceId: string }
type EtatCamera = 'arret' | 'demarrage' | 'active'

export function messageCamera(e: unknown): string {
  const nom = e instanceof DOMException ? e.name : ''
  if (nom === 'NotAllowedError') return "L'accès à la caméra est refusé. Autorise-la dans la barre d'adresse du navigateur."
  if (nom === 'NotFoundError') return 'Aucune caméra trouvée sur cet appareil.'
  if (nom === 'NotReadableError') return 'La caméra est déjà utilisée par une autre application.'
  return "Impossible d'ouvrir la caméra."
}

/** Ouvre la caméra et envoie une image à la fois : la suivante part quand la réponse est arrivée. */
export function useCamera({ hd = false } = {}) {
  const video = useRef<HTMLVideoElement>(null)
  const arret = useRef<AbortController | null>(null)
  const [etat, setEtat] = useState<EtatCamera>('arret')
  const [cote, setCote] = useState<Cote>('user')
  const [erreur, setErreur] = useState<string | null>(null)
  const [format, setFormat] = useState({ largeur: 4, hauteur: 3 })
  const [prediction, setPrediction] = useState<Prediction | null>(null)
  const [stable, setStable] = useState<GesteStable | null>(null)
  const [cadence, setCadence] = useState(0)

  const arreter = useCallback(() => {
    arret.current?.abort()
    arret.current = null
    setEtat('arret')
    setPrediction(null)
    setStable(null)
  }, [])

  const demarrer = useCallback(async (choix: Choix) => {
    arret.current?.abort()
    const controle = new AbortController()
    arret.current = controle
    const { signal } = controle
    if ('cote' in choix) setCote(choix.cote)
    setErreur(null)
    setPrediction(null)
    setStable(null)

    // Absent sans HTTPS (sauf sur localhost).
    if (!navigator.mediaDevices?.getUserMedia) {
      setErreur('La caméra exige une adresse en https://.')
      setEtat('arret')
      return
    }
    setEtat('demarrage')
    try {
      const flux = await navigator.mediaDevices.getUserMedia({
        video: {
          ...('deviceId' in choix ? { deviceId: { exact: choix.deviceId } } : { facingMode: choix.cote }),
          width: { ideal: hd ? 1920 : 640 },
          height: { ideal: hd ? 1080 : 480 },
        },
        audio: false,
      })
      const couper = () => flux.getTracks().forEach((piste) => piste.stop())
      if (signal.aborted) return couper()
      signal.addEventListener('abort', couper)
      video.current!.srcObject = flux
      await video.current!.play()
    } catch (e) {
      if (signal.aborted) return
      controle.abort()
      setErreur(messageCamera(e))
      setEtat('arret')
      return
    }
    setEtat('active')

    const canvas = document.createElement('canvas')
    const lissage = new Lissage()
    while (!signal.aborted) {
      const debut = performance.now()
      const v = video.current
      if (!v) return
      let pause = INTERVALLE_MIN_MS
      if (v.videoWidth > 0 && !document.hidden) {
        setFormat({ largeur: v.videoWidth, hauteur: v.videoHeight })
        try {
          const p = await predire(await versJpeg(v, v.videoWidth, v.videoHeight, COTE_ENVOI, canvas), signal)
          if (signal.aborted) return
          setPrediction(p)
          setStable(lissage.ajouter(p, useReglages.getState().seuil))
          setErreur(null)
          setCadence(1000 / Math.max(performance.now() - debut, INTERVALLE_MIN_MS))
        } catch (e) {
          if (signal.aborted) return
          lissage.vider()
          setPrediction(null)
          setStable(null)
          setErreur(e instanceof Error ? e.message : 'Erreur inconnue')
          pause = 2000 // laisse le serveur souffler avant de réessayer
        }
      }
      await new Promise((r) => setTimeout(r, Math.max(0, pause - (performance.now() - debut))))
    }
  }, [hd])

  // Coupe la caméra en quittant la page.
  useEffect(() => () => arret.current?.abort(), [])

  return { video, etat, cote, erreur, format, prediction, stable, cadence, demarrer, arreter }
}
