FROM pytorch/pytorch:2.4.1-cuda12.4-cudnn9-runtime

ENV DEBIAN_FRONTEND=noninteractive \
    BLENDER_MAJOR=5.2 \
    BLENDER_VER=5.2.2 \
    COMFY_COMMIT=v0.3.10

WORKDIR /opt

RUN apt-get update && apt-get install -y --no-install-recommends \
    git wget xz-utils ca-certificates \
    libgl1-mesa-glx libglib2.0-0 libxrender1 libxi6 libxkbcommon0 libsm6 \
    && rm -rf /var/lib/apt/lists/*

# 1. Blender 5.2.2 LTS (Alinhado ao mocap-studio)
RUN wget -q "https://download.blender.org/release/Blender${BLENDER_MAJOR}/blender-${BLENDER_VER}-linux-x64.tar.xz" -O /tmp/blender.tar.xz \
    && tar -xf /tmp/blender.tar.xz -C /opt/ \
    && ln -s /opt/blender-${BLENDER_VER}-linux-x64/blender /usr/local/bin/blender \
    && rm /tmp/blender.tar.xz

# 2. ComfyUI (Versao travada)
RUN git clone "https://github.com/comfyanonymous/ComfyUI.git" /opt/ComfyUI \
    && cd /opt/ComfyUI \
    && git checkout ${COMFY_COMMIT} \
    && pip install --no-cache-dir -r requirements.txt

# 3. Custom Nodes travados por commit SHA exato
WORKDIR /opt/ComfyUI/custom_nodes

RUN git clone "https://github.com/Fannovel16/comfyui_controlnet_aux.git" \
    && cd comfyui_controlnet_aux \
    && git checkout c2655d2970d810d8a3d71deed204cdf416b66132 \
    && pip install --no-cache-dir -r requirements.txt

RUN git clone "https://github.com/cubiq/ComfyUI_IPAdapter_plus.git" \
    && cd ComfyUI_IPAdapter_plus \
    && git checkout a0f451a5113cf9becb0847b92884cb10cbdec0ef

RUN git clone "https://github.com/Acly/comfyui-tooling-nodes.git" \
    && cd comfyui-tooling-nodes \
    && git checkout 4d5ee9add6f7775085d868f079a9cdfdcf1382c2

# 4. Dependencias do worker Python
RUN pip install --no-cache-dir pydantic==2.10.3 requests==2.32.3 websocket-client==1.8.0

WORKDIR /workspace
EXPOSE 8188
CMD ["python", "/opt/ComfyUI/main.py", "--listen", "0.0.0.0", "--port", "8188"]
