# Fluxo do opensew-2 (side-car de `02_fluxo_opensew2.drawio`)

Baseado na documentação do opensew-2 (`README.md`, `clothing_design/README.md`, `docs/clothing_design.html`) e conferido
no código em `86b4322` + patches `0001`/`0002`. As raias seguem os seis passos do "Workflow" da documentação, mais uma raia
com a nossa ligação (`human-model/investigations/rig-danca/`).

## Avatar

- **`cd.import_character`** traz a Nora ou o Theo: braços a 60°, pés no chão, rig com nomes Mixamo.
- **`cd.set_avatar`** usa o corpo ativo (o nosso caso). `auto_avatar` escolhe a malha e `auto_facing` acha a frente pelos
  ossos `toe`.
- **`avatar.measure`** descreve o corpo como uma pilha de 96 cortes horizontais (`NBINS`), cada um com 16 setores (`NSEC`):
  - um centro e um raio por setor, então o tronco é uma elipse e não um círculo;
  - `sample_body` amostra a pele a cada ~7 mm (`SPACING`) e marca o grupo dominante de cada amostra;
  - `build_profile` monta os cortes sem os grupos de `EXCLUDE_TORSO`;
  - os ossos semeiam os pontos de referência (`bone_table`, `_find_bone`), e `limb_profile` mede o raio de cada membro em
    10 faixas;
  - `neck_girth` acha o anel mais estreito "quase completo" acima da base do pescoço.
- **`avatar.figure`** decide homem ou mulher pelas proporções (peito/quadril, cintura/quadril, ombro/quadril). A Nora dá
  −1,9 e o Theo +2,2.
- **`sim.ensure_collider`** coloca o corpo em `CD_Colliders` com um modificador Collision (por fora 2 mm, por dentro 20 mm,
  atrito 60).

⚠ Homem MPFB: pescoço 45–47 cm (ver `01_armaduras_de_para.md`).

## Molde

- **`cd.add_garment`** (ou `cd.add_outfit`, várias peças em camadas) chama `library.PRESETS[preset]`, uma função
  `preset_*` por peça.
- **Os moldes são resolvidos, não chutados:**
  - `_draft_top` e `_bodice` desenham frente e costas;
  - o decote é resolvido para 1,12× o pescoço medido e a cava para 1,3× o bíceps;
  - `_sleeve` desenha a manga, e `_solve` (bissecção) ajusta a altura da cabeça da manga até o comprimento dela igualar o
    da cava;
  - o `FIGURE` aplica as regras de corte de homem e de mulher.
- **`patterns.create_panel`** cria cada peça como uma grade de quadriláteros recortada no contorno, no plano XZ ao lado do
  corpo. Cada trecho do contorno tem nome (`side_L`, `arm_L`, `cap_front` …).
- **As costuras** são pares de trechos em `scene.cd.seams`. Na camiseta são 10: laterais, ombros, as duas cabeças de manga
  com a cava (frente e costas) e o fechamento de baixo de cada manga.

## Montagem

- **`build.sync_garment`** monta uma única malha 3D com todas as peças:
  - `piece_transform` enrola cada peça no corpo. No tronco usa o comprimento de arco em cada altura (`ArcMap`). Num membro
    usa o eixo e o raio (`LimbChain`).
  - `build.under_bvh` com `avatar.push_out` afasta cada vértice da pele (ou da camada de baixo) pela folga da peça
    (`ease`).
  - Cada costura vira arestas soltas entre os vértices pareados (`_chain_bmverts`). No Blender, aresta solta numa malha de
    tecido com `use_sewing_springs` é **mola de costura**.
  - Ordem dos modificadores: Armature, Cloth, Subdivision, Solidify. O tecido resolve na malha grossa ("cage").
- **`sim.setup_cloth`** liga o Cloth com o tecido escolhido, e `sim.setup_layers` define quem colide com quem: cada camada
  vê o corpo e as camadas de baixo, nunca as de cima.

## Costura (`cd.sew`)

1. `setup_cloth`, `kick_solver` e `pin_shoulders`. O pino prende a gola enquanto as costuras fecham, e aos 60% solta a
   frente.
2. **Costura (stitch):** `stitch_frames` quadros com gravidade 0,15. As molas puxam as bordas pareadas uma para a outra.
3. **`close_seams`:**
   - `bake_shape` congela a forma;
   - `weld_seams` funde os pares que ficaram a menos de 4,5 cm (`weld_dist`);
   - vértices fundidos que caíram dentro da pele são empurrados para fora;
   - um Cloth novo, agora com o *Take In* (`shrink`), entra no lugar.
4. `unpin_shoulders` e gravidade normal.
5. **Assentar (settle):** `settle_frames` quadros (50).
6. `cd.relax` é opcional: amolece a dobra, aperta um pouco e reassenta. Só vale para a peça mais externa.

