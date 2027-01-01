import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarRail,
} from '@/components/ui/sidebar'
import { NavGroup } from '@/components/layout/nav-group'
import { useSante } from '@/api/hooks'
import { cn } from '@/lib/utils'
import { useSidebarData } from './hooks/use-sidebar-data'

function PastilleConnexion() {
  const { data, isError } = useSante()
  const texte = isError ? 'BACKEND injoignable' : data ? `Modèle ${data.modele}` : 'Connexion…'
  return (
    <div
      title={texte}
      className='flex items-center gap-2 rounded-[10px] bg-white/10 px-3 py-2 text-xs text-white group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0'
    >
      <span className={cn('size-2.5 shrink-0 rounded-full', isError ? 'bg-red-400' : data ? 'bg-emerald-400' : 'bg-zinc-400')} />
      <span className='truncate group-data-[collapsible=icon]:hidden'>{texte}</span>
    </div>
  )
}

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const sidebarData = useSidebarData()

  return (
    <Sidebar collapsible='icon' variant='floating' {...props}>
      <SidebarHeader className='m-2 flex flex-row items-center justify-center gap-2 rounded-[10px] bg-white p-3'>
        <img src='/main.svg' alt='' className='h-10 w-10 shrink-0 object-contain' />
        <span className='text-sm leading-tight font-semibold text-[var(--brand)] group-data-[collapsible=icon]:hidden'>
          HandVision AI
          <span className='block text-xs font-normal text-zinc-500'>Groupe 17 · IFRI</span>
        </span>
      </SidebarHeader>
      <SidebarContent className='bg-[var(--brand)]'>
        {sidebarData.navGroups.map((group) => (
          <NavGroup key={group.title} {...group} />
        ))}
      </SidebarContent>
      <SidebarFooter className='bg-[var(--brand)]'>
        <PastilleConnexion />
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  )
}
