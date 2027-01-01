import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { ArrowUpRight, RotateCcw } from 'lucide-react'
import { Main3D } from '@/components/vitrine/main-3d'
import type { GesteId, Vue } from '@/components/vitrine/squelette'
import { Button } from '@/components/vitrine/ui/button'
import { RadioGroup, RadioGroupItem } from '@/components/vitrine/ui/radio-group'
import { geste, GESTES } from './gestes'

const VUES: { id: Vue; nom: string; fond: string; texte: string; repere: string }[] = [
  { id: 'main', nom: 'La main', fond: '#17897f', texte: 'La forme, telle que nous la voyons.', repere: 'Sculpture 3D' },
  { id: 'points', nom: 'Les 21 points', fond: 'radial-gradient(circle, #10262b 28%, #b5d8d2 30%)', texte: 'MediaPipe repère le poignet, les articulations et le bout des doigts.', repere: '21 points par main' },
  { id: 'cnn', nom: 'La vue du CNN', fond: 'conic-gradient(#ff5050 0 20%, #50ff50 0 40%, #508cff 0 60%, #ffff50 0 80%, #ff50ff 0)', texte: 'Une couleur par doigt sur fond noir : le réseau ne reçoit rien d’autre.', repere: '128 × 128 pixels' },
]

/** Le même geste vu de trois façons. */
export function Regard() {
  const [id, setId] = useState<GesteId>('v')
  const [vue, setVue] = useState<Vue>('main')
  const [tourne, setTourne] = useState(false)
  const choisie = VUES.find((v) => v.id === vue)!
  return (
    <section className='configurator section-pad' id='regard'>
      <div className='config-object' data-vue={vue}>
        <span className='eyebrow'>
          {geste(id).nom} / {choisie.nom}
        </span>
        <div className='config-stage'>
          <Main3D geste={id} nom={geste(id).nom} vue={vue} tourne={tourne} />
        </div>
        <Button variant='ghost' onClick={() => setTourne((v) => !v)} aria-pressed={tourne}>
          <RotateCcw size={17} /> Voir l’autre côté
        </Button>
        <span className='dimension'>{choisie.repere}</span>
      </div>
      <div className='config-copy' data-reveal>
        <p className='eyebrow'>Un même geste, trois regards</p>
        <h2>
          Voyez comme
          <br />
          <em>le réseau voit.</em>
        </h2>
        <p>Choisissez un geste, puis passez de la main au dessin que reçoit le CNN.</p>
        <fieldset>
          <legend className='eyebrow'>Le geste</legend>
          <RadioGroup value={id} onValueChange={(v) => setId(v as GesteId)} className='gestes-choix' aria-label='Choisir un geste'>
            {GESTES.map((g) => (
              <RadioGroupItem key={g.id} value={g.id} aria-label={g.nom} title={g.nom}>
                {g.id === 'deux_pouces' ? <span style={{ fontSize: 15 }}>{g.emoji}</span> : g.emoji}
              </RadioGroupItem>
            ))}
          </RadioGroup>
        </fieldset>
        <fieldset>
          <legend className='eyebrow'>Le regard</legend>
          <RadioGroup value={vue} onValueChange={(v) => setVue(v as Vue)} className='finish-options' aria-label='Choisir un regard'>
            {VUES.map((v) => (
              <RadioGroupItem key={v.id} value={v.id} className='finish-option' aria-label={v.nom}>
                <span style={{ background: v.fond }} />
                {v.nom}
              </RadioGroupItem>
            ))}
          </RadioGroup>
        </fieldset>
        <p className='finish-mood' role='status'>
          {choisie.texte}
        </p>
        <Button nativeButton={false} render={<Link to='/test' />}>
          Essayer devant la caméra <ArrowUpRight size={19} />
        </Button>
      </div>
    </section>
  )
}
