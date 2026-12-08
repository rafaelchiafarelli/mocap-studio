# Ficha de montagem — Shorts Moletom Zig Zag (ARADEFE ARD-031), tamanho G, na Cibele

**Rascunho 1 — 2026-12-07.** Para o Rafael corrigir. Nada foi construído ainda.

## Respostas do Rafael (2026-12-07) → rascunho 2

O rascunho 2 é a ficha técnica `ficha_tecnica_v2\ficha_tecnica_shorts.html`, gerada por `ficha_shorts.py`. Os números das partes 2 e 6 abaixo são do **rascunho 1** (G sem alteração).

| # | Resposta | Como entrou no rascunho 2 |
|---|---|---|
| 1a | Linha lateral no meio | A lateral fica centrada na linha do meio |
| 2a | Margem de 1 cm em tudo | Usada em todas as bordas costuradas |
| 2b | Cós inventado a partir do corpo, com as regras de tamanho e de aumento já definidas | **Tamanho base pela regra do quadril, que dá P (não G)**. O cós sai do corpo |
| 2c | Costura do cós: padrão nas costas, com opção. **Neste shorts, na frente** | Parâmetro. Aqui, centro da frente |
| 3a | Topo do cós definido por peça. **Este shorts é de cós baixo** | Parâmetro `--cos-abaixo`. **Usei 5 cm abaixo da cintura (suposição)**. O corpo foi medido nessa linha (`medir_linha_cos.py`): contorno 69,2, gancho da frente 26,6, das costas 36,5 |
| 5 obs1 | O franzido vem do tecido do cós maior que a cintura | Elástico = contorno do corpo + 1 mm (69,3). Ribana = cintura pronta das peças (76,7). A ribana franze 1,11× sobre o elástico |
| 5 obs2 | Tem barra: duas camadas | Barra dobrada de 2,5 cm (parâmetro) somada a todas as peças da perna |
| 5a | Caimento natural, não precisa encostar na coxa | Mantido: tecido solto abaixo do quadril |
| 6 obs | Folga mínima de 1 mm em tudo. Cós com folga 0 | Elástico com +0,1. Folgas: quadril +1,6; gancho da frente +1,6, das costas +2,0; boca da perna +8,9 |
| 6a | Alterar o gancho do molde | Altura do gancho ajustada a partir da linha do cós (deu 0,0). Gancho das costas alongado 2,6 cm no bico (regra `gancho_total`) |
| 7a | 20 cm, parâmetro por personagem | Parâmetro `--amarracao` |
| piques | Ler do .plt | Encontrados: **1 no traseiro** (lateral, 5,8 cm da cintura no G) e **1 na lateral** (borda de trás, 6,1 cm da cintura), mais o meio do cós. O dianteiro não tem pique. No cós novo, os piques marcam onde cada costura do shorts encontra o cós |

**Atenção no rascunho 2:**
- **Tamanho P.** A regra do quadril (o tamanho base mais próximo do corpo base ABNT) escolheu o P. Com isso, a **faixa lateral estreitou de 7,1 para 4,5 cm de corte** (a regra "a faixa lateral recebe a diferença de quadril"). A faixa é um elemento de design e mudou bastante.
- **O cós baixo de 5 cm é suposição minha.**
- **A folga de quadril de 1,6 cm é justa para moletom.**

As três fontes da verdade, nesta ordem:

1. **O personagem**: as linhas da modelista traçadas no corpo (parte 1).
2. **O molde**: as peças 2D, suas bordas e marcas (parte 2).
3. **A montagem**: onde cada borda e costura fica no corpo e como se alinham (partes 3 a 6).

Regra geral: a roupa **não procura** o lugar. Cada borda é posta na linha do corpo que a ficha manda, e as costuras já nascem fechadas. Se o molde é maior que o corpo, a sobra fica visível, como a ficha mandar (franzido, prumo, folga).

Marcas usadas:

- **❓** pergunta para o Rafael;
- **⚠** número que precisa de atenção;
- **(sup.)** suposição minha, a confirmar.

Fontes:

- `ARD-031.plt` (molde, lido por `molde_ard.py`);
- `MOLDE 031.pdf` (tabela de medidas do M);
- `ARADEFE 03-10.jpg` (ficha técnica com o desenho);
- `TEC1.pdf` e `TEC2.pdf` (encaixe);
- medidas da Cibele: `review\2026-11-29\moldes_ajustados\medidas_cibele.json`.

---

## 0. A peça

