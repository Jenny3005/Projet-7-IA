import {
  IconAdjustmentsHorizontal,
  IconBook,
  IconBrain,
  IconCamera,
  IconCameraPlus,
  IconHandStop,
  IconHome,
  IconPhoto,
} from '@tabler/icons-react'
import { type SidebarData } from '../types'

export const sidebarData: SidebarData = {
  navGroups: [
    {
      title: 'Reconnaissance',
      items: [
        { title: 'En direct', url: '/test', icon: IconCamera },
        { title: 'Tester une photo', url: '/photo', icon: IconPhoto },
        { title: 'Collecte', url: '/collecte', icon: IconCameraPlus },
      ],
    },
    {
      title: 'Projet',
      items: [
        { title: 'Accueil', url: '/', icon: IconHome },
        { title: 'Documentation', url: '/documentation', icon: IconBook },
        { title: 'Gestes', url: '/gestes', icon: IconHandStop },
        { title: 'Modèle', url: '/modele', icon: IconBrain },
        { title: 'Paramètres', url: '/parametres', icon: IconAdjustmentsHorizontal },
      ],
    },
  ],
}
