import { useEffect, useState } from 'react'
import { Link } from '@tanstack/react-router'
import { ArrowUpRight, Download } from 'lucide-react'
import reconnaissance from '@depot/BACKEND/app/reconnaissance.py?raw'
import entrainement from '@depot/ENGINE/kaggle_entrainement/entrainement.py?raw'
import entrainementSquelette from '@depot/ENGINE/kaggle_entrainement/entrainement_squelette.py?raw'
import squelette from '@depot/shared/handvision_commun/squelette.py?raw'
import { Cadre } from '@/components/vitrine/cadre'
import { ARCHIVES, CODE, DEPOT, RAPPORT } from '@/components/vitrine/marque'
import resultats from '@/components/vitrine/resultats.json'
import { Button } from '@/components/vitrine/ui/button'
import { Code } from './code'
import { Comparaison, Matrice, ParClasse } from './graphiques'

const SECTIONS = [
  ['objectif', 'Objectif'],
  ['donnees', 'Données'],
  ['squelette', 'De la photo au squelette'],
  ['reseau', 'Le réseau'],
  ['entrainement', 'Entraînement et test'],
  ['resultats', 'Résultats'],
  ['robustesse', 'Robustesse'],
  ['application', 'Application'],
  ['limites', 'Limites'],
  ['code', 'Lire le code'],
  ['telecharger', 'Télécharger les données'],
] as const

const GROUPES = [
  ['1', '2', '360', '22,0 %'],
  ['2', '3', '345', '21,1 %'],
  ['3', '2', '458', '28,0 %'],
  ['4', '2', '473', '28,9 %'],
]
const COUCHES = [
  ['Entrée', 'Dessin du squelette', '128 × 128 × 3'],
  ['Bloc 1', '32 filtres 3 × 3', '64 × 64 × 32'],
  ['Bloc 2', '64 filtres 3 × 3', '32 × 32 × 64'],
  ['Bloc 3', '128 filtres 3 × 3', '16 × 16 × 128'],
  ['Bloc 4', '256 filtres 3 × 3', '8 × 8 × 256'],
  ['Global Average Pooling', 'Moyenne de chaque carte', '256'],
  ['Dropout', '40 %', '256'],
  ['Dense, Softmax', 'Une probabilité par classe', '11'],
]
const ROBUSTESSE = [
  ['Images normales', 'Aucune', '81,5 %', ''],
  ['Flou', 'Filtre gaussien 5 × 5', '82,2 %', '+0,7'],
  ['Faible luminosité', 'Intensité × 0,4', '78,2 %', '−3,3'],
  ['Rotation', '+20°', '80,7 %', '−0,8'],
  ['Rotation', '−20°', '79,3 %', '−2,2'],
  ['Zoom', '× 1,3', '69,8 %', '−11,7'],
  ['Bruit', 'Gaussien, écart-type 25', '49,1 %', '−32,4'],
]
const FICHIERS = [
  ['shared/handvision_commun/squelette.py', 'Détection de la main et dessin du squelette'],
  ['ENGINE/kaggle_entrainement/entrainement.py', 'Nettoyage, groupes de personnes, architecture du CNN'],
  ['ENGINE/kaggle_entrainement/entrainement_squelette.py', 'Entraînement et évaluation du modèle en service'],
  ['ENGINE/export_onnx/exporter.py', 'Passage de Keras à ONNX, avec contrôle des réponses'],
  ['BACKEND/app/reconnaissance.py', 'De l’image reçue au geste annoncé'],
  ['BACKEND/app/main.py', 'L’API'],
  ['FRONTEND/src/features/direct/use-camera.ts', 'La caméra dans le navigateur'],
]

