#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "=== [1/4] Validando GPU NVIDIA no WSL2 ==="
if ! nvidia-smi &> /dev/null; then
    echo "ERRO: GPU nao detectada no WSL2. Verifique drivers NVIDIA no Windows e nvidia-container-toolkit."
    exit 1
fi

echo "=== [2/4] Criando diretorios de modelos ==="
mkdir -p models/{checkpoints,controlnet,ipadapter,clip_vision,vae}

download_if_missing() {
    local url="$1"
    local dest="$2"
    if [ ! -f "$dest" ]; then
        echo "Baixando $(basename "$dest")..."
        wget -q --show-progress "$url" -O "$dest"
    else
        echo "OK (ja existe): $(basename "$dest")"
    fi
}

echo "=== [3/4] Baixando pesos base travados (SDXL + ControlNet + IP-Adapter) ==="
download_if_missing "https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/main/sd_xl_base_1.0.safetensors" "models/checkpoints/sd_xl_base_1.0.safetensors"
download_if_missing "https://huggingface.co/diffusers/controlnet-depth-sdxl-1.0/resolve/main/diffusion_pytorch_model.fp16.safetensors" "models/controlnet/controlnet-depth-sdxl-1.0.fp16.safetensors"
download_if_missing "https://huggingface.co/h94/IP-Adapter/resolve/main/sdxl_models/ip-adapter-plus_sdxl_vit-h.safetensors" "models/ipadapter/ip-adapter-plus_sdxl_vit-h.safetensors"
download_if_missing "https://huggingface.co/h94/IP-Adapter/resolve/main/models/image_encoder/model.safetensors" "models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors"

echo "=== [4/4] Construindo imagem Docker ==="
docker compose -f docker/docker-compose.yml build

echo "Setup finalizado! Use: ./docker/run.sh /caminho/para/seu-filme"
