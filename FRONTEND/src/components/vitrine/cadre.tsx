import { useEffect, useState } from 'react'
import { Link } from '@tanstack/react-router'
import { ArrowUpRight, Menu } from 'lucide-react'
import { useMouvement } from './contexte'
import { DEPOT, MENU, RAPPORT } from './marque'
import { Mouvement } from './mouvement'
import { Button } from './ui/button'
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from './ui/sheet'
import './vitrine.css'
import './plus.css'

function Entete() {
  const [ouvert, setOuvert] = useState(false)
  const fermer = () => setOuvert(false)
  return (
    <header className='site-header'>
      <Link to='/' className='wordmark' aria-label='HandVision AI, accueil'>
        <img src='/main.svg' alt='' />
        HandVision
      </Link>
      <nav className='desktop-nav' aria-label='Navigation principale'>
        {MENU.map((m) => (
          <Link key={m.hash} to='/' hash={m.hash}>
            {m.nom}
          </Link>
        ))}
        <Link to='/documentation'>Documentation</Link>
      </nav>
      <Button className='header-cta' render={<Link to='/test' />} nativeButton={false}>
        Tester le modèle
        <ArrowUpRight size={17} />
      </Button>
      <Sheet open={ouvert} onOpenChange={setOuvert}>
        <SheetTrigger render={<Button variant='unstyled' className='menu-toggle' aria-label='Ouvrir le menu' />}>
          <Menu />
        </SheetTrigger>
        <SheetContent>
          <SheetTitle>HandVision</SheetTitle>
          <SheetDescription>Projet 7, groupe 17.</SheetDescription>
          <nav aria-label='Navigation mobile'>
            {MENU.map((m) => (
              <Link key={m.hash} to='/' hash={m.hash} onClick={fermer}>
                {m.nom}
                <ArrowUpRight />
              </Link>
            ))}
            <Link to='/documentation' onClick={fermer}>
              Documentation
              <ArrowUpRight />
            </Link>
            <Link to='/test' onClick={fermer}>
              Tester le modèle
              <ArrowUpRight />
            </Link>
          </nav>
        </SheetContent>
      </Sheet>
    </header>
  )
}

function Pied() {
  const { paused, toggle } = useMouvement()
  return (
    <footer className='site-footer'>
      <div className='footer-top'>
        <Link className='footer-logo' to='/'>
          HandVision
          <img src='/main.svg' alt='' />
        </Link>
        <p>
          Projet 7 d’introduction à l’IA, groupe 17.
          <br />
          <span className='muted'>Master 1, IFRI, Université d’Abomey-Calavi.</span>
        </p>
      </div>
      <div className='footer-links'>
        <nav aria-label='Pages'>
          <Link to='/test'>Tester le modèle</Link>
          <Link to='/documentation'>Documentation</Link>
          <Link to='/documentation' hash='telecharger'>
            Jeu de données
          </Link>
          <a href={RAPPORT} download>
            Rapport (PDF)
          </a>
          <a href={`${DEPOT}/tree/lionel`} target='_blank' rel='noopener'>
            Code source
          </a>
        </nav>
        <Button variant='ghost' onClick={toggle} aria-pressed={paused}>
          {paused ? 'Relancer les animations' : 'Arrêter les animations'}
        </Button>
      </div>
      <div className='footer-credit'>
        <span>Groupe 17, année académique 2026-2027</span>
        <a href='https://github.com/ln-dev7/landing-pages' target='_blank' rel='noopener'>
          Mise en page adaptée de « offcut », par LN (MIT)
        </a>
      </div>
    </footer>
  )
}

export function Cadre({ titre, children }: { titre: string; children: React.ReactNode }) {
  useEffect(() => {
    const avant = document.title
    document.title = titre
    return () => {
      document.title = avant
    }
  }, [titre])
  return (
    <Mouvement>
      <a className='skip-link' href='#contenu'>
        Aller au contenu
      </a>
      <Entete />
      <main id='contenu'>{children}</main>
      <Pied />
    </Mouvement>
  )
}