function Tableau({ titre, entetes, lignes, nombres = [] }: { titre: string; entetes: string[]; lignes: string[][]; nombres?: number[] }) {
  const classe = (i: number) => (nombres.includes(i) ? 'n' : undefined)
  return (
    <div className='tableau' tabIndex={0} role='region' aria-label={titre}>
      <table>
        <caption>{titre}</caption>
        <thead>
          <tr>
            {entetes.map((e, i) => (
              <th key={e} className={classe(i)}>
                {e}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {lignes.map((l, k) => (
            <tr key={k}>
              {l.map((c, i) => (
                <td key={i} className={classe(i)}>
                  {c}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Menu() {
  const [active, setActive] = useState<string>('objectif')
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entrees) => entrees.forEach((e) => e.isIntersecting && setActive(e.target.id)),
      { rootMargin: '-15% 0px -75%' }
    )
    SECTIONS.forEach(([id]) => {
      const el = document.getElementById(id)
      if (el) observer.observe(el)
    })
    return () => observer.disconnect()
  }, [])
  return (
    <nav className='doc-menu' aria-label='Sommaire'>
      {SECTIONS.map(([id, nom]) => (
        <a key={id} href={`#${id}`} aria-current={active === id}>
          {nom}
        </a>
      ))}
    </nav>
  )
}

export default function Documentation() {
  const p1 = (v: number) => `${(v * 100).toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`
  return (
    <Cadre titre='Documentation, HandVision AI'>
      <div className='doc'>
        <header className='doc-tete'>
          <p className='eyebrow'>Documentation</p>
          <h1>
            Comment nous
            <br />
            <em>l’avons fait.</em>
          </h1>
          <p>
            Cette page explique la méthode, montre les parties du code à lire en premier et donne accès aux données. Les
            extraits viennent directement des fichiers du dépôt.
          </p>
          <div className='actions'>
            <Button render={<a href={RAPPORT} download />} nativeButton={false}>
              Télécharger le rapport (PDF, 16 pages) <Download size={18} />
            </Button>
          </div>
          <div className='chiffres'>
            <div>
              <strong>{p1(resultats.moyenne)}</strong>
              <span>d’exactitude sur des personnes jamais vues, moyenne de trois entraînements</span>
            </div>
            <div>
              <strong>{p1(resultats.photos)}</strong>
              <span>avec le même CNN appris sur les photos</span>
            </div>
            <div>
              <strong>1 636</strong>
              <span>images gardées après nettoyage, en onze classes</span>
            </div>
            <div>
              <strong>393 000</strong>
              <span>paramètres environ, un réseau léger</span>
            </div>
          </div>
        </header>
        <Menu />
        <div className='doc-corps'>
          <section id='objectif'>
            <h2>Objectif</h2>
            <p>
              Le projet demande un CNN capable de reconnaître des gestes de la main avec une webcam, puis d’associer
              chaque geste à une action. Nous avons retenu dix gestes et une classe « aucun geste ».
            </p>
            <p>
              Nous avons ajouté une exigence : le modèle doit fonctionner avec une personne qu’il n’a jamais vue. C’est
              la situation réelle de quelqu’un qui ouvre le site pour la première fois.
            </p>
          </section>

          <section id='donnees'>
            <h2>Données</h2>
            <p>
              Les neuf membres du groupe ont réuni 1 744 images : 1 466 dans la première série, presque toutes prises au
              téléphone, puis 278 prises à la webcam. Le nettoyage se fait en trois étapes.
            </p>
            <ul>
              <li>Redressement des photos enregistrées couchées par le téléphone.</li>
              <li>Retrait de 105 copies exactes.</li>
              <li>Retrait de 3 images présentes dans plusieurs gestes à la fois.</li>
            </ul>
            <p>Il reste 1 636 images, réparties en quatre groupes de personnes.</p>
            <Tableau titre='Groupes utilisés pour le test' entetes={['Groupe', 'Personnes', 'Images', 'Part']} lignes={GROUPES} nombres={[1, 2, 3]} />
            <div className='doc-note'>
              <p>
                Un des neuf dossiers contient 33 images d’illustration, et non des photos prises par un membre. Sans
                elles, l’exactitude du premier entraînement reste de 69,6 %.
              </p>
            </div>
          </section>

          <section id='squelette'>
            <h2>De la photo au squelette</h2>
            <p>
              Le CNN entraîné sur les photos retenait les images d’entraînement, mais reconnaissait mal les gestes d’une
              nouvelle personne. Une explication probable est qu’il s’appuyait aussi sur le décor, la lumière ou la peau.
              Nous avons donc changé ce que le réseau reçoit.
            </p>
            <ol className='etapes'>
              <li>
                <b>Photo</b>
                Redressée, réduite, éclaircie si besoin.
              </li>
              <li>
                <b>Détection</b>
                MediaPipe donne 21 points par main, pour deux mains au plus.
              </li>
              <li>
                <b>Dessin</b>
                Points reliés sur fond noir, une couleur par doigt.
              </li>
              <li>
                <b>CNN</b>
                Onze probabilités, une par classe.
              </li>
            </ol>
            <p>
              Le dessin est centré et mis à l’échelle : la position et la taille de la main ne comptent plus. MediaPipe
              est un outil déjà entraîné par Google, qui fournit les points sans connaître nos gestes. C’est notre CNN qui
              reconnaît le geste.
            </p>
            <h3>Le dessin donné au réseau</h3>
            <Code fichier='shared/handvision_commun/squelette.py' source={squelette} fonctions={['cadre', 'dessiner']} />
            <h3>Chercher la main en plusieurs essais</h3>
            <p>
              Avec un seul essai, la main était trouvée sur environ 69 % des images. Jusqu’à sept essais, avec une image
              réduite, éclaircie, entourée d’une marge ou tournée, portent ce taux à 90,6 %.
            </p>
            <Code fichier='shared/handvision_commun/squelette.py' source={squelette} fonctions={['trouver_mains', 'trouver_deux_mains']} />
          </section>

          <section id='reseau'>
            <h2>Le réseau</h2>
            <p>
              Le CNN a quatre blocs. Chacun enchaîne une convolution 3 × 3, une normalisation par lots, une activation
              ReLU et un Max Pooling qui divise la taille par deux.
            </p>
            <Tableau titre='Architecture du CNN' entetes={['Couche', 'Détail', 'Sortie']} lignes={COUCHES} nombres={[2]} />
            <Code fichier='ENGINE/kaggle_entrainement/entrainement.py' source={entrainement} fonctions={['construire_cnn']} />
          </section>

          <section id='entrainement'>
            <h2>Entraînement et test</h2>
            <h3>Tester sur des personnes jamais vues</h3>
            <p>
              Si les photos d’une même personne se trouvent à la fois dans l’entraînement et dans le test, le score est
              trop flatteur. Chaque personne appartient donc à un seul groupe. Le CNN apprend sur trois groupes, puis il
              est testé sur le quatrième, à tour de rôle.
            </p>
            <Code fichier='ENGINE/kaggle_entrainement/entrainement.py' source={entrainement} fonctions={['faire_plis']} />
            <h3>Réglages</h3>
            <ul>
              <li>Optimiseur Adam, pas d’apprentissage de 0,001 qui diminue jusqu’à 0,00001.</li>
              <li>Lots de 32 images, 60 époques, classes pondérées selon leur effectif.</li>
              <li>Durée fixée à l’avance : aucun arrêt n’est choisi en regardant les personnes testées.</li>
              <li>Trois entraînements avec des départs différents, pour vérifier que le résultat est stable.</li>
            </ul>
            <h3>Varier les mains</h3>
            <p>
              À chaque époque, les points sont légèrement modifiés avant le dessin : miroir, rotation jusqu’à 25°,
              étirement et petites erreurs de position.
            </p>
            <Code fichier='ENGINE/kaggle_entrainement/entrainement_squelette.py' source={entrainementSquelette} fonctions={['varier_points', 'apprendre']} />
          </section>

          <section id='resultats'>
            <h2>Résultats</h2>
            <p>
              Le CNN sur squelette atteint {p1(resultats.moyenne)} en moyenne, contre {p1(resultats.photos)} sur les
              photos. Une main non détectée compte comme une réponse « aucun geste », donc les échecs de MediaPipe sont
              inclus.
            </p>
            <Tableau
              titre='Trois entraînements, personnes jamais vues'
              entetes={['Entraînement', 'Toutes les images', 'Main détectée', 'F1 moyen']}
              lignes={[
                ...resultats.essais.map((e, i) => [String(i + 1), p1(e.toutes), p1(e.trouvee), e.f1.toLocaleString('fr-FR', { maximumFractionDigits: 2, minimumFractionDigits: 2 })]),
                ['Moyenne', p1(resultats.moyenne), p1(resultats.main_trouvee), '0,69'],
              ]}
              nombres={[1, 2, 3]}
            />
            <Comparaison />
            <p>
              Le tout premier modèle du projet affichait 54,8 %. Ce chiffre n’est pas comparable : ses images de test
              étaient tirées au hasard, et une même personne pouvait se trouver des deux côtés.
            </p>
            <ParClasse />
            <Matrice />
            <p>Trois confusions dominent :</p>
            <ul>
              <li>« Aucun geste » et « Main ouverte », car une main au repos ressemble à une main ouverte.</li>
              <li>« Cœur » annoncé comme « Aucun geste », quand les mains se cachent l’une l’autre.</li>
              <li>« Deux pouces » et « Pouce levé », quand une seule des deux mains est trouvée.</li>
            </ul>
          </section>

          <section id='robustesse'>
            <h2>Robustesse</h2>
            <p>
              Nous avons dégradé 275 images avant la détection de la main. Ce test utilise le modèle final, qui a déjà vu
              ces images : seul l’écart avec la première ligne est à interpréter.
            </p>
            <Tableau titre='Effet des perturbations' entetes={['Condition', 'Perturbation', 'Exactitude', 'Écart (points)']} lignes={ROBUSTESSE} nombres={[2, 3]} />
            <p>
              Le flou léger, la rotation et la faible lumière gênent peu. Le bruit est la principale faiblesse : MediaPipe
              ne trouve alors la main que sur 61,1 % des images.
            </p>
          </section>

          <section id='application'>
            <h2>Application</h2>
            <p>
              Le navigateur envoie les images de la webcam à une API (FastAPI). Le serveur trouve la main, dessine le
              squelette et interroge le CNN, converti au format ONNX. Le calcul prend environ 70 à 110 millisecondes par
              image. Aucune image n’est enregistrée.
            </p>
            <Code fichier='BACKEND/app/reconnaissance.py' source={reconnaissance} fonctions={['_par_squelette']} />
            <p>
              Un geste s’affiche seulement s’il revient au moins trois fois dans les cinq dernières réponses assez sûres.
              Cela évite les changements brusques.
            </p>
          </section>

          <section id='limites'>
            <h2>Limites</h2>
            <ul>
              <li>« Aucun geste » reste la classe la plus faible : l’application peut annoncer un geste inexistant.</li>
              <li>Les gestes à deux mains dépendent de la détection des deux mains, réussie moins d’une fois sur deux.</li>
              <li>Neuf dossiers ne représentent pas toute la diversité des mains.</li>
              <li>Le site n’a pas encore été évalué avec plusieurs utilisateurs devant leur webcam.</li>
              <li>
                Dans un essai exploratoire, un classifieur plus simple (SVM) appliqué aux points a atteint environ 75 %.
                Le CNN, demandé par le sujet, garde donc une marge de progression.
              </li>
            </ul>
          </section>

          <section id='code'>
            <h2>Lire le code</h2>
            <p>
              Le dépôt est public. Le travail présenté ici se trouve sur la branche <code>lionel</code>. Nous conseillons
              cet ordre de lecture.
            </p>
            <div className='tableau' tabIndex={0} role='region' aria-label='Fichiers à lire'>
              <table>
                <thead>
                  <tr>
                    <th>Fichier</th>
                    <th>Rôle</th>
                  </tr>
                </thead>
                <tbody>
                  {FICHIERS.map(([f, role]) => (
                    <tr key={f}>
                      <td>
                        <a href={`${CODE}${f}`} target='_blank' rel='noopener'>
                          {f}
                        </a>
                      </td>
                      <td>{role}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Button render={<a href={`${DEPOT}/tree/lionel`} target='_blank' rel='noopener' />} nativeButton={false}>
              Ouvrir le dépôt <ArrowUpRight size={18} />
            </Button>
          </section>

          <section id='telecharger'>
            <h2>Télécharger les données</h2>
            <p>
              Les deux archives sont en accès libre pour un usage pédagogique. Chacune contient une notice et le fichier{' '}
              <code>images.csv</code>, qui donne le geste, la personne et le groupe de test de chaque image.
            </p>
            <div className='telechargements'>
              <div className='telechargement'>
                <h3>Photos</h3>
                <p>Pour voir la base, ou refaire toute la chaîne.</p>
                <ul>
                  <li>1 603 photos, 1 280 pixels au plus</li>
                  <li>ZIP, 187 Mo</li>
                </ul>
                <Button render={<a href={ARCHIVES.photos} download />} nativeButton={false}>
                  Télécharger les photos <Download size={18} />
                </Button>
              </div>
              <div className='telechargement'>
                <h3>Squelettes</h3>
                <p>Ce que le CNN reçoit vraiment. Suffit pour refaire l’entraînement.</p>
                <ul>
                  <li>1 482 dessins de 128 × 128 pixels et les 21 points</li>
                  <li>ZIP, 11 Mo</li>
                </ul>
                <Button render={<a href={ARCHIVES.squelettes} download />} nativeButton={false}>
                  Télécharger les squelettes <Download size={18} />
                </Button>
              </div>
            </div>
            <div className='doc-note'>
              <p>
                Pour protéger les membres du groupe, les prénoms sont remplacés par P1 à P9 et les informations cachées
                des photos (position GPS, date, appareil) sont retirées. Le fond est flouté quand il montrait un visage
                ou un écran. Les 33 images d’illustration sont fournies sous forme de squelettes seulement, car leur
                origine n’est pas connue.
              </p>
            </div>
            <Link to='/test' className='text-link'>
              Tester le modèle <ArrowUpRight size={16} />
            </Link>
          </section>
        </div>
      </div>
    </Cadre>
  )
}
