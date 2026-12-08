# Sequência do opensew-2 (side-car de `03_sequencia_opensew2.drawio`)

Quem chama quem, na ordem, em quatro blocos: Avatar, Molde e montagem, Costura e Acabamento. As raias são os módulos de
`clothing_design/` mais o próprio Blender (o solver de tecido e o depsgraph).

| Raia | O que é |
|---|---|
| UI · usuário | botões do painel *Clothing* (`N`) ou um script chamando `bpy.ops.cd.*` |
| `ops` | os operadores `CD_OT_*`, que só orquestram |
| `avatar` | medição do corpo |
| `library` | moldes das peças prontas |
| `patterns` | peças planas (objetos no plano XZ, coleção `CD_Patterns`) |
| `build` | monta a malha 3D da roupa a partir das peças |
| `sim` | tudo do Cloth: configuração, pino, solda, acabamento, rig |
| Blender · Cloth | os modificadores Collision, Cloth e Armature, e o passo de simulação a cada `frame_set` |

## Avatar

1. `cd.import_character` ou `cd.set_avatar` → `avatar.auto_facing` → `avatar.measure`.
2. Dentro de `measure`, `sample_body` lê o corpo **avaliado** (pose e shape keys atuais). Por isso medir em outro quadro dá
   outra medida, e o resultado fica guardado por (objeto, quadro, frente).
3. `sim.ensure_collider` põe o Collision no corpo. A partir daí o corpo é obstáculo para qualquer Cloth cuja coleção de
   colisão o contenha.

## Molde e montagem

1. `cd.add_garment(preset, fit)` → `measure` e `figure` → `library.PRESETS[preset](m, fit)`, que devolve as peças e as
   costuras.
2. `patterns.create_panel` uma vez por peça. O operador cria as costuras com orientação fixa (`flip`, `auto_flip=False`).
3. `build.sync_garment` enrola cada peça (`piece_transform`), afasta da pele (`avatar.push_out`) e transforma cada costura
   em arestas soltas (`_chain_bmverts`). Uma camiseta tem 134 molas, com média de 11,6 cm e máximo de 19,1 cm na Nora.
4. `setup_cloth`, `ensure_collider` e `setup_layers` → o Blender ganha o modificador Cloth. O cache começa no quadro atual.

## Costura (`cd.sew`)

1. `setup_cloth` → `sew_force_for` define o limite da força das molas (`sewing_force_max`).
2. `kick_solver` e `pin_shoulders`.
3. **loop `stitch_frames_for`**: o operador só avança o quadro (`scene.frame_set(+1)`), e quem trabalha é o Blender. Em cada
   quadro:
   - o Cloth roda `quality` subpassos (12 por padrão);
   - em cada subpasso aplica molas, gravidade e amortecimento;
   - depois resolve a colisão (`collision_quality` 6 iterações).
4. `close_seams`: `bake_shape`, `weld_seams`, `avatar.body_bvh` (para empurrar fusões que caíram dentro) e um
   `setup_cloth` novo.
5. `unpin_shoulders`, `set_gravity(1.0)` e o **loop `settle_frames`**.

⚠ **Sem limite de força, as molas vencem a colisão** e a manga atravessa o braço. Patch `0002`, explicado em
`02_fluxo_opensew2.md`.

⚠ **Durante a costura, a gola sobe; no homem MPFB, o braço esquerdo ainda fura a manga.** Ambos em aberto.

**Detalhe que importa:** o operador avança a cena de verdade. Depois de costurar, a cena está no quadro inicial mais 75 a
100 quadros. Num arquivo com animação, a costura roda **com o corpo se mexendo**, se a animação estiver ligada. Por isso o
`opensew_vestir.py` desliga a dança antes de costurar.

## Acabamento (`cd.finalize`)

1. `bake_shape` e `weld_seams`, depois `add_subdivision`, `close_stray_holes` e `add_thickness`.
2. `bind_to_armature` → `data_transfer` (pesos do corpo para a roupa) → modificador Armature antes da espessura →
   `smooth_skin_weights` (feito à mão, porque `vertex_group_smooth` não funciona sem interface).

⚠ **Depois do bind não existe mais simulador nem colisão:** a roupa só repete a deformação da pele vizinha.

## Ordem dos modificadores na roupa

| Fase | Pilha |
|---|---|
| montada / costurando | Cloth → Subdivision → Collision |
| Finalize | Armature → Subdivision → Solidify → Collision |
| nossa 05B (cache gravado) | Mesh Cache → Subdivision → Solidify → Collision |
| nosso 06 (tecido vivo) | Cloth → Subdivision → Collision, sem Solidify (ver ⚠ em `02_fluxo_opensew2.md`) |

O Mesh Cache e o Cloth têm de vir **antes** da Subdivision, porque o `.pc2` guarda os vértices da malha grossa. O
`order_modifiers` do opensew não conhece o Mesh Cache: ele põe Subdivision e Solidify na frente do Mesh Cache, e o cache
para de tocar (achado na 05B, corrigido em `opensew_vestir.py`).
