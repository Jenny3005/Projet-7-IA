import { createFileRoute } from '@tanstack/react-router'
import Collecte from '@/features/collecte'

export const Route = createFileRoute('/_tableau/collecte')({ component: Collecte })