| | |
|---|---|
| Referência | ARD-031, Shorts Moletom Zig Zag |
| Tamanho | G, sem alteração (molde como veio) |
| Tecido 1 (corpo) | Moletom Zig Zag Mescla, 75% PES 25% CO, 207 g/m², largura 1,70 m. Tecido plano no encaixe |
| Tecido 2 (cós) | Ribana 2x1, 94,5% PES 5,5% PUE, 445 g/m² |
| Aviamentos | Elástico interno de 4 cm no cós; amarração em viés presa por cima do cós; viés aparente nos recortes laterais |
| Personagem | Cibele (`caminhada_16_16.blend`), pose A |

---

## 1. Verdades do personagem: as linhas no corpo

Linhas a traçar na Cibele e mostrar no .blend para o Rafael aprovar antes de vestir.

"Já medido" quer dizer que a fita do editor (`hm_editor/tape.py`, `fita_extra.py`) já acha a linha ou o ponto.

| Linha no corpo | Como se acha | Situação | Cibele |
|---|---|---|---|
| **Cintura** (anel) | Menor contorno entre gancho e busto | já medido | 65,4 cm, a 104,1 cm do chão |
| **Quadril** (anel) | Maior volume do assento abaixo da cintura | já medido | 90,9 cm, 20 cm abaixo da cintura |
| **Gancho** (ponto) | Ponto mais alto entre as pernas | já medido | 29,2 cm abaixo da cintura |
| **Linha do gancho** (curva) | Do centro da frente, na cintura, passando pelo gancho, até o centro das costas, na cintura, pela pele | já medido (gancho total) | frente 31,5, costas 41,5, total 73,0 cm |
| **Centro da frente** | Plano de simetria x = 0, lado da frente, da cintura ao gancho | novo, simples | — |
| **Centro das costas** | Plano de simetria x = 0, lado das costas, da cintura ao gancho | novo, simples | — |
| **Linha lateral** (E e D) | Em cada nível, o ponto do contorno que divide a frente da costas. (sup.) Um pouco para trás do meio, como a modelista põe: frente = contorno/2 + 1 cm | novo | — |
| **Coxa** (anel, E e D) | Contorno da coxa 2 cm abaixo do gancho | já medido | 52,8 cm |
| **Entreperna** (E e D) | Do gancho descendo pelo lado de dentro da coxa | novo | — |

❓ **1a.** A linha lateral do corpo fica no meio exato entre frente e costas, ou deslocada para trás? Na modelagem de calça é comum a frente ser 1 cm menor que a costas no quadril.

---

## 2. Verdades do molde: peças e bordas (G)

Comprimentos de corte, do `.plt`, conferidos contra o PDF no M (diferença menor que 0,05 cm).

**Margem de costura (sup.):** 1 cm em toda borda costurada. A barra é **corte a fio** (sem bainha), segundo a ficha técnica, então não tem margem.

❓ **2a.** O molde ARADEFE já vem com margem de 1 cm em todas as bordas? A conta de folga (parte 6) depende disso.

| Peça | Qtd | Borda | Corte G (cm) | Pronto (cm, sem margem) |
|---|---|---|---|---|
| **Dianteiro** | 2 (par) | cintura | 22,21 | 20,2 |
| | | gancho (curva da frente) | 28,01 | 27,0 |
| | | entreperna | 6,70 | 5,7 |
| | | barra | 28,74 | 26,7 |
| | | lateral | 31,44 | 30,4 |
| **Traseiro** | 2 (par) | cintura | 22,36 | 20,4 |
| | | gancho (curva das costas) | 37,18 | 36,2 |
| | | entreperna | 6,74 | 5,7 |
| | | barra | 37,36 | 35,4 |
| | | lateral | 31,44 | 30,4 |
| **Lateral** (recorte) | 2 (par) | cintura (metade de trás + metade da frente) | 3,57 + 3,57 | 5,1 no total |
| | | borda da frente | 31,35 | 30,4 |
| | | borda de trás | 32,06 | 31,1 |
| | | barra | 7,10 | 5,1 |
| **Cós** (ribana) | 1 | comprimento × altura de corte | ver ❓ 2b | 5 de altura, dobrado |

O fio de cada peça vem do `.plt` (seta no encaixe). O fio corre ao longo da perna em todas as peças.

**Não lemos ainda:** os **piques** do `.plt`. O traseiro tem um pique visível na borda de cima, no PDF. Os piques são as marcas de alinhamento da costureira e vão virar âncoras da montagem.

❓ **2b.** O cós do molde tem 70 cm de corte no M (10 × 70, ribana dobrada). Hoje o `molde_ard.py` **inventa** o cós com 0,92 × cintura do corpo. Proposta:

- o **cós de ribana** fica com o comprimento do molde (G: ler do `.plt`);
- o **elástico** de 4 cm é uma peça separada, com 0,92 × cintura da Cibele (≈ 60 cm);
- a ribana franze sobre o elástico.

Concorda?

