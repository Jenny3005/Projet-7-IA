import { createFileRoute } from '@tanstack/react-router'
import Gestes from '@/features/gestes'

export const Route = createFileRoute('/_tableau/gestes')({ component: Gestes })
