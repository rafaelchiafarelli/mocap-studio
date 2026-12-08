# A matemática da roupa e os parâmetros que mexem na simulação

O opensew-2 não tem física própria: ele monta a malha, escolhe os valores e chama o **solver de tecido do Blender**. Este
arquivo descreve o modelo desse solver no nível que importa para entender os resultados, e cada parâmetro com o valor que o
opensew usa.

Fontes:
- código do opensew-2 (`sim.py`, `props.py`), `86b4322` + `0002`;
- manual do Blender, *Physics › Cloth*;
- o artigo que o solver implícito do Blender segue: Baraff & Witkin, *Large Steps in Cloth Simulation* (1998).

Onde digo "medido", é medido nesta investigação.

## 1. O tecido é uma rede de massas e molas

Cada vértice *i* da malha grossa (a "cage", antes da Subdivision) é uma partícula com posição **x**ᵢ, velocidade **v**ᵢ e
massa *m*.

> **No Blender, `mass` é a massa de cada vértice**, não da peça inteira. Com o valor do opensew (0,28 kg) e ~2.000
> vértices, a camiseta "pesa" centenas de kg. Uma camiseta real pesa ~150 g. Isso não é erro em si: as rigidezes do Blender
> não estão em unidades físicas, e o que decide o comportamento é a **proporção** entre rigidez e massa. Mas uma massa
> realista com as rigidezes do opensew deixaria o tecido rígido demais ou instável (no rig-danca, massas reais
> "explodiram" o tecido).

As arestas da malha viram molas de quatro tipos:

| Mola | Liga | Resiste a | Parâmetro |
|---|---|---|---|
| tração (*tension*) | vizinhos na aresta, quando esticam | esticar | `tension_stiffness` |
| compressão | os mesmos, quando encolhem | amassar no plano | `compression_stiffness` |
| cisalhamento (*shear*) | diagonais de cada quadrilátero | o quadrado virar losango | `shear_stiffness` |
| dobra (*bending*, modelo angular) | ângulo entre faces vizinhas | dobrar | `bending_stiffness` |

Uma mola linear entre *i* e *j*, com comprimento de repouso *L*₀:

**f**ᵢ = −*k* (|**x**ᵢⱼ| − *L*₀) **x̂**ᵢⱼ − *c* ((**v**ᵢ − **v**ⱼ) · **x̂**ᵢⱼ) **x̂**ᵢⱼ

- *k* é a rigidez e *c* o amortecimento daquela mola (`tension_damping` etc.);
- **x**ᵢⱼ = **x**ᵢ − **x**ⱼ.

Na dobra angular, a força cresce com a diferença entre o ângulo atual e o de repouso entre as duas faces.

**Comprimento de repouso.** É a forma da peça **quando a malha foi montada**. Por isso a solda (`close_seams`) congela a
forma (`bake_shape`) e põe um Cloth novo: o novo repouso passa a ser a forma costurada, e não mais o molde plano. É também
por isso que uma peça que assentou "estufada" guarda essa memória (o motivo do `cd.relax`).

**Encolher (*Take In*, `shrink_min`).** Multiplica os comprimentos de repouso por (1 − *s*). O padrão do opensew é
*s* = 0,05, ou seja, 5% mais curto: a roupa "aperta" no corpo depois da solda. O sinal confunde: **positivo aperta**,
negativo folga.

## 2. Molas de costura

Uma aresta solta (sem face) numa malha com `use_sewing_springs` vira **mola de costura**:
- comprimento de repouso **zero**, ou seja, quer juntar os dois vértices;
- força limitada por `sewing_force_max`, e **0 quer dizer sem limite**.

É ela que fecha o molde. O problema medido aqui está nela:
- a mola é um segmento reto e não sabe que o corpo está no caminho;
- a cabeça da manga começa a ~12 cm da cava, e mais da metade dessas molas atravessa o ombro e o braço;
- sem limite, a força cresce com a distância e vence a colisão.

Daí o patch `0002`: força 15 nas peças com manga, por mais tempo (50 quadros).

## 3. Integração no tempo

