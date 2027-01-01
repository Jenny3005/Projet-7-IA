#!/usr/bin/env bash
# Lance l'entraînement sur Kaggle, en privé.
#   ./envoyer.sh essai            fausses images, pour tester le code
#   ./envoyer.sh donnees DOSSIER  envoie les zips d'Images_brutes (dataset privé)
#   ./envoyer.sh entrainer        entraînement sur les vraies images
# Les identifiants viennent de ~/.kaggle ; ne jamais les mettre dans ce dépôt.
set -euo pipefail
ICI="$(cd "$(dirname "$0")" && pwd)"
KAGGLE="${KAGGLE:-kaggle}"
COMPTE="${COMPTE:-lioneltoton}"
DONNEES="$COMPTE/handvision-images-brutes"
MODE="${1:-}"

if [ "$MODE" = donnees ]; then
  printf '{"title":"handvision-images-brutes","id":"%s","licenses":[{"name":"other"}]}\n' "$DONNEES" \
    > "$2/dataset-metadata.json"
  "$KAGGLE" datasets create -p "$2" -r zip   # privé par défaut
  exit
fi
case "$MODE" in
  essai)     NOM=handvision-essai; ESSAI=True;  SOURCES='[]' ;;
  entrainer) NOM=handvision-cnn;   ESSAI=False; SOURCES="[\"$DONNEES\"]" ;;
  *) sed -n 2,6p "$0"; exit 1 ;;
esac
B="$ICI/build/$NOM"; mkdir -p "$B"
cat "$ICI/../../shared/handvision_commun/recadrage.py" "$ICI/entrainement.py" \
  | sed "s/^ESSAI = False/ESSAI = $ESSAI/" > "$B/$NOM.py"
cat > "$B/kernel-metadata.json" <<J
{"id":"$COMPTE/$NOM","title":"$NOM","code_file":"$NOM.py","language":"python","kernel_type":"script",
 "is_private":true,"enable_gpu":true,"enable_internet":true,"dataset_sources":$SOURCES,
 "competition_sources":[],"kernel_sources":[],"model_sources":[]}
J
"$KAGGLE" kernels push -p "$B"
