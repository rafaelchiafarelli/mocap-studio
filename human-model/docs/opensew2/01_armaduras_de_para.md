# Armaduras: de-para (side-car de `01_armaduras_de_para.drawio`)

O opensew-2 não anima nada com os ossos. Ele os usa para **medir o corpo** e **posicionar os moldes**. A única etapa que
depende do rig para mover a roupa é o `bind_to_armature` do Finalize, e ela usa os nomes dos grupos de vértices, não os
papéis da tabela.

Conferido em 2026-11-26 com opensew-2 `86b4322` + patches `0001` e `0002` (mocap-blender, `spikes/opensew_mpfb`). Os
nomes do desenho saíram de `avatar._find_bone` rodado nos três rigs, não de leitura do código.

## As três armaduras

| Coluna | Objeto | Origem | Ossos |
|---|---|---|---|
| Nora / Theo | `CD_Woman_Rig` / `CD_Man_Rig` | bonecos do opensew (MPFB → nomes Mixamo) | 52 |
| HM_rig | `Human.metarig` renomeado | MPFB `rigify.human` (pose-capture `rig_body.py`), o rig da dança | 185 |
| MPFB default | `Human.rig` | MPFB `default`, usado no teste do spike | 163 |

`avatar.rig_dialect` reconhece os dois rigs do MPFB pelos nomes (`spine05` + `neck01` → default; `spine.006` +
`upper_arm.l` → Rigify) e troca a tabela de pontos de referência. Na Nora ele devolve `None` e vale a tabela genérica
`BONE_TABLE`.

## Pontos de referência (`neck`, `chest`, `waist`, `hip`)

`measure()` pega a altura (z) da cabeça de cada osso e usa como **semente** das linhas do corpo. Depois, peito, cintura e
quadril são refinados pelos cortes horizontais do próprio corpo (o mais largo e o mais estreito do tronco). Por isso um
osso "meio fora do lugar" atrapalha pouco: ele só diz onde procurar.

- O rig default do MPFB numera a coluna **de cima para baixo**: `spine01` é o peito e `spine05` a bacia. A tabela genérica
  leria ao contrário, e é por isso que existe `RIG_DIALECTS["mpfb_default"]`.
- No metarig Rigify do MPFB o pescoço está em `spine.005`, não em `spine.004` como num Rigify gerado.

⚠ **Pescoço do homem MPFB: 45–47 cm (referência 38,5).** Os rigs do MPFB dão o peso da frente do pescoço, sob o queixo,
ao osso da mandíbula. O anel horizontal que mede o pescoço mascara a mandíbula, quebra antes de chegar ao pescoço de verdade
e para no trapézio. Efeito: decote masculino ~8 cm largo demais. Não corrigido (ver README do spike).

## Membros (`LIMB_CHAINS`)

Cada membro é um eixo de `início.head` até `fim.head`, e não de head a tail, porque no CC4 a tail para nos ossos de torção.
O eixo alimenta `build.LimbChain`, que enrola as mangas e as pernas em volta do membro, com o raio medido pelos vértices
dos grupos em `LIMB_GROUPS` (`limb_profile`).

Medido em 2026-11-26 no corpo MPFB da dança: **o eixo do opensew coincide com o osso do `HM_rig`** (0 mm na origem e na
ponta, 0° de ângulo, comprimentos 235 mm braço e 213 mm antebraço). O lado também confere: `_l` do opensew e `.L` do MPFB
ficam ambos em +X, a esquerda do personagem olhando para −Y.

⚠ **Homem MPFB (rig default): o braço esquerdo ainda fura a manga da camiseta** perto do ombro, mesmo com o patch `0002`.
Não é osso trocado (o eixo é o mesmo do lado direito, que fica bom). Ver `02_fluxo_opensew2.md`.

## Grupos de vértices

- **`LIMB_GROUPS`**: quais grupos pertencem a cada membro, para medir o raio dele.
- **`EXCLUDE_TORSO`**: grupos que **não** entram nos cortes do tronco. Sem isso, os braços numa pose A entram na medida do
  peito, e os dedos (que no MPFB ficam na altura do quadril) entram na cintura: o opensew documenta uma cintura de 164 cm
  por causa disso. O patch `0001` acrescenta `upper_arm`, `lowerarm`, `finger`, `metacarpal` e `shoulder-helper`.
- **`_non_skin_group` (patch `0001`)**: o MPFB tem grupos que não são pele (`body` com peso 1 em tudo, `*-side`,
  `helper-*`, `joint-*`, `mhmask-*`). O grupo `body` ganhava a "dominância" em todo vértice e os braços eram medidos como
  peito: era a origem do quadril de 135–162 cm num corpo de 161 cm.
- **`auto_facing`**: descobre para onde o corpo olha pelos ossos com `toe` no nome (`toe.L`/`toe.R` no Rigify,
  `toe1-1.L` … no default).
- **`bind_to_armature`**: copia os pesos do corpo para a roupa (`data_transfer`, `POLYINTERP_NEAREST`) pelos **nomes** dos
  grupos, e depois suaviza (`smooth_skin_weights`). Funciona com qualquer rig cujo corpo esteja pesado. Não tem colisão:
  ver `03_sequencia_opensew2.md`.

## O que move o `HM_rig` na nossa cena

`HM_controles` é o rig de controles gerado pelo Rigify. O `HM_rig` copia cada osso `ORG-<nome>` dele:
- **gravado** quadro a quadro na dança (`bake_rig.py`);
- **ao vivo**, com `COPY_TRANSFORMS`, no arquivo de pose na mão (`opensew_pose.py`).

O opensew só enxerga o `HM_rig`.

## Conclusão da investigação (pedido do Rafael, 2026-11-26)

A suspeita era "ossos errados no patch". Os três rigs resolvem os mesmos papéis para os ossos anatômicos certos, e os
eixos medidos batem com os ossos. A manga atravessando o braço vem da **costura** (`cd.sew`), e acontece igual na Nora com
o opensew **sem** o patch. Detalhes e correção em `02_fluxo_opensew2.md`.