⚠ **Sew Force 0 (ilimitada) → a manga atravessa o braço. Corrigido pelo patch `0002`.**
- **Mecanismo:** a manga nasce enrolada no braço e a cava fica no tronco. Uma mola de costura é um segmento reto. Antes da
  costura, 10 de 17 (frente) e 9 de 16 (costas) molas da cabeça da manga da Nora **já cruzam o corpo**, assim como 20 de 50
  molas de ombro e lateral. Sem limite de força, elas arrastam o tecido através do braço mais rápido do que a colisão
  empurra de volta. Depois que o vértice passa dos 20 mm de "dentro" do corpo, a colisão o empurra para o lado errado e ele
  fica preso.
- **Prova:**
  - acontece igual na Nora **sem** o patch `0001`;
  - inverter a orientação das costuras não muda nada, porque a escolha automática dá a mesma do código;
  - não há commits do opensew depois de `86b4322`.
- **Correção (`sim.sew_force_for`, `sim.stitch_frames_for`):** com Sew Force em 0, uma peça **com manga** costura com força
  15 por pelo menos 50 quadros. Sem manga, continua ilimitada: limitada, o vestido escorrega 8 cm, como o README do opensew
  já avisa.
- **Medido nos primeiros 10 cm do braço** (pontos sem manga / raios com tecido dentro da pele):

  | Corpo | Padrão do opensew | Com `0002` |
  |---|---|---|
  | Nora, camiseta | 5/10, 14 | 0/10, 0 |
  | MPFB mulher, camiseta | 6/10, 21 | 0/10, 0 |
  | MPFB mulher, jaqueta | 6/10, 11 | 0/10, 0 |
  | Theo, camiseta | 3/10, 23 | 1/10, 6 |

- **Faixa de força:** ilimitada falha, 40 começa a falhar, e 15–25 com 50 quadros fecham todas as costuras sem atravessar.
  Abaixo de ~10 as costuras de ombro ficam abertas.

⚠ **A gola sobe 4–8 cm pelo pescoço durante a costura** (mulheres). É o "tops ride up during the stitch" que o próprio
opensew lista. Não corrigido.

⚠ **Homem MPFB (rig default): o braço esquerdo ainda fura a manga**, com o tecido 22–34 mm dentro da pele a 7,5 cm do
ombro. Nenhum par força/quadros testado (8–15 de força, 50–100 quadros) resolve. O direito fica bom. `run_test.sh --drape`
falha nesse caso. Aberto.

## Acabamento (`cd.finalize`)

- `bake_shape` e `weld_seams`.
- `add_subdivision` e `close_stray_holes`.
- `add_thickness`: Solidify de 1,5 mm, sem *even offset* (que estoura em dobras fechadas).
- `bind_to_armature`.
- `cd.animate` com `sim.walk_cycle`: uma caminhada no lugar, só para ver a roupa acompanhar.

⚠ **Sem colisão depois do bind.** A roupa vira uma "segunda pele" presa ao esqueleto, sem simulador. Onde os pesos da roupa
e da pele divergem (axila, ombro, cotovelo), ela atravessa o corpo, e nada empurra de volta. Versão 05A da dança: até 5,3% da
camiseta dentro da pele.

## Testes

- `tests/test_fit.py` e `tests/test_presets.py` do opensew medem a penetração pelo **ponto de pele mais próximo** e o
  **alcance** da manga.

⚠ **Eles não detectam um braço fora da manga.** O `test_fit` dá "ok" em todas as peças da Nora com a manga atravessada.
O teste do spike (`test_mpfb_opensew.py`) ganhou `sleeves_round_arms`, que dispara 8 raios do eixo do braço: sem o `0002`,
8 de 10 pontos falham na mulher, e com ele 0.

## mocap-studio (`rig-danca`)

| Script | O que faz |
|---|---|
| `opensew_corpo.py` | a mulher MPFB com os macros da Nora, sem rig |
| `rig_body.py`, `rig_controls.py`, `drive_controls.py`, `hand_pendulum.py` | rig, controles, dança capturada e mãos (passos 0–3 do rig-danca) |
| `opensew_vestir.py costurar` | dança desligada; o opensew costura calça e camiseta em repouso; `sim.freeze_garment` |
| `opensew_vestir.py rig` | Finalize do opensew (versão 05A) |
| `opensew_vestir.py tecido` | o Cloth do opensew rodando a dança inteira, salvo em `.pc2` (versão 05B) |
| `opensew_pose.py` | controles ligados ao vivo, roupa de tecido e roupa presa ao rig lado a lado (06) |

⚠ **Salto de quadro com tecido vivo grava um cache errado.** O cache do Cloth vive na memória e é salvo com o arquivo. Um
`frame_set` que pula do quadro 1 ao 40 deixou a roupa caindo através do corpo em todo replay. Só se simula quadro a quadro
a partir do início.

⚠ **Solidify depois do Subsurf no tecido vivo:** a camiseta cedeu 13 cm até o quadro 60, contra 2 cm sem ele. O opensew
costura só com o Subsurf. Por isso o 06 não tem Solidify na roupa de tecido.
