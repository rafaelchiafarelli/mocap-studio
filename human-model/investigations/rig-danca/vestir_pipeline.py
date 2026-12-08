"""Dress a character in one go (Rafael 2026-11-30: "quero tornar esse trabalho que nós fizemos um script"): every step
that took Cibele's jacket + shorts (+ hood) from the pattern to the walk, in order, from one config file, ending in
the review .blend, images and two phone videos (front, back).

    python3 vestir_pipeline.py CONFIG.json [--desde PASSO] [--ate PASSO] [--refaz]

Steps (each writes its own folder under the config's "saida", nothing is overwritten unless --refaz; a step whose
output exists is skipped, so a run can be resumed):
  t_casaco   Blender  vestir_t_exportar.py      the jacket's pieces rolled round the T-posed body + the body's timeline
  a1_casaco  python   vestir_ajuste_inicio.py   back raised to the front's hem, sleeves' ends in the hand's shape
  a_casaco   python   vestir_capuz_inicio.py    the hood rolled round the head, crown basted (only if the pattern has one)
             python   vestir_boca_planejar.py   pins sliding the sleeves' ends to the wrists
  t_shorts   Blender  vestir_t_exportar.py --roupa shorts
  a_shorts   python   vestir_shorts_inicio.py   legs and hips wrapped row by row, crotch relaxed
  entrada    python   vestir_juntar.py          one solver garment, jacket outside the shorts
             python   vestir_capuz_pendurar.py  the hood thrown back over the head to hang (config "capuz": "pendurado")
  saida      solver   vestir_zozo_rodar.py      ZOZO on Windows (rodar_vestir.bat)
  blend      Blender  vestir_importar.py        TAG.blend + images
  video      Blender  video_revisao.py + ffmpeg TAG_frente.mp4, TAG_costas.mp4

Config (JSON; paths in WSL form; see vestir_pipeline_cibele.json):
  nome, corpo (.blend with the walk), molde (made-to-measure .json), saida, tag,
  movimento   flags given to both exports (same body motion: thumbs, legs apart, sewing seconds),
  casaco / shorts   {"exportar": [...], "ajuste"/"inicio": [...], ...}   (leave a garment out to skip it),
  capuz       "fora" | "vestido" | "pendurado",
  juntar, solver   flags.
"""
import glob, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.expanduser("~/apps/blender-5.2.2-opensew/blender")
PY = os.path.expanduser("~/apps/garmentcode/venv/bin/python")      # numpy, scipy, igl, trimesh
STEPS = ["t_casaco", "a1_casaco", "a_casaco", "t_shorts", "a_shorts", "entrada", "saida", "blend", "video"]

argv = sys.argv[1:]
cfg = json.load(open(argv[0]))
opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
first, last = STEPS.index(opt("--desde", STEPS[0])), STEPS.index(opt("--ate", STEPS[-1]))
REDO = "--refaz" in argv
N, OUT, TAG = cfg["nome"], cfg["saida"], cfg["tag"]
os.makedirs(OUT, exist_ok=True)
log = []


def win(p):
    """/mnt/g/x/y -> G:\\x\\y"""
    assert p.startswith("/mnt/"), p
    return p[5].upper() + ":\\" + p[7:].replace("/", "\\")


