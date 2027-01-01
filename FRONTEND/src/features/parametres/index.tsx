import { useState } from 'react'
import { toast } from 'sonner'
import { useSante } from '@/api/hooks'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Page } from '@/components/vision/page'
import { API_PAR_DEFAUT, useReglages } from '@/stores/reglages'

export default function Parametres() {
  const r = useReglages()
  const [apiUrl, setApiUrl] = useState(r.apiUrl)
  const [seuil, setSeuil] = useState(Math.round(r.seuil * 100))
  const { data: sante, error } = useSante()

  const enregistrer = (ev: React.FormEvent) => {
    ev.preventDefault()
    const url = apiUrl.trim() || API_PAR_DEFAUT
    setApiUrl(url)
    r.modifier({ apiUrl: url, seuil: seuil / 100 })
    toast.success('Paramètres enregistrés dans ce navigateur.')
  }

  return (
    <Page titre='Paramètres' description='Gardés dans ce navigateur uniquement (localStorage).'>
      <div className='grid gap-4 lg:grid-cols-2'>
        <Card>
          <CardHeader>
            <CardTitle>Réglages</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={enregistrer} className='space-y-4'>
              <div className='space-y-2'>
                <Label htmlFor='api'>URL du BACKEND</Label>
                <Input id='api' type='url' value={apiUrl} onChange={(e) => setApiUrl(e.target.value)} placeholder={API_PAR_DEFAUT} />
              </div>
              <div className='space-y-2'>
                <Label htmlFor='seuil'>Confiance minimale (%)</Label>
                <Input id='seuil' type='number' required min={0} max={95} value={seuil} onChange={(e) => setSeuil(Number(e.target.value))} />
                <p className='text-muted-foreground text-xs'>En dessous, aucun geste n'est affiché en direct.</p>
              </div>
              <Button type='submit'>Enregistrer</Button>
            </form>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>État du BACKEND</CardTitle>
            <CardDescription>{r.apiUrl}</CardDescription>
          </CardHeader>
          <CardContent className='text-sm'>
            {error ? (
              <p className='text-[var(--etat-panne)]'>{error.message}</p>
            ) : (
              <p>{sante ? `Joignable, modèle ${sante.modele}` : 'Connexion…'}</p>
            )}
          </CardContent>
        </Card>
      </div>
    </Page>
  )
}
