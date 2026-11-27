#!/bin/sh
# rig-danca, every step in order, from the repository root:
#   sh human-model/investigations/rig-danca/monta.sh BODY.blend OUT_DIR [PIECE] [COLOUR_GLOB] [NORMAL_GLOB] [CAPTURE.npz]
# BODY.blend: an MPFB body with object `Human` and no rig (pose-capture's rig_body.py adds the metarig), or one already rigged
# (HM_rig, HM_body: give it as OUT_DIR/00_corpo_com_rig.blend and it is used as is).
# PIECE: an MPFB garment in SundressBundle/MH (default Sun_Dress_Short, Rafael 2026-11-15), its texture globs in Textures/.
# CAPTURE.npz defaults to pose-capture's levelled two-camera take with foot contacts (gain 1); pass one from
# amplify_capture.py to rescue a take. Each step writes a numbered file (and its abrir_*.bat) into OUT_DIR.
set -e
H=human-model
HERE=$H/investigations/rig-danca
PC=$H/investigations/pose-capture
G=/mnt/g/mocap-studio-downloads
BODY=$1
R=$2
PIECE=${3:-Sun_Dress_Short}
COLOUR=${4:-SundressB_LQ_SunDress_Short_BaseColor*}
NORMAL=${5:-SundressB_LQ_SunDress_Short_NormalMap*}
CAP=${6:-$G/review/2026-11-14/pose_capture/15_chao_e_contatos/contatos.npz}
SD=$G/clothing/SundressBundle
WAVE_BREAST=$(python3 -c "import json;print(json.load(open('$HERE/seios.json',encoding='utf-8'))['ganho_ondas_seio'])")
mkdir -p "$R/00_verificacao_rig" "$R/05_ondas"
[ -d "$SD/MH/$PIECE" ] || (cd "$G/clothing" && unzip -q SundressBundle.zip)

[ -f "$R/00_corpo_com_rig.blend" ] || python3 $H/blender_run.py --blend "$BODY" $PC/rig_body.py "$R/00_corpo_com_rig.blend" "$R/00_verificacao_rig"
python3 $H/blender_run.py --blend "$R/00_corpo_com_rig.blend" $HERE/rig_controls.py "$R/01_rig_controles.blend" "$R/01_rig_controles.json"
python3 $H/blender_run.py --blend "$R/01_rig_controles.blend" $HERE/drive_controls.py "$CAP" "$R/02_movimento_controles.blend" "$R/02_movimento_controles.json"
python3 $H/blender_run.py --blend "$R/02_movimento_controles.blend" $PC/hand_pendulum.py "$R/03_maos_pendulo.blend" "$R/03_maos_pendulo.json" $PC/maos.json
python3 $H/blender_run.py --blend "$R/03_maos_pendulo.blend" $HERE/breast_spring.py "$R/04_seios_mola.blend" "$R/04_seios_mola.json" $HERE/seios.json
python3 $H/blender_run.py --blend "$R/04_seios_mola.blend" $H/blender/skin_dump.py "$R/05_ondas/pele.npz"
$H/hm.sh python $H/tools/skin_waves.py "$R/05_ondas/pele.npz" "$R/05_ondas/ondas.npz" breast.gain=$WAVE_BREAST impact.ref_speed=0.37
python3 $H/blender_run.py --blend "$R/04_seios_mola.blend" $H/blender/wave_bake.py "$R/05_ondas/ondas.npz" "$R/05_ondas_pele.blend"
python3 $H/blender_run.py --blend "$R/05_ondas_pele.blend" $HERE/dress_dance.py "$SD/MH/$PIECE" "$SD/Textures" "$R/06_vestido_repouso.blend" "$R/06_vestido_repouso.json" --peca "$PIECE" --cor "$COLOUR" --normal "$NORMAL" --sem-simular
python3 $H/blender_run.py --blend "$R/05_ondas_pele.blend" $HERE/dress_dance.py "$SD/MH/$PIECE" "$SD/Textures" "$R/06_vestido_danca.blend" "$R/06_vestido_danca.json" --peca "$PIECE" --cor "$COLOUR" --normal "$NORMAL"
python3 $H/blender_run.py --blend "$R/06_vestido_danca.blend" $PC/stage_video.py "$R/x" "$R/07_cenario_danca.blend" --no-frames
for f in "$R"/*.blend; do
    n=$(basename "$f" .blend)
    printf '@echo off\r\nstart "" "G:\\mocap-studio-downloads\\apps\\blender\\5.2.2\\blender-5.2.2-windows-x64\\blender.exe" "%%~dp0%s.blend"\r\n' "$n" > "$R/abrir_$n.bat"
done
