import json
from datetime import datetime, timezone
from pathlib import Path

def build_storyboard_index(film_root: Path) -> dict:
    bible_index_path = film_root / "bible" / "scene-index.json"
    shots_dir = film_root / "storyboard" / "shots"
    renders_dir = film_root / "storyboard" / "renders"

    bible_scenes = {}
    if bible_index_path.exists():
        raw_bible = json.loads(bible_index_path.read_text(encoding="utf-8"))
        # Suporta lista ou dicionario indexado por numero de cena
        scenes_iter = raw_bible.get("scenes", raw_bible) if isinstance(raw_bible, dict) else raw_bible
        if isinstance(scenes_iter, list):
            for s in scenes_iter:
                num = str(s.get("scene_number") or s.get("number"))
                bible_scenes[num] = s
        elif isinstance(scenes_iter, dict):
            bible_scenes = {str(k): v for k, v in scenes_iter.items()}

    summary_scenes = []
    for shot_file in sorted(shots_dir.glob("scene-*.json")):
        data = json.loads(shot_file.read_text(encoding="utf-8"))
        scene_num = str(data["scene_number"])
        compiled_sha = data.get("script_sha256", "")

        bible_meta = bible_scenes.get(scene_num, {})
        current_sha = bible_meta.get("sha256") or bible_meta.get("script_sha256", compiled_sha)

        if not bible_meta:
            sync_status = "UNLINKED_SCENE"
        elif compiled_sha != current_sha:
            sync_status = "OUTDATED_SCRIPT"
        else:
            sync_status = "SYNCED"

        shots_status = []
        for sh in data.get("shots", []):
            sid = sh["shot_id"]
            depth_rel = f"storyboard/renders/scene-{scene_num}-{sid}-depth.png"
            art_rel = f"storyboard/renders/scene-{scene_num}-{sid}-art.png"
            has_depth = (film_root / depth_rel).exists()
            has_art = (film_root / art_rel).exists()

            shots_status.append({
                "shot_id": sid,
                "framing": sh.get("framing"),
                "camera": sh.get("camera"),
                "has_depth": has_depth,
                "has_art": has_art,
                "depth_path": depth_rel if has_depth else None,
                "art_path": art_rel if has_art else None,
                "dialogue": sh.get("comic_panel", {}).get("dialogue", []),
            })

        summary_scenes.append({
            "scene_number": scene_num,
            "heading": bible_meta.get("heading", f"CENA {scene_num}"),
            "sync_status": sync_status,
            "script_sha256": compiled_sha,
            "total_shots": len(shots_status),
            "rendered_art_count": sum(1 for s in shots_status if s["has_art"]),
            "shots": shots_status,
        })

    index_payload = {
        "contract": "mocap-storyboard-index/v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scenes": summary_scenes,
    }

    out_path = film_root / "storyboard" / "index.json"
    out_path.write_text(json.dumps(index_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return index_payload

if __name__ == "__main__":
    import sys
    root = Path(sys.argv[1])
    build_storyboard_index(root)
    print(f"[OK] Índice atualizado em {root / 'storyboard' / 'index.json'}")
