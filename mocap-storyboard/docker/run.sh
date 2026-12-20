#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Uso: $0 <caminho-para-film-root> [scene_number]"
    exit 1
fi

export FILM_ROOT="$(realpath "$1")"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ ! -f "$FILM_ROOT/film.json" ]; then
    echo "ERRO: '$FILM_ROOT' não contém um film.json válido do mocap-writer."
    exit 1
fi

mkdir -p "$FILM_ROOT/storyboard/shots" "$FILM_ROOT/storyboard/renders"

docker compose -f "$REPO_ROOT/docker/docker-compose.yml" up -d

if [ $# -ge 2 ]; then
    SCENE_NUM="$2"
    echo "Executando renderização da Cena $SCENE_NUM..."
    docker exec mocap_storyboard python3 /workspace/src/render_pipeline.py --film /film --scene "$SCENE_NUM"
else
    echo "Serviço ativo em http://127.0.0.1:8188 (pronto para Krita AI Diffusion e Claude MCP)."
fi
