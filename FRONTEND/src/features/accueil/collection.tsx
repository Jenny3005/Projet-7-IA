import { Link } from '@tanstack/react-router'
import { ArrowUpRight } from 'lucide-react'
import { Main3D } from '@/components/vitrine/main-3d'
import type { GesteId } from '@/components/vitrine/squelette'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/vitrine/ui/tabs'
import { geste, nombre } from './gestes'

const ONGLETS: { id: string; nom: string; gestes: GesteId[] }[] = [
  { id: 'mieux', nom: 'Les mieux reconnus', gestes: ['corne', 'v', 'poing'] },
  { id: 'une', nom: 'Les autres, à une main', gestes: ['ok', 'appel', 'main_ouverte', 'pouce', 'un_doigt'] },
  { id: 'deux', nom: 'À deux mains', gestes: ['deux_pouces', 'coeur'] },
]

export function Collection() {
  return (
    <section className='collection section-pad' id='gestes'>
      <div className='section-top' data-reveal>
        <div>
          <p className='eyebrow'>Ce que le modèle sait lire</p>
          <h2>
            Dix gestes, <em>onze classes.</em>
          </h2>
        </div>
        <span className='collection-count'>
          La onzième classe
          <br />
          est « aucun geste »
        </span>
      </div>
      <Tabs defaultValue='mieux'>
        <TabsList aria-label='Choisir un groupe de gestes'>
          {ONGLETS.map((o) => (
            <TabsTrigger key={o.id} value={o.id}>
              {o.nom}
            </TabsTrigger>
          ))}
        </TabsList>
        {ONGLETS.map((o) => (
          <TabsContent key={o.id} value={o.id}>
            <div className='product-grid' data-nombre={o.gestes.length}>
              {o.gestes.map(geste).map((g, i) => (
                <div className={`product-card teinte-${i % 3}`} key={g.id}>
                  <Link className='product-picture' to='/test' aria-label={`Tester le geste ${g.nom}`}>
                    <span className='product-number' aria-hidden='true'>
                      {g.emoji}
                    </span>
                    <Main3D geste={g.id} nom={g.nom} />
                    <span className='product-peek'>
                      Essayer ce geste <ArrowUpRight size={16} />
                    </span>
                  </Link>
                  <div className='product-info'>
                    <h3>
                      <Link to='/test'>{g.nom}</Link>
                    </h3>
                    <span>F1 {nombre(g.f1)}</span>
                    <p>{g.action}</p>
                  </div>
                </div>
              ))}
            </div>
          </TabsContent>
        ))}
      </Tabs>
      <p className='small muted collection-note'>
        Le F1-score va de 0 à 1. Il est mesuré sur des personnes absentes de l’entraînement.
      </p>
    </section>
  )
}