❓ **2c.** Onde fica a única costura do cós (1 peça)? (sup.) No centro das costas.

---

## 3. Costuras: o que se junta e onde fica no corpo

Cada costura é presa a uma linha do corpo. As duas bordas são postas **na mesma linha**, por isso a costura já nasce fechada.

| # | Costura | Bordas | Fica no corpo em | Alinhamento |
|---|---|---|---|---|
| C1 | Gancho da frente | Dianteiro E · gancho ↔ Dianteiro D · gancho | **Centro da frente**, da borda de baixo do cós até o gancho | Topos juntos na cintura. O fim da curva no ponto do gancho |
| C2 | Gancho das costas | Traseiro E · gancho ↔ Traseiro D · gancho | **Centro das costas**, da borda de baixo do cós até o gancho | Topos juntos. O fim da curva no ponto do gancho |
| C3 | Entreperna (E e D) | Dianteiro · entreperna ↔ Traseiro · entreperna | **Entreperna**, do gancho para baixo | Começa no ponto do gancho, onde C1 e C2 se encontram (cruz do gancho) |
| C4 | Recorte lateral da frente (E e D) | Dianteiro · lateral ↔ Lateral · frente | Paralela à **linha lateral**, **2,5 cm para a frente** (meia largura do recorte pronto) | Topos na borda de baixo do cós. Barras alinhadas |
| C5 | Recorte lateral de trás (E e D) | Traseiro · lateral ↔ Lateral · trás | Paralela à **linha lateral**, **2,5 cm para trás** | Topos na borda de baixo do cós. Barras alinhadas |
| C6 | Cós ao corpo | Cós · borda de baixo ↔ todas as cinturas das peças (Lat D, Diant D, Diant E, Lat E pela frente; Lat E, Tras E, Tras D, Lat D por trás) | Anel **5 cm abaixo da cintura** (sup.: o topo do cós fica na cintura) | **Divisão do recorte lateral na linha lateral** do corpo. Centro da frente com centro da frente. Franzido igual entre as marcas (parte 5) |
| C7 | Fechamento do cós | Cós · ponta ↔ Cós · ponta | Ver ❓ 2c | — |

❓ **3a.** O **topo do cós fica na cintura** (104,1 cm do chão), e o corpo do shorts começa 5 cm abaixo? Ou o shorts é de cós baixo e o topo fica abaixo da cintura?

---

## 4. Onde cada peça fica (âncoras)

Para pôr cada peça no lugar sem flutuar, basta prender **as bordas costuradas** às linhas da parte 3. O miolo da peça é estendido entre as bordas, mantendo o comprimento do molde.

- **Dianteiro**: do centro da frente (C1) até a frente do recorte (C4). Topo no anel do C6. Cobre a frente do quadril e a frente da coxa.
- **Traseiro**: do centro das costas (C2) até o recorte de trás (C5). Topo no anel do C6. Cobre o glúteo e a parte de trás da coxa.
- **Lateral**: centrado na linha lateral, entre C4 e C5. Faixa estreita (5 cm) do cós até a barra.
- **Cós**: anel da cintura até 5 cm abaixo, por fora do corpo do shorts.
- **Elástico**: dentro do cós, na cintura, apertado: 60 cm num corpo de 65,4 cm.

---

## 5. Folga, franzido, contato e caimento

Aqui entram as verdades que fazem o tecido parecer tecido.

| Região | Verdade | Como vira geometria |
|---|---|---|
| **Cintura / cós** | O elástico aperta. O cós encosta na pele em volta | Cós colado à pele (2 mm), apertado |
| **Franzido do cós** | O corpo do shorts (≈ 91 cm pronto) franze dentro do cós (≈ 60 cm no elástico). A ribana também franze sobre o elástico | Franzido **igual** em volta. Pregas pequenas e verticais. Sobra ≈ 1,5× (⚠ ver parte 6) |
| **Quadril / assento** | Contato: o tecido encosta no quadril e no glúteo | Peças coladas à pele, com a folga do molde distribuída igual em volta |
| **Abaixo do quadril até a barra** | **Prumo**: o tecido sai do ponto de contato e cai na vertical. Não acompanha a coxa (boca 69 cm, coxa 53 cm) | A partir da linha de contato, o tecido segue a vertical (gravidade) até a barra. Encosta na coxa só onde a coxa sai para fora do prumo |
| **Barra** | Corte a fio, livre, com leve abertura em A (desenho da ficha) | Borda livre. Sem bainha, sem peso extra |
| **Gancho** | O traseiro é mais longo (glúteo). Na frente pode formar o "sorriso" de dobras no gancho | Dobras de tensão na frente, se a parte 6 confirmar que o gancho está curto |
| **Recorte lateral** | Faixa plana e lisa (viés rebatido dos dois lados endurece) | Faixa sem franzido, um pouco mais rígida que o resto |

