import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { ArrowUpRight, Download, MoveUpRight, Sparkles } from 'lucide-react'
import photoGroupe from '@/assets/groupe-17.webp'
import { Cadre } from '@/components/vitrine/cadre'
import { Main3D } from '@/components/vitrine/main-3d'
import { ARCHIVES, RAPPORT } from '@/components/vitrine/marque'
import { Paillettes } from '@/components/vitrine/paillettes'
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/vitrine/ui/accordion'
import { Button } from '@/components/vitrine/ui/button'
import { Collection } from './collection'
import { Regard } from './regard'

const BANDEAU = ['Heureuse année 2027', 'Dix gestes', 'Un CNN', 'Une webcam']

const ETAPES = [
  { n: '01', signe: '◒', nom: 'Trouver la main.', texte: 'MediaPipe repère 21 points par main dans l’image de la webcam.' },
  { n: '02', signe: '⌁', nom: 'Dessiner le squelette.', texte: 'Les points sont reliés sur un fond noir de 128 × 128 pixels, avec une couleur par doigt.' },
  { n: '03', signe: '✳︎', nom: 'Reconnaître le geste.', texte: 'Notre CNN donne une probabilité à chacune des onze classes. Le geste affiché est celui qui revient.' },
]

const QUESTIONS = [
  ['Mes images sont-elles enregistrées ?', 'Non. Chaque image est envoyée au serveur pour le calcul, traitée en mémoire, puis oubliée.'],
  ['Pourquoi ne pas donner la photo au CNN ?', 'Nous l’avons fait d’abord. Sur des personnes absentes de l’entraînement, il ne trouvait que 21 % des gestes. Avec le squelette et la même architecture, il en trouve 69 %.'],
  ['Comment le score est-il mesuré ?', 'Les images sont réparties en quatre groupes de personnes. Le modèle apprend sur trois groupes et il est testé sur le quatrième, à tour de rôle. Une personne testée n’a donc jamais été vue.'],
  ['Quels gestes restent difficiles ?', 'Ceux à deux mains, « un doigt » et l’absence de geste. Une main au repos ressemble à une main ouverte, et deux mains qui se touchent sont plus dures à détecter.'],
]