A cada quadro, o Blender roda `quality` subpassos de duração *h* = 1 / (fps × `quality`). Com 24 fps e quality 12,
*h* ≈ 3,5 ms. Cada subpasso resolve o sistema implícito de Baraff & Witkin:

(**M** − *h* ∂**f**/∂**v** − *h*² ∂**f**/∂**x**) Δ**v** = *h* (**f**₀ + *h* (∂**f**/∂**x**) **v**₀)

e depois **v** ← **v** + Δ**v** e **x** ← **x** + *h* **v**.

- **Por que implícito:** com molas muito rígidas, um passo explícito explode. O implícito aguenta passos grandes à custa de
  "amolecer" o movimento. Mais `quality` dá passos menores: mais fiel, mais lento, e menos tecido atravessando colisões.
- **Forças externas:** gravidade (o opensew usa 0,15 da gravidade durante a costura e 1 depois) e o amortecimento do ar
  (`air_damping`, proporcional à velocidade).
- **Pino (*pin*, grupo `vertex_group_mass`):** vértices do grupo são puxados para onde a malha "sem física" estaria, com
  força `pin_stiffness`. O opensew prende a gola com 25 durante a costura.

## 4. Colisão

Colisão não é uma mola. Depois de cada subpasso, o Blender procura pares próximos e corrige posições e velocidades.

**Tecido contra objeto (o corpo):**
- testa cada **vértice** do tecido contra os **triângulos** do obstáculo (com BVH);
- se o vértice está a menos de `distance_min` (4 mm no opensew) da superfície, ele é empurrado para fora e perde a
  velocidade de aproximação, com atrito;
- `thickness_outer` (2 mm) é a camada de fora do obstáculo;
- `thickness_inner` (20 mm no corpo, 6 mm nas roupas de baixo) é **até onde por dentro** o Blender ainda entende que o
  vértice entrou por fora. Mais fundo que isso, ele é empurrado para o lado mais próximo, que pode ser o lado de lá. É assim
  que um braço que passou pela manga **fica** do lado de fora;
- `collision_quality` (6) é quantas iterações de colisão por subpasso;
- atrito: o opensew usa 60 de 80 no corpo e nas roupas (o padrão 5 deixa uma jaqueta escorregar dos ombros);
- amortecimento da colisão: 0,3 no corpo, 0,5 nas roupas.

**Tecido contra tecido (autocolisão):** `use_self_collision`, distância `self_distance_min` (metade de `distance_min`,
mínimo 1 mm) e atrito 2.

**Camadas:** a coleção de colisão de cada roupa contém o corpo e as roupas das camadas **de baixo**. É sempre numa direção
só, porque dois tecidos colidindo entre si criam um ciclo no depsgraph e o Blender descarta a relação.

**Limites que explicam o que vimos:**
1. Só os vértices são testados. Uma face grande pode passar por um membro fino sem que nenhum vértice encoste.
2. Um vértice que **começa** dentro do obstáculo fica preso (ver `thickness_inner`).
3. A Subdivision e o Solidify vêm **depois** do Cloth. A superfície que você vê não é a que colidiu: a Subdivision arredonda
   e encolhe para dentro nas curvas.
4. A colisão age **uma vez por subpasso**. Uma força maior que a repulsão (molas de costura sem limite) atravessa.

## 5. Cache

O resultado de cada quadro fica no *point cache* do modificador, **na memória**, e vai junto quando o arquivo é salvo. O
quadro *n* só pode ser calculado a partir do *n* − 1:
- pular quadros (de 1 para 40) produz um resultado errado, que fica gravado;
- mudar qualquer valor do tecido invalida o cache, e ele recomeça do primeiro quadro.

Na dança usamos `.pc2` + Mesh Cache para não depender desse cache.

## 6. Parâmetros, valores do opensew e efeito

