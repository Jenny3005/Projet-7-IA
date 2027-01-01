import hljs from 'highlight.js/lib/core'
import python from 'highlight.js/lib/languages/python'
import { ArrowUpRight } from 'lucide-react'
import { CODE } from '@/components/vitrine/marque'

hljs.registerLanguage('python', python)

/** Extrait les fonctions demandées d'un vrai fichier du dépôt : la page ne peut pas se périmer. */
function extraire(source: string, noms: string[]) {
  const lignes = source.split('\n')
  const morceaux = noms.map((nom) => {
    const debut = lignes.findIndex((l) => l.trimStart().startsWith(`def ${nom}(`))
    if (debut < 0) throw new Error(`fonction absente : ${nom}`)
    const retrait = lignes[debut].length - lignes[debut].trimStart().length
    let fin = debut + 1
    while (fin < lignes.length && (!lignes[fin].trim() || lignes[fin].length - lignes[fin].trimStart().length > retrait)) fin++
    return { debut, texte: lignes.slice(debut, fin).map((l) => l.slice(retrait)).join('\n').trimEnd() }
  })
  return { ligne: morceaux[0].debut + 1, texte: morceaux.map((m) => m.texte).join('\n\n\n') }
}

export function Code({ fichier, source, fonctions }: { fichier: string; source: string; fonctions: string[] }) {
  const { ligne, texte } = extraire(source, fonctions)
  return (
    <div className='code'>
      <header>
        <span>{fichier}</span>
        <a href={`${CODE}${fichier}#L${ligne}`} target='_blank' rel='noopener'>
          Fichier complet <ArrowUpRight size={13} style={{ display: 'inline' }} />
        </a>
      </header>
      {/* Texte du dépôt, échappé par highlight.js. */}
      <pre tabIndex={0} aria-label={`Extrait de ${fichier}`}>
        <code dangerouslySetInnerHTML={{ __html: hljs.highlight(texte, { language: 'python' }).value }} />
      </pre>
    </div>
  )
}
