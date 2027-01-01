import { createFileRoute } from '@tanstack/react-router'
import Photo from '@/features/photo'

export const Route = createFileRoute('/_tableau/photo')({ component: Photo })
