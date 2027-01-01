import fs from 'fs'
import path from 'path'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react-swc'
import tailwindcss from '@tailwindcss/vite'
import { tanstackRouter } from '@tanstack/router-plugin/vite'

/** En local, sert les archives du jeu de données ; en production, c'est nginx (location /donnees/). */
function donneesLocales(): Plugin {
  const dossier = path.resolve(__dirname, '../../dataset_public')
  return {
    name: 'donnees-locales',
    configureServer(serveur) {
      serveur.middlewares.use('/donnees', (req, res, next) => {
        const nom = path.basename((req.url ?? '').split('?')[0])
        const fichier = path.join(dossier, nom)
        if (!nom.endsWith('.zip') || !fs.existsSync(fichier)) return next()
        res.setHeader('Content-Type', 'application/zip')
        res.setHeader('Content-Length', fs.statSync(fichier).size)
        fs.createReadStream(fichier).pipe(res)
      })
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    tanstackRouter({
      target: 'react',
      autoCodeSplitting: true,
    }),
    react(),
    tailwindcss(),
    donneesLocales(),
  ],
  // La documentation affiche le vrai code du dépôt (ENGINE/, shared/).
  server: { fs: { allow: ['..'] } },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
      '@depot': path.resolve(__dirname, '..'),

      // fix loading all icon chunks in dev mode
      // https://github.com/tabler/tabler-icons/issues/1233
      '@tabler/icons-react': '@tabler/icons-react/dist/esm/icons/index.mjs',
    },
  },
})
