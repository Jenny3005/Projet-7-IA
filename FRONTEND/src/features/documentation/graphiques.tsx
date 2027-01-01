import liste from '@depot/shared/gestes.json'
import resultats from '@/components/vitrine/resultats.json'

const pct = (v: number, d = 0) => `${(v * 100).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })} %`
const dec = (v: number) => v.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const nom = (id: string) => liste.find((g) => g.id === id)?.nom ?? id
const SQUELETTE = '#0f766e'
const PHOTOS = '#9aabae' // gris : la référence à battre

function Piste({ valeur, couleur, texte, titre }: { valeur: number; couleur: string; texte: string; titre: string }) {
  return (
    <div className='piste' title={titre}>
      <i style={{ width: `${valeur * 86}%`, background: couleur }} />
      {texte}
    </div>
  )
}

export function Comparaison() {
  return (
    <figure className='graphique'>
      <p className='titre'>Exactitude par groupe de personnes testé</p>
      <div className='legende'>
        <span>
          <i style={{ background: SQUELETTE }} />
          CNN sur squelette
        </span>
        <span>
          <i style={{ background: PHOTOS }} />
          CNN sur photos
        </span>
      </div>
      <div className='barres'>
        {resultats.plis.map((p) => (
          <div className='barre-groupe' key={p.groupe}>
            <span>Groupe {p.groupe}</span>
            <div className='pistes'>
              <Piste valeur={p.squelette} couleur={SQUELETTE} texte={pct(p.squelette)} titre={`Groupe ${p.groupe}, squelette : ${pct(p.squelette, 1)}`} />
              <Piste valeur={p.photos} couleur={PHOTOS} texte={pct(p.photos)} titre={`Groupe ${p.groupe}, photos : ${pct(p.photos, 1)}`} />
            </div>
          </div>
        ))}
      </div>
      <figcaption>
        Même architecture, mêmes groupes, 60 époques. Squelette : moyenne de trois entraînements. Photos : un
        entraînement. Une réponse au hasard donnerait environ 9 %.
      </figcaption>
    </figure>
  )
}

export function ParClasse() {
  const classes = [...resultats.classes].sort((a, b) => b.f1 - a.f1)
  return (
    <>
      <figure className='graphique'>
        <p className='titre'>F1-score par classe</p>
        <div className='barres' style={{ marginTop: 18, gap: 6 }}>
          {classes.map((c) => (
            <div className='barre-groupe' key={c.id}>
              <span>{nom(c.id)}</span>
              <Piste valeur={c.f1} couleur={SQUELETTE} texte={dec(c.f1)} titre={`${nom(c.id)} : précision ${dec(c.precision)}, rappel ${dec(c.rappel)}, ${c.images} images`} />
            </div>
          ))}
        </div>
        <figcaption>Premier entraînement, toutes les images, personnes jamais vues. 1 serait un score parfait.</figcaption>
      </figure>
      <div className='tableau' tabIndex={0} role='region' aria-label='Résultats par classe'>
        <table>
          <caption>
            Précision : part des réponses correctes quand le modèle annonce ce geste. Rappel : part des vrais exemples
            retrouvés.
          </caption>
          <thead>
            <tr>
              <th>Classe</th>
              <th className='n'>Précision</th>
              <th className='n'>Rappel</th>
              <th className='n'>F1-score</th>
              <th className='n'>Images</th>
            </tr>
          </thead>
          <tbody>
            {classes.map((c) => (
              <tr key={c.id}>
                <th scope='row'>{nom(c.id)}</th>
                <td className='n'>{dec(c.precision)}</td>
                <td className='n'>{dec(c.rappel)}</td>
                <td className='n'>{dec(c.f1)}</td>
                <td className='n'>{c.images}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

export function Matrice() {
  const ids = resultats.classes.map((c) => c.id)
  return (
    <figure className='graphique'>
      <p className='titre'>Matrice de confusion</p>
      <div className='matrice' tabIndex={0} role='region' aria-label='Matrice de confusion'>
        <table>
          <thead>
            <tr>
              <td />
              {ids.map((id) => (
                <th key={id} scope='col'>
                  {nom(id)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {resultats.matrice.map((ligne, i) => {
              const total = ligne.reduce((a, b) => a + b, 0)
              return (
                <tr key={ids[i]}>
                  <th scope='row'>{nom(ids[i])}</th>
                  {ligne.map((n, j) => {
                    const part = n / total
                    return (
                      <td
                        key={ids[j]}
                        title={`${nom(ids[i])} classé « ${nom(ids[j])} » : ${n} sur ${total}`}
                        style={{ background: `color-mix(in oklab, #0f766e ${Math.round(part * 100)}%, #eef5f3)`, color: part > 0.5 ? '#fff' : '#10262b' }}
                      >
                        {n || ''}
                      </td>
                    )
                  })}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <figcaption>En ligne, le vrai geste ; en colonne, la réponse du CNN. Plus la case est foncée, plus la part est grande.</figcaption>
    </figure>
  )
}
