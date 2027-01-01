import { useSante } from '@/api/hooks'
import { sidebarData } from '../data/sidebar-data'
import { type SidebarData } from '../types'

/** La page Collecte n'apparaît que si le BACKEND l'autorise (en local). */
export function useSidebarData(): SidebarData {
  const { data } = useSante()
  if (data?.collecte) return sidebarData
  return {
    navGroups: sidebarData.navGroups.map((g) => ({ ...g, items: g.items.filter((i) => i.url !== '/collecte') })),
  }
}
