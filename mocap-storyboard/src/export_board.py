import html
import json
from pathlib import Path
from board_index import build_storyboard_index

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Mocap Storyboard — Visualizador</title>
<style>
  :root {{ --bg: #121214; --card: #1c1c21; --border: #2e2e36; --text: #e4e4e7; --muted: #a1a1aa; --accent: #3b82f6; --warn: #f59e0b; --ok: #10b981; }}
  body {{ font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 24px; }}
  header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border); padding-bottom: 16px; margin-bottom: 24px; }}
  button {{ background: var(--accent); color: white; border: none; padding: 8px 14px; border-radius: 6px; cursor: pointer; font-weight: 600; }}
  button:hover {{ opacity: 0.9; }}
  .scene {{ margin-bottom: 40px; }}
  .scene-header {{ display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }}
  .badge {{ font-size: 12px; padding: 3px 8px; border-radius: 4px; font-weight: 700; }}
  .SYNCED {{ background: rgba(16,185,129,0.15); color: var(--ok); }}
  .OUTDATED_SCRIPT {{ background: rgba(245,158,11,0.15); color: var(--warn); }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 20px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 8px; overflow: hidden; display: flex; flex-direction: column; }}
  .frame-box {{ position: relative; aspect-ratio: 16/9; background: #09090b; display: flex; align-items: center; justify-content: center; }}
  .frame-box img {{ width: 100%; height: 100%; object-fit: cover; }}
  .shot-tag {{ position: absolute; top: 8px; left: 8px; background: rgba(0,0,0,0.75); padding: 3px 8px; border-radius: 4px; font-size: 12px; font-family: monospace; }}
  .meta {{ padding: 12px; font-size: 13px; color: var(--muted); border-bottom: 1px solid var(--border); }}
  .dialogue {{ padding: 12px; display: flex; flex-direction: column; gap: 8px; }}
  .bubble {{ background: #27272f; padding: 8px 10px; border-radius: 6px; font-size: 13px; border-left: 3px solid var(--accent); }}
  .speaker {{ font-weight: 700; font-size: 11px; text-transform: uppercase; color: var(--muted); display: block; margin-bottom: 2px; }}
</style>
</head>
<body>
<header>
  <div>
    <h1 style="margin:0;font-size:20px;">Mocap Studio — Storyboard</h1>
    <span style="color:var(--muted);font-size:13px;">Gerado em {generated_at}</span>
  </div>
  <button onclick="toggleLayer()">Alternar Camada: <span id="mode-label">Arte IA</span></button>
</header>
{body_html}
<script>
  let showDepth = false;
  function toggleLayer() {{
    showDepth = !showDepth;
    document.getElementById('mode-label').textContent = showDepth ? 'Blocagem Blender (Depth)' : 'Arte IA';
    document.querySelectorAll('img[data-art]').forEach(img => {{
      const target = showDepth ? img.dataset.depth : img.dataset.art;
      if (target) img.src = target;
    }});
  }}
</script>
</body>
</html>
"""

def export_html_board(film_root: Path) -> Path:
    index = build_storyboard_index(film_root)
    sections = []

    for scene in index["scenes"]:
        cards = []
        for sh in scene["shots"]:
            art_src = f"../{sh['art_path']}" if sh["art_path"] else ""
            depth_src = f"../{sh['depth_path']}" if sh["depth_path"] else ""
            initial_src = art_src or depth_src

            img_tag = (
                f'<img src="{html.escape(initial_src)}" data-art="{html.escape(art_src)}" data-depth="{html.escape(depth_src)}">'
                if initial_src
                else '<span style="color:#52525b;font-size:13px;">Aguardando renderização</span>'
            )

            cam = sh.get("camera") or {}
            cam_info = f"{sh.get('framing', '')} • {cam.get('lens_mm', 35)}mm • {cam.get('angle', '')} ({cam.get('movement', 'STATIC')})"

            bubbles = []
            for d in sh.get("dialogue", []):
                spk = html.escape(d.get("speaker_id") or d.get("type", "NARRADOR"))
                txt = html.escape(d.get("text", ""))
                bubbles.append(f'<div class="bubble"><span class="speaker">{spk}</span>{txt}</div>')

            cards.append(f"""
            <div class="card">
              <div class="frame-box">
                <span class="shot-tag">{html.escape(sh['shot_id'])}</span>
                {img_tag}
              </div>
              <div class="meta">{html.escape(cam_info)}</div>
              <div class="dialogue">{''.join(bubbles) or '<span style="color:#52525b;font-size:12px;">Sem diálogos</span>'}</div>
            </div>""")

        sections.append(f"""
        <section class="scene">
          <div class="scene-header">
            <h2 style="margin:0;font-size:16px;">Cena {html.escape(scene['scene_number'])} — {html.escape(scene['heading'])}</h2>
            <span class="badge {scene['sync_status']}">{scene['sync_status']}</span>
          </div>
          <div class="grid">{''.join(cards)}</div>
        </section>""")

    out_html = film_root / "storyboard" / "board.html"
    out_html.write_text(
        HTML_TEMPLATE.format(generated_at=index["generated_at"], body_html="\n".join(sections)),
        encoding="utf-8",
    )
    return out_html

if __name__ == "__main__":
    import sys
    root = Path(sys.argv[1])
    out = export_html_board(root)
    print(f"[OK] Visualizador gerado em: {out}")