| opensew (`scene.cd`) | Blender | Padrão (Crisp) | Efeito |
|---|---|---|---|
| `quality` | `quality` | 12 | subpassos por quadro: mais = mais estável e lento |
| `mass` | `mass` (por vértice) | 0,28 | inércia; junto com a rigidez decide quanto estica e balança |
| `stiff_tension` | `tension_stiffness` | 20 | resistência a esticar |
| `stiff_compress` | `compression_stiffness` | 120 | resistência a amassar no plano |
| `stiff_shear` | `shear_stiffness` | 8 | resistência a deformar em losango |
| `stiff_bend` | `bending_stiffness` (angular) | 25 | **o que mais decide quantas dobras aparecem** |
| — | `tension_damping` / `compression_damping` | 15 / 15 | amortece oscilação ao esticar |
| — | `shear_damping` / `bending_damping` | 5 / 0,5 | idem |
| `air_damping` | `air_damping` | 1,6 | resistência do ar; mais = movimento mais "lento" |
| `shrink` (*Take In*) | `shrink_min` (após a solda) | 0,05 | encolhe o repouso 5%: aperta no corpo |
| `sew_force` | `sewing_force_max` | 0 (sem limite) → **15 com `0002`** em peças com manga | força máxima das molas de costura |
| `stitch_frames` | — | 25 → **≥ 50 com `0002`** em peças com manga | quadros de costura |
| `stitch_gravity` | `effector_weights.gravity` | 0,15 | gravidade durante a costura |
| `settle_frames` | — | 50 | quadros para assentar depois da solda |
| `weld_dist` | — | 45 mm | maior distância entre pares que ainda são soldados |
| `coll_distance` | `distance_min` | 4 mm | distância mínima do tecido aos obstáculos |
| — | `collision_quality` | 6 | iterações de colisão por subpasso |
| `self_collision` | `use_self_collision` | ligado | tecido contra ele mesmo |
| — | corpo: `thickness_outer` / `thickness_inner` | 2 mm / 20 mm | camada do obstáculo; *inner* decide para que lado empurrar |
| — | corpo e roupas: `cloth_friction` | 60 | atrito tecido–corpo e tecido–tecido |
| `PIN_HOLD`, `pin_stiffness` | `vertex_group_mass`, `pin_stiffness` | 0,6 · 25 | gola presa em 60% da costura |
| `thickness` | Solidify | 1,5 mm | espessura só visual, depois da simulação |
| `subdiv_levels` / `subdiv_render` | Subdivision | 1 / 2 | superfície mostrada; não muda a simulação |
| `ease` (por peça) | — | 0,014–0,018 m na camiseta | quanto a peça nasce afastada da pele |
| `fit` (Ease da peça pronta) | — | 0,10 | quanto o molde é mais largo que o corpo |

**Tecidos prontos** (`FABRIC_VALUES`):

| Tecido | Tração | Compr. | Cisalh. | Dobra | Quality | Amort. ar | Massa | Take In |
|---|---|---|---|---|---|---|---|---|
| Crisp / Tailored (padrão) | 20 | 120 | 8 | 25 | 12 | 1,6 | 0,28 | 0,05 |
| Soft / Jersey | 15 | 15 | 5 | 0,5 | 7 | 1,0 | 0,30 | 0 |
| Stiff / Denim | 25 | 200 | 15 | 60 | 14 | 1,8 | 0,45 | 0,03 |
| Light / Silk | 12 | 8 | 3 | 0,15 | 8 | 1,0 | 0,15 | 0 |

## 7. O que já foi medido nesta investigação

| Mudança | Resultado |
|---|---|
| força de costura sem limite → 15 (peças com manga) | mangas no braço na Nora e na mulher MPFB; homem MPFB ainda falha no braço esquerdo |
| força 40 | a manga volta a atravessar |
| força 5 (25 quadros) | costuras de ombro e lateral ficam abertas |
| força limitada no vestido | escorrega 8 cm (barra 0,46 → 0,38 m) |
| Solidify no tecido vivo (06) | camiseta cede 13 cm em 60 quadros, contra 2 cm sem ele |
| salto de quadro 1 → 40 com tecido vivo | roupa cai através do corpo em todo replay (cache salvo) |
| roupa presa ao rig (sem colisão) | até 5,3% da camiseta dentro da pele durante a dança |
| tecido simulado na dança (05B) | ≤ 2,3% da camiseta dentro da pele; a calça desce ~11 cm numa pose com giro |
