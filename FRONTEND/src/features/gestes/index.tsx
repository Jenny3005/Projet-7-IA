import { useGestes } from '@/api/hooks'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Card, CardContent } from '@/components/ui/card'
import { Page } from '@/components/vision/page'

export default function Gestes() {
  const { data: gestes, error } = useGestes()
  return (
    <Page titre='Gestes' description='Les 10 gestes que le modèle a appris.'>
      {error && (
        <Alert variant='destructive'>
          <AlertTitle>Problème</AlertTitle>
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}
      <div className='grid grid-cols-2 gap-4 sm:grid-cols-3 xl:grid-cols-5'>
        {gestes
          ?.filter((g) => g.id !== 'aucun_geste')
          .map((g) => (
            <Card key={g.id}>
              <CardContent className='text-center'>
                <div className='text-5xl'>{g.emoji}</div>
                <div className='mt-3 font-semibold'>{g.nom}</div>
                <div className='text-muted-foreground text-sm'>{g.action}</div>
              </CardContent>
            </Card>
          ))}
      </div>
    </Page>
  )
}
