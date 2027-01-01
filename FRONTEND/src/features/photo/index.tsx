import { useEffect, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { predire, useGestes } from '@/api/hooks'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { CalqueMain } from '@/components/vision/calque-main'
import { Page } from '@/components/vision/page'
import { Probabilites } from '@/components/vision/probabilites'
import { versJpeg } from '@/lib/images'

async function analyser(fichier: File) {
  let bitmap: ImageBitmap
  try {
    // Le navigateur redresse la photo selon l'EXIF.
    bitmap = await createImageBitmap(fichier, { imageOrientation: 'from-image' })
  } catch {
    throw new Error('Image illisible par ce navigateur. Utilise une photo JPEG ou PNG.')
  }
  const { width: largeur, height: hauteur } = bitmap
  const jpeg = await versJpeg(bitmap, largeur, hauteur, 1280)
  bitmap.close()
  return { url: URL.createObjectURL(jpeg), largeur, hauteur, prediction: await predire(jpeg) }
}

export default function Photo() {
  const { data: gestes = [] } = useGestes()
  const [vue, setVue] = useState<Awaited<ReturnType<typeof analyser>> | null>(null)
  const envoi = useMutation({
    mutationFn: analyser,
    onMutate: () => setVue(null),
    onSuccess: setVue,
    onError: () => {}, // l'erreur est affichée dans la page
  })
  useEffect(() => () => {
    if (vue) URL.revokeObjectURL(vue.url)
  }, [vue])

  const geste = vue && gestes.find((g) => g.id === vue.prediction.geste)

  return (
    <Page titre='Tester une photo' description="La photo est analysée par le serveur, sans être enregistrée.">
      <div className='mb-4 max-w-md space-y-2'>
        <Label htmlFor='photo'>Photo d'un geste</Label>
        <Input
          id='photo'
          type='file'
          accept='image/*'
          disabled={envoi.isPending}
          onChange={(e) => {
            const fichier = e.target.files?.[0]
            e.target.value = '' // permet de renvoyer la même photo
            if (fichier) envoi.mutate(fichier)
          }}
        />
      </div>
      {envoi.isPending && <p className='text-muted-foreground'>Analyse…</p>}
      {envoi.error && (
        <Alert variant='destructive'>
          <AlertTitle>Problème</AlertTitle>
          <AlertDescription>{envoi.error.message}</AlertDescription>
        </Alert>
      )}
      {vue && (
        <div className='grid gap-4 lg:grid-cols-3'>
          <div className='lg:col-span-2'>
            <div className='relative mx-auto w-fit overflow-hidden rounded-xl'>
              <img src={vue.url} alt='Photo analysée' className='max-h-[70svh] max-w-full' />
              <CalqueMain prediction={vue.prediction} largeur={vue.largeur} hauteur={vue.hauteur} />
            </div>
          </div>
          <Card className='self-start'>
            <CardHeader>
              <CardTitle className='text-2xl'>
                {geste?.emoji} {geste?.nom ?? vue.prediction.geste}
              </CardTitle>
              {vue.prediction.mains.length === 0 && (
                <p className='text-muted-foreground text-sm'>Aucune main trouvée : la réponse est « aucun geste » par défaut.</p>
              )}
            </CardHeader>
            <CardContent>
              <Probabilites prediction={vue.prediction} gestes={gestes} />
            </CardContent>
          </Card>
        </div>
      )}
    </Page>
  )
}
