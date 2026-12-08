# O modelo humano — onde estamos (poda de 07/12/2026)

Em 07/12/2026 o Rafael pediu uma poda: tirar o que deu errado e manter só o que vai
para a frente. A decisão que guia o próximo passo: **molas e amortecedores em ossos
no corpo MPFB inteiro**. O plano está em
[initiatives/corpo-molas](../../initiatives/corpo-molas/corpo-molas.md).

## O que ficou

| Peça | Onde | Para quê |
|---|---|---|
| Captura com duas câmeras | `investigations/pose-capture/` | Dois vídeos de celular → 3D em metros, chão nivelado, contatos dos pés |
| Rig no corpo MPFB | `investigations/pose-capture/rig_body.py` | Coloca o metarig `rigify.human` do MPFB no corpo, sem refazer o corpo |
| Controles com limites | `investigations/rig-danca/rig_controls.py` | Rigify gerado do MPFB; IK; joelho e cotovelo dobram para um lado só; tórax limitado |
| Movimento nos controles | `investigations/rig-danca/drive_controls.py` | Captura → controles, pés presos no chão, mãos fora do corpo (`hand_contact.py`) |
| Molas do seio | `investigations/rig-danca/breast_spring.py` | Mola amortecida movida pela aceleração do tórax (a semente do corpo todo em molas) |
| Pose a pose | `investigations/rig-danca/pose_to_pose.py` | Só as poses-chave de cada controle |
| Caminhada CMU | `investigations/rig-danca/caminhada_cmu.py` | Uma caminhada capturada limpa, para julgar o rig sem o ruído do MediaPipe |
| Fita métrica | `hm_editor/tape.py`, `investigations/rig-danca/medir_*.py` | Medidas de costura de um corpo MPFB |
| Rosto | `blender/face_*.py`, `blender/lip_contact*.py` | Faders da boca e contato dos lábios (iniciativa `animation-face`, fora da poda) |
| Roupas | `investigations/rig-danca/` (`dress_dance.py`, `opensew_*`, `molde_*`, `costura_*`, `vestir_*`, `garmentcode_*`), [opensew2/](opensew2/) | Vestido em cloth, opensew, moldes ARADEFE sob medida, ZOZO, GarmentCode, ficha do shorts (voltou no mesmo dia: não fica estacionado) |
| A matemática da captura | [transformações/](transformações/LEIA.txt) | Cada etapa da captura, em português |

Para rodar tudo, da raiz do repositório:
`sh human-model/investigations/rig-danca/monta.sh CORPO.blend PASTA_DE_SAIDA`.

## O que saiu (e onde está)

Tudo o que saiu está na tag git **`arquivo/modelo-humano-2026-12-07`**, e nenhum
arquivo de revisão em `G:\mocap-studio-downloads\review\` foi tocado:

- o corpo anatômico em camadas (ossos de tomografia, músculos sólidos, gordura em %, seio-balão), o `hmcore` e o construtor por receita;
- o tecido tetraédrico e a roupa dentro do solver (tet_v1 a tet_v11i);
- as ondas de pele, as mãos e os braços pêndulo (as molas substituem tudo; as mãos serão controladas, nunca moles);
- o editor "Human" (a cópia instalada no Blender portátil continua funcionando).

As branches locais apagadas na poda estão todas dentro de `body-type-selection-backup`
(no GitHub), de `rig-danca` ou da tag.