export default function Accueil() {
  const [vague, setVague] = useState(0)
  return (
    <Cadre titre='HandVision AI, groupe 17'>
      <Paillettes ecran vague={vague} />
      <section className='offcut-hero'>
        <div className='hero-copy' data-reveal>
          <p className='eyebrow'>
            <span className='status-dot' /> Projet 7 d’introduction à l’IA
          </p>
          <h1>
            Un geste,
            <br />
            <em>reconnu.</em>
            <span className='hero-star' aria-hidden='true'>
              ✳︎
            </span>
          </h1>
          <div className='hero-bottom-copy'>
            <p>
              HandVision AI lit dix gestes de la main
              <br />
              en direct, avec une simple webcam
              <br />
              et un réseau de neurones convolutif.
            </p>
            <div className='actions'>
              <Button render={<Link to='/test' />} nativeButton={false}>
                Tester le modèle <ArrowUpRight size={19} />
              </Button>
              <Button variant='outline' render={<a href={RAPPORT} download />} nativeButton={false}>
                Rapport PDF <Download size={18} />
              </Button>
            </div>
          </div>
        </div>
        <div className='hero-photo' data-scroll data-reveal>
          <img src={photoGroupe} alt='Trois étudiants du groupe 17 dans la cour de l’université' fetchPriority='high' />
          <Paillettes />
          <div className='voeux'>
            <p>Le groupe 17 vous souhaite une</p>
            <strong>Heureuse année 2027</strong>
          </div>
          <button type='button' className='round-note' onClick={() => setVague((v) => v + 1)}>
            <span>
              Encore des
              <br />
              paillettes
            </span>
            <Sparkles size={22} />
          </button>
        </div>
        <div className='hero-foot'>
          <span>
            MASTER 1, IFRI
            <br />
            UNIVERSITÉ D’ABOMEY-CALAVI
          </span>
          <span>
            ENCADREMENT
            <br />
            DR GUILLAUME SODJINOU
          </span>
          <Link to='/' hash='methode'>
            NOTRE MÉTHODE ↓
          </Link>
        </div>
      </section>
      <div className='offcut-marquee' aria-hidden='true'>
        <div className='marquee-track'>
          {[0, 1].map((groupe) => (
            <div className='marquee-group' key={groupe}>
              {[0, 1].map((fois) => (
                <span className='marquee-phrase' key={fois}>
                  {BANDEAU.flatMap((t) => [<span key={t}>{t}</span>, <i key={`${t}-i`}>✳︎</i>])}
                </span>
              ))}
            </div>
          ))}
        </div>
      </div>
      <Collection />
      <section className='story section-pad' id='methode'>
        <div className='story-illustration' data-scroll>
          <Main3D geste='main_ouverte' nom='Main ouverte' vue='points' />
          <div className='story-stamp'>
            exactitude
            <em>69 %</em>
            <span>PERSONNES JAMAIS VUES</span>
          </div>
          <span className='eyebrow'>21 points suffisent</span>
        </div>
        <div className='story-copy'>
          <p className='eyebrow' data-reveal>
            Ce qui a tout changé
          </p>
          <h2 data-reveal>
            Oublier la photo,
            <br />
            garder <em>la main.</em>
          </h2>
          <p data-reveal>
            Notre premier réseau apprenait sur les photos. Il réussissait avec les membres du groupe déjà vus, mais
            seulement 21 % du temps avec une nouvelle personne.
          </p>
          <p data-reveal>
            Nous lui montrons maintenant le squelette de la main, sans décor, sans lumière et sans couleur de peau. Avec
            la même architecture, il atteint 69 %.
          </p>
          <Link to='/documentation' className='text-link' data-reveal>
            Lire toute la méthode <MoveUpRight size={17} />
          </Link>
        </div>
      </section>
      <section className='making section-pad'>
        <div className='section-top' data-reveal>
          <p className='eyebrow'>De l’image à la réponse</p>
          <span className='eyebrow'>Trois étapes, environ 0,1 seconde</span>
        </div>
        <div className='making-steps'>
          {ETAPES.map((e) => (
            <article key={e.n} data-reveal data-scroll>
              <span className='step-glyph' aria-hidden='true'>
                {e.signe}
              </span>
              <span className='eyebrow'>Étape {e.n}</span>
              <h3>{e.nom}</h3>
              <p>{e.texte}</p>
            </article>
          ))}
        </div>
      </section>
      <Regard />
      <section className='studio-note section-pad' id='donnees' data-scroll>
        <div data-reveal>
          <p className='eyebrow'>Jeu de données en libre accès</p>
          <h2>
            Nos images,
            <br />
            <em>à télécharger.</em>
          </h2>
          <p>
            Onze classes, neuf dossiers, et les squelettes donnés au réseau.
            <br />
            Les visages sont floutés et les prénoms retirés.
          </p>
          <div className='actions'>
            <Button render={<a href={ARCHIVES.photos} download />} nativeButton={false}>
              Photos, 187 Mo <Download size={18} />
            </Button>
            <Button variant='outline' render={<a href={ARCHIVES.squelettes} download />} nativeButton={false}>
              Squelettes, 11 Mo <Download size={18} />
            </Button>
          </div>
        </div>
        <div className='note-object' data-reveal>
          <Main3D geste='ok' nom='OK' />
          <span>
            BASE NETTOYÉE
            <br />
            <em>1 636</em>
            <br />
            IMAGES
          </span>
        </div>
      </section>
      <section className='faq-section section-pad'>
        <div data-reveal>
          <p className='eyebrow'>Avant de tester</p>
          <h2>
            Quelques
            <br />
            <em>questions.</em>
          </h2>
          <Link to='/documentation' className='text-link'>
            Toute la documentation ↗︎
          </Link>
        </div>
        <Accordion multiple>
          {QUESTIONS.map(([q, r]) => (
            <AccordionItem key={q} value={q}>
              <AccordionTrigger>{q}</AccordionTrigger>
              <AccordionContent>{r}</AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </section>
      <section className='offcut-final section-pad'>
        <p className='eyebrow' data-reveal>
          La caméra s’ouvre dans votre navigateur
        </p>
        <Link to='/test' className='final-title' data-reveal>
          Montrez-nous
          <br />
          <em>un geste.</em>
          <span aria-hidden='true'>↗︎</span>
        </Link>
        <span className='final-flower' aria-hidden='true' data-scroll>
          ✳︎
        </span>
      </section>
    </Cadre>
  )
}
