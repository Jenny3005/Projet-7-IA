## Projet

HandVision AI, projet 7 d'introduction à l'IA, Master 1 (IFRI), groupe 17 : un CNN reconnaît 10 gestes
de la main et « aucun geste » en temps réel avec une webcam. Répondre en **français**, simplement.
Vue d'ensemble : `README.md` à la racine. Branche de travail : `lionel`.

| Dossier | Rôle | Doc |
|---|---|---|
| `ENGINE/` | travail du groupe (P1 à P10), entraînement Kaggle, export ONNX | `ENGINE/AGENT_INSTRUCTION_ENTRAINEMENT.md` |
| `BACKEND/` | API FastAPI : MediaPipe, squelette, CNN en ONNX | `BACKEND/AGENT_INSTRUCTION_BACKEND_CI-CD_DEPLOY.md` |
| `FRONTEND/` | site Vite + React | `FRONTEND/AGENT_INSTRUCTION_FRONTEND_CI-CD_DEPLOY.md` |
| `shared/` | code commun à l'entraînement et à l'API | les deux premiers |

## Déploiement

Avant tout push sur `lionel` ou tout déploiement, lire `MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md`, puis le
doc du périmètre. Production :
- site : https://handvision-ia-projet.totonlionel.com
- API : https://backend-handvision-ia-projet.totonlionel.com

Connexion au serveur pour les vérifications : `ssh lionel_admin_serveur` (alias déjà configuré).

## Règles transverses

- **Dépôt public**, qui appartient à une autre membre du groupe. Aucun secret ni **aucune photo**
  (visages des membres) dans Git. Le dataset et les notebooks Kaggle restent **privés**.
  Seule exception : la photo du groupe de la page d'accueil. La version **publique** de la base (sans GPS, visages
  floutés, prénoms remplacés) se fabrique avec `ENGINE/dataset_public/` ; ne jamais publier les originaux.
- Ne jamais afficher ni committer les valeurs de `.env.prod`, ni celles des clés Kaggle et Hugging Face
  (`~/.kaggle`, `~/.cache/huggingface`). Seuls les noms de variables peuvent être cités.
- Ne jamais committer, pousser ou déployer sans demande explicite. Ne jamais pousser sur `main`.
- Stager les fichiers un par un (`git add <fichier>`), jamais `git add -A` ou `git add .`.
- Serveur partagé : ne jamais arrêter nginx, ni toucher à un conteneur, un vhost ou un dossier qui n'a
  pas le préfixe `handvision-ia-projet` / `backend-handvision-ia-projet`.
- Les entraînements se font sur **Kaggle**, pas sur le PC de l'utilisateur.
- Toujours donner le score sur des **personnes jamais vues**, et dire comment il a été mesuré.
