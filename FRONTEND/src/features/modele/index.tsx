import { useModele } from '@/api/hooks'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Card, CardContent } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableRow } from '@/components/ui/table'
import { Page } from '@/components/vision/page'

const RECADRAGES = {
  centre: "Carré au centre de l'image",
  main: 'Carré autour de la main, trouvée par MediaPipe',
  squelette: 'Squelette de la main (21 points de MediaPipe) dessiné sur fond noir',
}

export default function Modele() {
  const { data: m, error } = useModele()
  const lignes: [string, string][] = m
    ? [
        ['Modèle en service', m.nom],
        ['Précision mesurée', `${(m.precision * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %`],
        ['Conditions du test', m.protocole],
        ['Zone donnée au CNN', RECADRAGES[m.recadrage]],
        ['Entrée', '128 × 128 pixels, en couleur'],
        ['Classes', `${m.classes.length} (10 gestes et « aucun geste »)`],
      ]
    : []
  return (
    <Page titre='Modèle' description='Le réseau de neurones convolutif (CNN) entraîné par le groupe 17.'>
      {error && (
        <Alert variant='destructive'>
          <AlertTitle>Problème</AlertTitle>
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}
      {m && (
        <Card className='max-w-3xl'>
          <CardContent>
            <Table>
              <TableBody>
                {lignes.map(([nom, valeur]) => (
                  <TableRow key={nom}>
                    <TableCell className='font-medium'>{nom}</TableCell>
                    <TableCell className='whitespace-normal'>{valeur}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}
    </Page>
  )
}
