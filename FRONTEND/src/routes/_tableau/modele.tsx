import { createFileRoute } from '@tanstack/react-router'
import Modele from '@/features/modele'

export const Route = createFileRoute('/_tableau/modele')({ component: Modele })
