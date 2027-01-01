import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import points from './points.json'
import { DOIGTS, OS_PAUME, type GesteId, type Vue } from './squelette'

type Props = { geste: GesteId; vue: Vue; tourne: boolean; paused: boolean }

const maillages = new Map<GesteId, Promise<ArrayBuffer>>()

/** Maillage produit par outils/mains_3d.py : nombre de sommets et de faces, sommets (int16), faces (uint16). */
async function chargerMain(geste: GesteId) {
  let fichier = maillages.get(geste)
  if (!fichier) {
    fichier = fetch(`/gestes3d/${geste}.bin`).then((r) => {
      if (!r.ok) throw new Error(`maillage absent : ${geste}`)
      return r.arrayBuffer()
    })
    fichier.catch(() => maillages.delete(geste))
    maillages.set(geste, fichier)
  }
  const octets = await fichier
  const [sommets, faces] = new Uint32Array(octets, 0, 2)
  const positions = Float32Array.from(new Int16Array(octets, 8, sommets * 3), (v) => v / 8192)
  const geometrie = new THREE.BufferGeometry()
  geometrie.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  geometrie.setIndex(new THREE.BufferAttribute(new Uint16Array(octets, 8 + sommets * 6, faces * 3), 1))
  geometrie.computeVertexNormals()
  return geometrie
}

function ombre() {
  const toile = document.createElement('canvas')
  toile.width = toile.height = 128
  const ctx = toile.getContext('2d')!
  const degrade = ctx.createRadialGradient(64, 64, 5, 64, 64, 64)
  degrade.addColorStop(0, 'rgba(9, 32, 36, 0.34)')
  degrade.addColorStop(0.35, 'rgba(9, 32, 36, 0.17)')
  degrade.addColorStop(1, 'rgba(9, 32, 36, 0)')
  ctx.fillStyle = degrade
  ctx.fillRect(0, 0, 128, 128)
  return new THREE.CanvasTexture(toile)
}

/** Les 21 points reliés ; `couleurs` donne les teintes vues par le CNN. */
function squelette(geste: GesteId, couleurs: boolean) {
  const groupe = new THREE.Group()
  const articulation = new THREE.SphereGeometry(couleurs ? 0.034 : 0.058, 24, 16)
  const matiere = (c: string) =>
    couleurs ? new THREE.MeshBasicMaterial({ color: c, toneMapped: false }) : new THREE.MeshStandardMaterial({ color: c, roughness: 0.35 })
  const sombre = matiere('#10262b')
  for (const main of points[geste] as number[][][]) {
    const p = main.map(([x, y, z]) => new THREE.Vector3(x, y, z))
    for (const { os, couleur } of [...DOIGTS, { os: OS_PAUME, couleur: '#c8c8c8' }]) {
      const m = matiere(couleurs ? couleur : '#0f766e')
      os.slice(1).forEach((j, k) => {
        const a = p[os[k]]
        const b = p[j]
        const baton = new THREE.Mesh(new THREE.CylinderGeometry(0.027, 0.027, a.distanceTo(b), 14), m)
        baton.position.copy(a).add(b).multiplyScalar(0.5)
        baton.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize())
        groupe.add(baton)
      })
      if (couleurs) for (const i of os) groupe.add(new THREE.Mesh(articulation, m).translateX(p[i].x).translateY(p[i].y).translateZ(p[i].z))
    }
    if (!couleurs) for (const q of p) groupe.add(new THREE.Mesh(articulation, sombre).translateX(q.x).translateY(q.y).translateZ(q.z))
  }
  groupe.traverse((o) => (o.castShadow = !couleurs))
  return groupe
}

function liberer(racine: THREE.Object3D) {
  racine.traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return
    o.geometry.dispose()
    o.material.dispose()
  })
}

