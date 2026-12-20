import argparse
import json
import subprocess
import urllib.request
from pathlib import Path
from schema import SceneStoryboardContract
import time

COMFY_URL = "http://127.0.0.1:8188"


def queue_comfy_prompt(workflow: dict):
    req = urllib.request.Request(
        f"{COMFY_URL}/prompt",
        data=json.dumps({"prompt": workflow}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def wait_and_save_output(prompt_id: str, dest_path: Path, timeout: int = 180):
    start = time.time()
    while time.time() - start < timeout:
        with urllib.request.urlopen(f"{COMFY_URL}/history/{prompt_id}") as resp:
            history = json.loads(resp.read().decode("utf-8"))
        if prompt_id in history:
            outputs = history[prompt_id].get("outputs", {})
            for node_out in outputs.values():
                if "images" in node_out:
                    img_info = node_out["images"][0]
                    subfolder = img_info.get("subfolder", "")
                    filename = img_info["filename"]
                    src_file = Path("/opt/ComfyUI/output") / subfolder / filename
                    dest_path.write_bytes(src_file.read_bytes())
                    return True
        time.sleep(1.5)
    raise TimeoutError(f"Timeout aguardando renderização {prompt_id} no ComfyUI")
 
def build_sdxl_controlnet_workflow(shot: dict, depth_filename: str, output_prefix: str) -> dict:
    payload = shot["comfyui_payload"]
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": payload["positive_prompt"], "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": payload["negative_prompt"], "clip": ["1", 1]}},
        "4": {"class_type": "ControlNetLoader", "inputs": {"control_net_name": "controlnet-depth-sdxl-1.0.fp16.safetensors"}},
        "5": {"class_type": "LoadImage", "inputs": {"image": depth_filename}},
        "6": {
            "class_type": "ControlNetApplyAdvanced",
            "inputs": {
                "positive": ["2", 0],
                "negative": ["3", 0],
                "control_net": ["4", 0],
                "image": ["5", 0],
                "strength": payload["controlnet_depth_weight"],
                "start_percent": 0.0,
                "end_percent": 0.85,
            },
        },
        "7": {"class_type": "EmptyLatentImage", "inputs": {"width": 1344, "height": 768, "batch_size": 1}},
        "8": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["1", 0],
                "positive": ["6", 0],
                "negative": ["6", 1],
                "latent_image": ["7", 0],
                "seed": payload["seed"],
                "steps": 28,
                "cfg": 6.5,
                "sampler_name": "dpmpp_2m_sde",
                "scheduler": "karras",
                "denoise": 1.0,
            },
        },
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["1", 2]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": output_prefix}},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--film", required=True, type=Path)
    parser.add_argument("--scene", required=True, type=str)
    args = parser.parse_args()

    contract_path = args.film / "storyboard" / "shots" / f"scene-{args.scene}.json"
    if not contract_path.exists():
        raise FileNotFoundError(f"Contrato não encontrado: {contract_path}")

    # 1. Validação estrita do contrato
    raw_data = json.loads(contract_path.read_text(encoding="utf-8"))
    contract = SceneStoryboardContract.model_validate(raw_data)

    renders_dir = args.film / "storyboard" / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    # 2. Gera Depth Maps estáticos no Blender Headless
    subprocess.run(
        ["blender", "-b", "-P", "/workspace/src/blender_blocking.py", "--", str(contract_path), str(renders_dir)],
        check=True,
    )

    # 3. Envia cada shot para a fila do ComfyUI
    for shot in contract.shots:
        depth_file = renders_dir / f"scene-{contract.scene_number}-{shot.shot_id}-depth.png"
        # Copia depth map para o input do ComfyUI
        comfy_input = Path("/opt/ComfyUI/input") / depth_file.name
        comfy_input.write_bytes(depth_file.read_bytes())

        wf = build_sdxl_controlnet_workflow(
            shot.model_dump(),
            depth_filename=depth_file.name,
            output_prefix=f"scene-{contract.scene_number}-{shot.shot_id}",
        )
        res = queue_comfy_prompt(wf)
        art_file = renders_dir / f"scene-{contract.scene_number}-{shot.shot_id}-art.png"
        wait_and_save_output(res["prompt_id"], art_file)
        print(f"[OK] Arte salva em {art_file.name}")

        print(f"[OK] Shot {shot.shot_id} enfileirado no ComfyUI (prompt_id={res.get('prompt_id')})")


if __name__ == "__main__":
    main()