def run(cmd, step):
    t0 = time.time()
    print(">>", step, " ".join(cmd)[:300], flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    tail = (r.stdout + r.stderr).strip().splitlines()[-25:]
    log.append({"passo": step, "comando": cmd, "segundos": round(time.time() - t0, 1), "codigo": r.returncode, "fim": tail})
    json.dump(log, open(os.path.join(OUT, "pipeline_registro.json"), "w"), indent=1, ensure_ascii=False)
    if r.returncode != 0 or (step.startswith("blender") and "RESULT" not in r.stdout and "FRAMES" not in r.stdout
                             and "Error" in r.stdout + r.stderr):
        print("\n".join(tail))
        sys.exit("passo %s falhou" % step)
    return r.stdout


def want(step, path):
    i = STEPS.index(step)
    if i < first or i > last:
        return False
    if os.path.exists(path) and not REDO:
        print("-- %s: ja existe, pulado" % step)
        return False
    if os.path.isdir(path) and REDO:
        shutil.rmtree(path)
    return True


def blender(script, args, blend=None):
    cmd = [BLENDER, "-b"] + ([blend] if blend else []) + ["--python", os.path.join(HERE, script), "--"] + args
    return run(cmd, "blender " + script)


def py(script, args):
    return run([PY, os.path.join(HERE, script)] + args, script)


mov = cfg.get("movimento", [])
hood = cfg.get("capuz", "fora")
jacket, shorts = "casaco" in cfg, "shorts" in cfg
d = lambda n: os.path.join(OUT, n)

if jacket:
    c = cfg["casaco"]
    if want("t_casaco", d("t_casaco")):
        blender("vestir_t_exportar.py", [d("t_casaco"), N, cfg["corpo"], cfg["molde"], "--iter", "0"] + mov
                + c.get("exportar", []) + (["--sem-capuz"] if hood == "fora" else []))
    if want("a1_casaco", d("a1_casaco")):
        py("vestir_ajuste_inicio.py", [d("t_casaco"), d("a1_casaco"), "--nome", N] + c.get("ajuste", []))
    if want("a_casaco", d("a_casaco")):
        if hood != "fora":
            py("vestir_capuz_inicio.py", [d("a1_casaco"), d("a_casaco"), "--nome", N] + c.get("capuz", []))
        else:
            shutil.copytree(d("a1_casaco"), d("a_casaco"))
        py("vestir_boca_planejar.py", [d("a_casaco"), "--nome", N] + c.get("boca", []))
if shorts:
    s = cfg["shorts"]
    if want("t_shorts", d("t_shorts")):
        blender("vestir_t_exportar.py", [d("t_shorts"), N, cfg["corpo"], cfg["molde"], "--roupa", "shorts", "--iter", "0"]
                + mov + s.get("exportar", []))
    if want("a_shorts", d("a_shorts")):
        py("vestir_shorts_inicio.py", [d("t_shorts"), d("a_shorts"), "--nome", N] + s.get("inicio", []))

GAR = "conjunto" if jacket and shorts else ("casaco" if jacket else "shorts")
if want("entrada", d("entrada")):
    if jacket and shorts:
        py("vestir_juntar.py", [N, d("a_casaco"), "casaco", d("a_shorts"), "shorts", d("entrada")] + cfg.get("juntar", []))
    else:
        shutil.copytree(d("a_casaco") if jacket else d("a_shorts"), d("entrada"))
    if hood == "pendurado":
        py("vestir_capuz_pendurar.py", [d("entrada"), N, GAR] + cfg["casaco"].get("pendurar", []))

if want("saida", os.path.join(d("saida"), TAG + ".npz")):
    shutil.copy(os.path.join(HERE, "vestir_zozo_rodar.py"), OUT)
    bat = os.path.join(OUT, "rodar_vestir.bat")
    open(bat, "w", newline="\r\n").write(
        '@echo off\nrem Veste a roupa no corpo no solver do ZOZO, sem Blender (gerado por vestir_pipeline.py)\n'
        'set "DIST=G:\\mocap-studio-downloads\\apps\\zozo\\solver-2026-11-25-15-15"\n'
        'set "PATH=%DIST%\\python;%DIST%\\python\\Scripts;%DIST%\\bin;%DIST%\\mingit\\cmd;%PATH%"\n'
        'set "PYTHONPATH=%DIST%;%PYTHONPATH%"\ncd /d "%~dp0"\n'
        '"%DIST%\\python\\python.exe" "%~dp0vestir_zozo_rodar.py" "%~dp0entrada" "%~dp0saida" %*\n')
    out = run(["cmd.exe", "/c", win(bat), N, GAR] + cfg.get("solver", []) + ["--tag", TAG], "solver")
    res = [l for l in out.splitlines() if l.startswith("RESULT")]
    print(res[-1][:600] if res else out[-2000:])

blend = os.path.join(OUT, TAG + ".blend")
if want("blend", blend):
    blender("vestir_importar.py", [d("entrada"), d("saida"), TAG, N, GAR, blend, "--png", d("imagens")])
    open(os.path.join(OUT, "abrir_%s.bat" % TAG), "w", newline="\r\n").write(
        '@echo off\nrem Blender de teste (MPFB + opensew + ZOZO).\nstart "" "G:\\mocap-studio-downloads\\apps\\blender\\'
        '5.2.2-opensew\\blender-5.2.2-windows-x64\\blender.exe" "%%~dp0%s.blend"\n' % TAG)

if want("video", os.path.join(OUT, TAG + "_costas.mp4")):
    pre = os.path.join(OUT, "video_" + TAG)
    blender("video_revisao.py", [os.path.join(d("entrada"), N + "_corpo.npz"), pre], blend=blend)
    for view in ("frente", "costas"):
        run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", "%s_%s_quadros/q_%%04d.png" % (pre, view),
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", os.path.join(OUT, "%s_%s.mp4" % (TAG, view))], "ffmpeg " + view)
print("PRONTO", OUT)
