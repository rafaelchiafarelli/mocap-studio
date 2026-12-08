#!/bin/sh
# rig-danca, every step in order, from the repository root:
#   sh human-model/investigations/rig-danca/monta.sh BODY.blend OUT_DIR [CAPTURE.npz] [PIECE] [COLOUR_GLOB] [NORMAL_GLOB]
# BODY.blend: an MPFB body with object `Human` and no rig (pose-capture's rig_body.py adds the metarig), or one already rigged
# (HM_rig, HM_body: give it as OUT_DIR/00_corpo_com_rig.blend and it is used as is).
# CAPTURE.npz defaults to pose-capture's levelled two-camera take with foot contacts (gain 1); pass one from
# amplify_capture.py to rescue a take. PIECE: an MPFB garment in SundressBundle/MH (default Sun_Dress_Short, Rafael 2026-11-15),
# its texture globs in Textures/. Each step writes a numbered file (and its abrir_*.bat) into OUT_DIR.
set -e
H=human-model
HERE=$H/investigations/rig-danca
PC=$H/investigations/pose-capture
G=/mnt/g/mocap-studio-downloads
BODY=$1
R=$2
CAP=${3:-$G/review/2026-11-14/pose_capture/15_chao_e_contatos/contatos.npz}
PIECE=${4:-Sun_Dress_Short}
COLOUR=${5:-SundressB_LQ_SunDress_Short_BaseColor*}
NORMAL=${6:-SundressB_LQ_SunDress_Short_NormalMap*}
SD=$G/clothing/SundressBundle
mkdir -p "$R/00_verificacao_rig"
[ -d "$SD/MH/$PIECE" ] || (cd "$G/clothing" && unzip -q SundressBundle.zip)

[ -f "$R/00_corpo_com_rig.blend" ] || python3 $H/blender_run.py --blend "$BODY" $PC/rig_body.py "$R/00_corpo_com_rig.blend" "$R/00_verificacao_rig"
python3 $H/blender_run.py --blend "$R/00_corpo_com_rig.blend" $HERE/rig_controls.py "$R/01_rig_controles.blend" "$R/01_rig_controles.json"
python3 $H/blender_run.py --blend "$R/01_rig_controles.blend" $HERE/drive_controls.py "$CAP" "$R/02_movimento_controles.blend" "$R/02_movimento_controles.json"
python3 $H/blender_run.py --blend "$R/02_movimento_controles.blend" $HERE/breast_spring.py "$R/03_seios_mola.blend" "$R/03_seios_mola.json" $HERE/seios.json
python3 $H/blender_run.py --blend "$R/03_seios_mola.blend" $HERE/dress_dance.py "$SD/MH/$PIECE" "$SD/Textures" "$R/04_vestido_repouso.blend" "$R/04_vestido_repouso.json" --peca "$PIECE" --cor "$COLOUR" --normal "$NORMAL" --sem-simular
python3 $H/blender_run.py --blend "$R/03_seios_mola.blend" $HERE/dress_dance.py "$SD/MH/$PIECE" "$SD/Textures" "$R/04_vestido_danca.blend" "$R/04_vestido_danca.json" --peca "$PIECE" --cor "$COLOUR" --normal "$NORMAL"
python3 $H/blender_run.py --blend "$R/04_vestido_danca.blend" $PC/stage_video.py "$R/x" "$R/05_cenario_danca.blend" --no-frames
for f in "$R"/*.blend; do
    n=$(basename "$f" .blend)
    printf '@echo off\r\nstart "" "G:\\mocap-studio-downloads\\apps\\blender\\5.2.2\\blender-5.2.2-windows-x64\\blender.exe" "%%~dp0%s.blend"\r\n' "$n" > "$R/abrir_$n.bat"
done
