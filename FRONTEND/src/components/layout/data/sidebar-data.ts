import {
  IconAdjustmentsHorizontal,
  IconBrain,
  IconCamera,
  IconCameraPlus,
  IconHandStop,
  IconPhoto,
} from '@tabler/icons-react'
import { type SidebarData } from '../types'

export const sidebarData: SidebarData = {
  navGroups: [
    {
      title: 'Reconnaissance',
      items: [
        { title: 'En direct', url: '/', icon: IconCamera },
        { title: 'Tester une photo', url: '/photo', icon: IconPhoto },
        { title: 'Collecte', url: '/collecte', icon: IconCameraPlus },
      ],
    },
    {
      title: 'Projet',
      items: [
        { title: 'Gestes', url: '/gestes', icon: IconHandStop },
        { title: 'Modèle', url: '/modele', icon: IconBrain },
        { title: 'Paramètres', url: '/parametres', icon: IconAdjustmentsHorizontal },
      ],
    },
  ],
}