export default function Scene({ geste, vue, tourne, paused }: Props) {
  const montage = useRef<HTMLDivElement>(null)
  const reglages = useRef({ vue, tourne, paused })
  const redessiner = useRef<() => void>(() => {})
  useEffect(() => {
    reglages.current = { vue, tourne, paused }
    redessiner.current()
  }, [vue, tourne, paused])

  useEffect(() => {
    const element = montage.current
    const hote = element?.parentElement
    if (!element || !hote) return
    let rendu: THREE.WebGLRenderer
    try {
      rendu = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'low-power' })
    } catch {
      return // le dessin plat reste affiché
    }
    const petit = matchMedia('(max-width: 760px)').matches
    rendu.setPixelRatio(Math.min(devicePixelRatio, petit ? 1.4 : 1.75))
    rendu.toneMapping = THREE.ACESFilmicToneMapping
    rendu.toneMappingExposure = 1.05
    rendu.shadowMap.enabled = true
    rendu.shadowMap.type = THREE.VSMShadowMap
    element.appendChild(rendu.domElement)

    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(31, 1, 0.1, 30)
    camera.position.set(1.1, 1.9, 5.5)
    const pmrem = new THREE.PMREMGenerator(rendu)
    const piece = new RoomEnvironment()
    const environnement = pmrem.fromScene(piece, 0.04)
    scene.environment = environnement.texture
    scene.environmentIntensity = 0.55
    piece.dispose()
    pmrem.dispose()

    const pivot = new THREE.Group()
    const vues: Record<Vue, THREE.Object3D> = { main: new THREE.Group(), points: squelette(geste, false), cnn: squelette(geste, true) }
    pivot.add(...Object.values(vues))
    scene.add(pivot)

    const soleil = new THREE.DirectionalLight('#fffaf0', 3.2)
    soleil.position.set(-3, 6, 4)
    soleil.castShadow = true
    soleil.shadow.mapSize.setScalar(petit ? 512 : 1024)
    soleil.shadow.radius = 6
    soleil.shadow.blurSamples = 8
    Object.assign(soleil.shadow.camera, { left: -2, right: 2, top: 2.5, bottom: -2, near: 0.1, far: 15 })
    soleil.shadow.normalBias = 0.03
    const contre = new THREE.DirectionalLight('#c9f3ec', 1.6)
    contre.position.set(4, 2, -4)
    scene.add(soleil, new THREE.HemisphereLight('#f3fffc', '#35544f', 1.1), contre)
    const textureOmbre = ombre()
    const sol = new THREE.Mesh(
      new THREE.PlaneGeometry(2.7, 1.9),
      new THREE.MeshBasicMaterial({ map: textureOmbre, transparent: true, depthWrite: false })
    )
    sol.rotation.x = -Math.PI / 2
    sol.position.y = -0.07
    scene.add(sol)

    let raf = 0
    let vivant = true
    let visible = false
    let perdu = false
    let pret = false
    let dernier = 0
    let survolX = 0
    let survolY = 0
    let defile = 0
    let rotation = -0.5
    let inclinaison = 0
    const dessiner = (temps: number) => {
      raf = 0
      if (!vivant || !visible || document.hidden || perdu) return
      const dt = Math.min((temps - dernier) / 1000 || 1 / 60, 0.06)
      dernier = temps
      const r = reglages.current
      const but = (r.tourne ? Math.PI * 0.88 : 0) + (r.paused ? 0 : defile * 0.7 + survolX * 0.4)
      const butIncl = r.paused ? 0 : survolY * 0.07
      const k = r.paused ? 1 : 1 - Math.exp(-dt * 7)
      rotation += (but - rotation) * k
      inclinaison += (butIncl - inclinaison) * k
      pivot.rotation.set(inclinaison, rotation, 0)
      for (const v of Object.keys(vues) as Vue[]) vues[v].visible = v === r.vue
      sol.visible = r.vue !== 'cnn'
      rendu.render(scene, camera)
      if (pret || r.vue !== 'main') hote.dataset.rendered = 'true'
      if (Math.abs(but - rotation) + Math.abs(butIncl - inclinaison) > 0.0005) raf = requestAnimationFrame(dessiner)
    }
    const planifier = () => {
      if (!raf && vivant && visible && !document.hidden && !perdu) raf = requestAnimationFrame(dessiner)
    }
    redessiner.current = planifier

    chargerMain(geste).then(
      (geometrie) => {
        if (!vivant) return geometrie.dispose()
        const sculpture = new THREE.Mesh(
          geometrie,
          new THREE.MeshPhysicalMaterial({ color: '#0e7268', roughness: 0.42, clearcoat: 0.35, clearcoatRoughness: 0.4, sheen: 0.3, sheenColor: new THREE.Color('#b9efe6') })
        )
        sculpture.castShadow = sculpture.receiveShadow = true
        vues.main.add(sculpture)
        pret = true
        planifier()
      },
      () => {} // maillage absent : le dessin plat reste affiché
    )

    const suivreDefilement = () => {
      if (!visible) return
      const b = hote.getBoundingClientRect()
      defile = Math.max(-0.7, Math.min(0.7, (innerHeight / 2 - (b.top + b.height / 2)) / innerHeight))
      planifier()
    }
    const haut = new THREE.Box3().setFromObject(vues.points).max.y
    const redimensionner = () => {
      const l = element.clientWidth
      const h = element.clientHeight
      if (!l || !h) return
      rendu.setSize(l, h, false)
      camera.aspect = l / h
      camera.fov = Math.min(44, Math.max(31, 31 / Math.min(l / h, 1)))
      camera.lookAt(0, haut / 2 - 0.02, 0)
      camera.updateProjectionMatrix()
      planifier()
    }
    const observer = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting
      if (visible) {
        redimensionner()
        suivreDefilement()
      }
    })
    observer.observe(hote)
    const tailles = new ResizeObserver(redimensionner)
    tailles.observe(element)
    const bouger = (e: PointerEvent) => {
      if (e.pointerType !== 'mouse') return
      const b = hote.getBoundingClientRect()
      survolX = ((e.clientX - b.left) / b.width - 0.5) * 2
      survolY = ((e.clientY - b.top) / b.height - 0.5) * 2
      planifier()
    }
    const quitter = () => {
      survolX = survolY = 0
      planifier()
    }
    const perte = (e: Event) => {
      e.preventDefault()
      perdu = true
      delete hote.dataset.rendered
    }
    const retour = () => {
      perdu = false
      planifier()
    }
    hote.addEventListener('pointermove', bouger, { passive: true })
    hote.addEventListener('pointerleave', quitter)
    addEventListener('scroll', suivreDefilement, { passive: true })
    document.addEventListener('visibilitychange', planifier)
    rendu.domElement.addEventListener('webglcontextlost', perte)
    rendu.domElement.addEventListener('webglcontextrestored', retour)
    redimensionner()
    return () => {
      vivant = false
      redessiner.current = () => {}
      cancelAnimationFrame(raf)
      observer.disconnect()
      tailles.disconnect()
      hote.removeEventListener('pointermove', bouger)
      hote.removeEventListener('pointerleave', quitter)
      removeEventListener('scroll', suivreDefilement)
      document.removeEventListener('visibilitychange', planifier)
      rendu.domElement.removeEventListener('webglcontextlost', perte)
      rendu.domElement.removeEventListener('webglcontextrestored', retour)
      liberer(scene)
      textureOmbre.dispose()
      environnement.dispose()
      rendu.dispose()
      rendu.forceContextLoss()
      rendu.domElement.remove()
      delete hote.dataset.rendered
    }
  }, [geste])
  return <div className='object-world' ref={montage} aria-hidden='true' />
}