❓ **5a.** Onde começa o prumo? (sup.) Na linha do quadril (20 cm abaixo da cintura), na frente e dos lados. Atrás, no ponto mais saliente do glúteo.

---

## 6. Contas de conferência: molde G × Cibele

Folga = molde pronto − corpo. A regra: **o molde nunca é menor que o corpo**.

| Medida | Corpo | Molde G pronto | Folga | Situação |
|---|---|---|---|---|
| Cintura (cós no elástico) | 65,4 | ≈ 60 (elástico) | −5,4 | Normal: o elástico aperta |
| Cintura (corpo do shorts, antes de franzir) | 65,4 | ≈ 91,4 | +26 | Franze no cós |
| Quadril (20 cm abaixo da cintura) | 90,9 | a medir no molde | ? | A calcular no primeiro passo |
| Boca da perna × coxa | 52,8 | 26,7 + 35,4 + 5,1 = 67,2 + C3/C4/C5 ≈ 69 | ≈ +16 | Folgado, cai em prumo |
| **Gancho da frente** | **31,5** | 27,0 + 5 (cós) = **32,0** | +0,5 | ⚠ Justo |
| **Gancho das costas** | **41,5** | 36,2 + 5 (cós) = **41,2** | **−0,3** | ⚠ **Menor que o corpo** |
| **Gancho total** | **73,0** | **73,2** | **+0,2** | ⚠ Sem folga |
| Comprimento na lateral (cintura → barra) | — | 30,4 + 5 = 35,4 | — | Barra ≈ 5 cm abaixo do gancho na lateral |
| Entreperna pronta | — | 5,7 | — | Barra ≈ 6 cm abaixo do gancho por dentro |

⚠ **O gancho do G sem alteração está no limite do corpo da Cibele**, e atrás fica 0,3 cm menor. Numa costureira, ou o cós desce 1–2 cm da cintura, ou o shorts aperta no gancho.

Pela regra "se ficar pequeno, fica como ficaria na pessoa", a montagem deveria **deixar o cós descer** até o gancho caber com folga mínima de 1 cm na frente e 2 cm atrás. O topo do cós ficaria uns 2 cm abaixo da cintura.

❓ **6a.** Deixamos o cós descer (verdade física), ou alteramos o gancho do molde com `molde_ajuste.py` (que já tem a regra `gancho_total`)?

---

## 7. Partes soltas (molas na armadura)

Para o movimento, depois de vestido:

| Parte | Comportamento | Ossos |
|---|---|---|
| Cós, quadril, assento | Segue o corpo (pesos copiados da pele, incluindo as molas do glúteo e do quadril) | Os do corpo |
| Faixa do prumo até a barra (frente, lateral, traseiro) | Solta. Balança e bate na coxa | Cadeias curtas de mola em volta da perna (sup.: 6 por perna, 2 ossos cada), colidindo com uma cápsula na coxa |
| Amarração em viés | Solta. Pende do centro da frente do cós | 2 cadeias (as duas pontas), 4 ossos cada, colidindo com cápsulas do quadril e das coxas |

❓ **7a.** Qual o comprimento das pontas da amarração? (sup.) ≈ 20 cm pendentes, pelo desenho.

---

## 8. Acabamentos visuais (não mudam a forma)

- **Viés aparente rebatido** nos recortes laterais: duas fitas estreitas com pesponto duplo, em textura e relevo leve.
- **Pesponto** do cós e do recorte: textura.
- **Ribana 2x1** no cós: textura canelada vertical.
- **Mescla do moletom**: textura.

---

## 9. Primeiro passo proposto (só depois desta ficha aprovada)

Um .blend no review, sem vestir:

1. **A Cibele com as linhas da parte 1 traçadas**, em cores, com nomes.
2. **As peças do G planas na frente dela**, com as bordas nomeadas e os piques lidos do `.plt`.
3. **As costuras da parte 3 como fios** ligando cada borda do molde à linha do corpo onde ela vai ficar.

Se as linhas e os fios estiverem certos, o passo seguinte é pôr as peças no lugar pela parte 4, sem simulação.

---

## Resumo das perguntas

- **1a.** Linha lateral: no meio ou 1 cm para trás?
- **2a.** O molde já vem com margem de 1 cm?
- **2b.** Cós de ribana com o comprimento do molde, e elástico separado com 0,92 × cintura?
- **2c.** Onde fica a costura do cós?
- **3a.** Topo do cós na cintura?
- **5a.** Onde começa o prumo?
- **6a.** Gancho justo: deixar o cós descer, ou alterar o molde?
- **7a.** Comprimento das pontas da amarração?
