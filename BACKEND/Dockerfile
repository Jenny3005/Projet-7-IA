# Image de production du BACKEND (FastAPI + MediaPipe + CNN en ONNX).
# Contexte de build = RACINE du dépôt, car l'API importe shared/handvision_commun
# et le détecteur de mains d'ENGINE/ (voir le .dockerignore racine).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MPLCONFIGDIR=/tmp/matplotlib

# Bibliothèques système exigées par MediaPipe et OpenCV
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libegl1 libgles2 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY BACKEND/requirements.txt BACKEND/requirements.txt
RUN pip install -r BACKEND/requirements.txt

# Même arborescence que le dépôt : app/__init__.py cherche shared/ deux dossiers au-dessus.
COPY shared ./shared
COPY ENGINE/P3_preparation_base/hand_landmarker.task ./ENGINE/P3_preparation_base/hand_landmarker.task
COPY BACKEND/modele ./BACKEND/modele
COPY BACKEND/app ./BACKEND/app

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin api
USER api

WORKDIR /srv/BACKEND
EXPOSE 8710

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8710/api/health', timeout=3)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8710", "--proxy-headers", "--forwarded-allow-ips=*"]
