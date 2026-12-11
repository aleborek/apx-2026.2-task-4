# Análise: detector de faixas de pedestres (YOLO11 × YOLO26 e *data augmentation* offline)

Relatório único dos experimentos de treino do detector de faixas de pedestres. Ele junta
as antigas comparações "baseline × dataset enriquecido" e "YOLO11 × YOLO26" e acrescenta a
ablação que separa as causas das diferenças observadas: otimizador, `dfl`, cada
transformação do *data augmentation* offline e o número de passos de treino.

Data: outubro de 2026.

## Configuração recomendada

Resultado dos 15 treinos descritos abaixo. Usar esta configuração para os próximos
treinos do detector:

| Item | Valor |
| :--- | :--- |
| Modelo | `yolo26n-obb.pt` |
| Dataset de treino | **Enriquecido completo (6×)**: cada tile + espelhamento horizontal, espelhamento vertical, rotação de 90°, rotação de 270° e uma variante fotométrica sorteada (brilho/contraste, gamma ou gradiente) |
| Otimizador | **`optimizer=AdamW lr0=0.002 momentum=0.9 warmup_bias_lr=0.0`**, sempre fixo, nunca `auto` |
| Orçamento | **100 épocas ≈ 10,4 mil iterações** (6636 tiles ÷ *batch* 64 = 104 por época) |
| Parada antecipada | `patience=30`, `close_mosaic=10`, `warmup_epochs=3` (padrões) |
| *Augmentation* online | Tabela 1 do DAN058, sem mudança (`scripts/treino/config.py`) |
| Tamanho e *batch* | `imgsz=256`, `batch=64`, `cache=ram` |
| Pós-processamento | NMS padrão (`nms=None`) |

Resultado na validação: **mAP50-95 83,7%, mAP50 96,2%, recall 96,2%** por caixa; F1 por
tile de **94,2%** no limiar 0,25 (precisão 89,6%, recall 99,4%).

Regra prática: pense o treino em **iterações, não em épocas**. Se o tamanho do dataset
mudar (novas classes, novos tiles), ajuste épocas, `patience`, `close_mosaic` e
`warmup_epochs` para manter cerca de 10 mil iterações, e não as mesmas 100 épocas.

Comando:

```bash
python -m scripts.transformacao.enriquecer_dataset
python -m scripts.treino.treinar --data data/processed/crosswalk_enriquecido/data.yaml \
    --name y26_recomendado --model yolo26n-obb.pt --epochs 100 --batch 64 --cache ram \
    --set optimizer=AdamW lr0=0.002 momentum=0.9 warmup_bias_lr=0.0
```

## Do que se trata

Três perguntas:

1. **YOLO11 ou YOLO26?** O YOLO26 é a versão mais nova da Ultralytics, mais leve e com
   perda de ângulo própria para caixas orientadas (OBB).
2. **Popular o dataset com cópias transformadas (*augmentation* offline) melhora o
   modelo?** A ideia vem do Estudo 3 (Berriel et al., espelhamentos) e da síntese do
   [levantamento](levantamento_projetos.md) (item 4: sombra e desgaste são a principal causa
   de falsos negativos).
3. **Se o YOLO já faz *augmentation* online (flip, rotação, cor, mosaico), por que o
   offline mudaria alguma coisa?** E quais transformações valem a pena?

## Dataset

Foi usado o `dataset_ready` do projeto DAN058, que já chega pré-processado:

| Item | Situação |
|---|---|
| Máscara de arruamento | Aplicada (áreas fora da via em preto) |
| Recorte | Tiles de 256×256 RGB (4 tiles de borda menores) |
| Anotação | YOLO-OBB (caixas orientadas), 1 classe `crosswalk` |
| Treino | 1106 tiles (840 positivos, 266 negativos) |
| Validação | 393 tiles (164 positivos, 229 negativos), 269 faixas; **a mesma em todos os treinos** |

O `data.yaml` original apontava para um caminho do Windows; os scripts geram um próprio
sem alterar o `dataset_ready`.

## *Augmentation* online × offline

### O que o YOLO já faz online

Conferido no código do Ultralytics 8.4.163 com os hiperparâmetros da Tabela 1 do DAN058
(`scripts/treino/config.py`):

| Transformação online | Configuração | Como funciona |
| :--- | :--- | :--- |
| Mosaico | `mosaic=1.0` | Junta 4 imagens com recortes; desligado nas 10 últimas épocas (`close_mosaic=10`) |
| Rotação | `degrees=10` | Ângulo sorteado entre −10° e +10° |
| Translação, escala, cisalhamento | `0.2`, `0.2`, `5` | Transformação afim aleatória |
| Espelhamento | `fliplr=0.7`, `flipud=0.1` | Horizontal em 70% e vertical em 10% das imagens |
| Cor (HSV) | `hsv_h=0.03`, `hsv_s=1.0`, `hsv_v=0.5` | Um fator de matiz, saturação e brilho **para a imagem inteira** |
| MixUp, CopyPaste | `0.2`, `0.1` | Mistura imagens / cola objetos de outra imagem |
| Albumentations | padrão | Blur, CLAHE etc. com 1% de probabilidade; efeito desprezível |

### Variantes offline geradas

Para cada tile de treino (`scripts/transformacao/enriquecer_dataset.py`), com as caixas
OBB transformadas junto:

| Variante offline | O online já cobre? | Redundante? |
| :--- | :--- | :--- |
| Espelhamento horizontal e vertical | Sim | **Sim**, no conteúdo |
| Rotação de 90° e 270° | Não: o online só gira até ±10° | **Não** |
| Gradiente linear de iluminação (simula sombra) | Não: o HSV online muda o brilho da imagem toda por igual | **Não** |
| Brilho/contraste, gamma | Em parte: brilho global sim; contraste e gamma não | Parcialmente |

A variante fotométrica é uma por tile, sorteada entre brilho/contraste, gamma e gradiente.
Todas são multiplicativas, então a máscara preta continua preta. As caixas foram
conferidas visualmente com `scripts/transformacao/visualizar_labels.py`.

Datasets usados na ablação:

| Dataset | Conteúdo | Tiles de treino |
| :--- | :--- | :--- |
| original | só os tiles do DAN058 | 1106 (1×) |
| grad | original + gradiente | 2212 (2×) |
| rot | original + rotações 90°/270° | 3318 (3×) |
| reduzido | original + rotações + gradiente | 4424 (4×) |
| enriquecido | original + espelhamentos + rotações + fotométrica sorteada | 6636 (6×) |

## Configuração dos treinos

Comum a todos: modelos `n` (`yolo11n-obb`, 2,65 M de parâmetros; `yolo26n-obb`, 2,45 M),
Tabela 1 do DAN058, até 100 épocas com parada antecipada (`patience=30`), *batch* 64,
seed 0, Google Colab (Tesla T4), Ultralytics 8.4.163. O peso avaliado é sempre o
`best.pt` (melhor época).

**Otimizador.** Nos primeiros treinos foi usado `optimizer=auto`. Descobrimos que ele
**muda de otimizador conforme o tamanho do dataset**: AdamW (lr 0,002) abaixo de 10 mil
iterações e MuSGD (lr 0,01) acima. Os treinos com o dataset original caíram no AdamW e os
enriquecidos no MuSGD, então a comparação original × enriquecido também comparava
otimizadores. Nos treinos da ablação o otimizador foi fixado em **AdamW, lr 0,002,
momentum 0,9, `warmup_bias_lr=0`**, idêntico ao que o `auto` escolheu para os originais.

**NMS.** Todos os modelos foram avaliados **com NMS**. O YOLO26 tem uma cabeça sem NMS
(`nms=False`), treinada junto, mas ela não foi usada. O padrão `nms=None` do Ultralytics
aplica o NMS tradicional, e isso foi conferido no código e com um teste de predição.

**`dfl`.** O `dfl=12` do DAN058 é bem maior que o padrão do Ultralytics (1,5). O YOLO26
não usa DFL, então o parâmetro só afeta o YOLO11.

| Treino | Modelo | Dataset | Otimizador | `dfl` | Épocas | Melhor época | Passos até a melhor | Tempo |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `baseline` | YOLO11 | original | auto → AdamW | 12 | 100 | 89 | 1.602 | 17 min |
| `enriquecido` | YOLO11 | enriquecido | auto → MuSGD | 12 | 79 | 49 | 5.096 | 70 min |
| `ab_y11_enriq_adamw` | YOLO11 | enriquecido | AdamW | 12 | 82 | 52 | 5.408 | 69 min |
| `ab_y11_orig_dfl15` | YOLO11 | original | AdamW | 1,5 | 100 | 86 | 1.548 | 18 min |
| `ab_y11_enriq_dfl15` | YOLO11 | enriquecido | AdamW | 1,5 | 80 | 50 | 5.200 | 68 min |
| `ab_y11_reduzido_adamw` | YOLO11 | reduzido | AdamW | 12 | 100 | 94 | 6.580 | 57 min |
| `yolo26_baseline` | YOLO26 | original | auto → AdamW | — | 100 | 98 | 1.764 | 19 min |
| `yolo26_enriquecido` | YOLO26 | enriquecido | auto → MuSGD | — | 94 | 64 | 6.656 | 91 min |
| `ab_y26_enriq_adamw` | YOLO26 | enriquecido | AdamW | — | 100 | 87 | 9.048 | ~90 min¹ |
| `ab_y26_grad_adamw` | YOLO26 | grad | AdamW | — | 100 | 89 | 3.115 | 34 min |
| `ab_y26_rot_adamw` | YOLO26 | rot | AdamW | — | 100 | 71 | 3.692 | 48 min |
| `ab_y26_reduzido_adamw` | YOLO26 | reduzido | AdamW | — | 63 | 33 | 2.310 | 41 min |

¹ Interrompido por desconexão do Colab na época 69 e retomado do checkpoint, que guarda o
estado do otimizador.

"Passos até a melhor" = iterações por época (tiles ÷ 64) × melhor época. É a quantidade
de atualizações de peso que o modelo recebeu até o `best.pt`.

## Resultados

### Métricas de detecção (por caixa)

| Treino | Precisão | Recall | mAP50 | mAP50-95 |
| :--- | :--- | :--- | :--- | :--- |
| YOLO11 original (auto) | 87,5% | 91,4% | 94,5% | 79,3% |
| YOLO11 enriquecido (auto/MuSGD) | 84,5% | 91,2% | 94,5% | 81,4% |
| YOLO11 enriquecido (AdamW) | 86,5% | 92,2% | 94,7% | 82,1% |
| YOLO11 original, `dfl` 1,5 | 89,1% | 88,2% | 95,2% | 79,5% |
| YOLO11 enriquecido, `dfl` 1,5 | 84,9% | 93,7% | 95,1% | 82,5% |
| YOLO11 reduzido (AdamW) | 90,0% | 89,8% | 95,4% | 82,3% |
| YOLO26 original (auto) | 84,8% | 89,0% | 93,8% | 79,4% |
| YOLO26 enriquecido (auto/MuSGD) | **91,9%** | 90,3% | 95,4% | 82,6% |
| **YOLO26 enriquecido (AdamW)** | 88,4% | **96,2%** | **96,2%** | **83,7%** |
| YOLO26 grad | 86,4% | 92,1% | 94,2% | 80,7% |
| YOLO26 rot | 88,7% | 90,4% | 94,3% | 80,6% |
| YOLO26 reduzido | 87,8% | 91,2% | 95,0% | 80,6% |

### Métricas por tile ("o tile tem faixa?")

Critério do Estudo 1 do [levantamento](levantamento_projetos.md): um tile conta como
positivo se tiver ao menos uma detecção acima do limiar. Formato: P / R / F1.

| Treino | Limiar 0,10 | Limiar 0,25 | Limiar 0,50 |
| :--- | :--- | :--- | :--- |
| YOLO11 original (auto) | 65,2 / 99,4 / 78,7 | 74,5 / 98,2 / 84,7 | 82,0 / 97,0 / 88,8 |
| YOLO11 enriquecido (auto/MuSGD) | 65,7 / 99,4 / 79,1 | 71,6 / 98,2 / 82,8 | 78,8 / 97,6 / 87,2 |
| YOLO11 enriquecido (AdamW) | 66,4 / 100 / 79,8 | 74,4 / 99,4 / 85,1 | 83,5 / 98,8 / 90,5 |
| YOLO11 original, `dfl` 1,5 | 67,4 / 99,4 / 80,3 | 74,5 / 98,2 / 84,7 | 83,6 / 96,3 / 89,5 |
| YOLO11 enriquecido, `dfl` 1,5 | 74,3 / 98,8 / 84,8 | 79,0 / 98,8 / 87,8 | 83,9 / 98,2 / 90,5 |
| YOLO11 reduzido (AdamW) | 71,7 / 98,8 / 83,1 | 77,8 / 98,2 / 86,8 | 82,5 / 97,6 / 89,4 |
| YOLO26 original (auto) | 71,6 / 100 / 83,5 | 78,0 / 99,4 / 87,4 | 85,4 / 96,3 / 90,5 |
| YOLO26 enriquecido (auto/MuSGD) | 80,4 / 100 / 89,1 | 86,7 / 99,4 / 92,6 | 91,0 / 98,8 / 94,7 |
| **YOLO26 enriquecido (AdamW)** | 86,8 / 100 / **92,9** | 89,6 / 99,4 / **94,2** | 91,5 / 98,8 / **95,0** |
| YOLO26 grad | 81,3 / 98,2 / 89,0 | 86,0 / 97,6 / 91,4 | 91,1 / 93,3 / 92,2 |
| YOLO26 rot | 72,8 / 99,4 / 84,0 | 81,9 / 99,4 / 89,8 | 87,9 / 97,0 / 92,2 |
| YOLO26 reduzido | 78,9 / 100 / 88,2 | 82,2 / 98,8 / 89,8 | 89,3 / 96,3 / 92,7 |

### Controle: mesmo número de passos

Para separar "imagens novas" de "treinar mais", três treinos do YOLO26 (AdamW, seed 0)
receberam o **mesmo orçamento do enriquecido completo, cerca de 10,4 mil iterações**.
Épocas, `patience`, `close_mosaic` e `warmup_epochs` foram escalados para equivaler, em
iterações, aos 100 / 30 / 10 / 3 do enriquecido.

| Treino | Dataset | Épocas | Paciência | Iterações | Melhor época | Tempo (T4) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ctl_y26_orig_10k` | original (1×) | 578 | 173 | 10.404 | 458 | 103 min |
| `ctl_y26_grad_10k` | grad (2×) | 297 | 89 | 10.395 | 202 | ~100 min¹ |
| `ctl_y26_reduzido_10k` | reduzido (4×) | 149 | 45 | 10.430 | 120 | 93 min |
| `ab_y26_enriq_adamw` | enriquecido (6×) | 100 | 30 | 10.400 | 87 | ~90 min¹ |

¹ Interrompido por queda do Colab e retomado do checkpoint; tempo total estimado.

| Treino (mesmas ~10,4 mil iterações) | Precisão | Recall | mAP50 | mAP50-95 | Tile 0,10 (P / R / F1) | Tile 0,25 (P / R / F1) | Tile 0,50 (P / R / F1) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| original | 88,4% | 94,4% | 95,3% | 82,4% | 80,7 / 99,4 / 89,1 | 85,3 / 98,8 / 91,5 | 89,3 / 97,0 / 93,0 |
| grad | **89,2%** | 92,2% | 95,1% | 82,4% | 78,9 / 100 / 88,2 | 84,4 / 98,8 / 91,0 | 87,6 / 98,8 / 92,8 |
| reduzido (rotações + gradiente) | 88,5% | 95,2% | 95,4% | 82,7% | 82,4 / 100 / 90,4 | 85,9 / 100 / 92,4 | 89,5 / 98,8 / 93,9 |
| **enriquecido completo** | 88,4% | **96,2%** | **96,2%** | **83,7%** | 86,8 / 100 / **92,9** | 89,6 / 99,4 / **94,2** | 91,5 / 98,8 / **95,0** |

Para comparação, o YOLO26 com o dataset original e só 100 épocas (1,8 mil iterações)
teve 79,4% de mAP50-95 e 87,4% de F1 por tile (limiar 0,25).

### Efeito isolado de cada fator

Diferença em mAP50-95 e em F1 por tile (limiar 0,25), em pontos percentuais:

| Fator | Comparação | YOLO11 | YOLO26 |
| :--- | :--- | :--- | :--- |
| Otimizador | enriquecido MuSGD → AdamW | +0,7 / +2,3 | +1,1 / +1,6 |
| `dfl` 12 → 1,5 | original | +0,2 / 0,0 | — |
| `dfl` 12 → 1,5 | enriquecido | +0,4 / +2,7 | — |
| Enriquecimento completo, mesmas épocas | original (1,8 mil it.) → enriquecido (10,4 mil it.) | +2,8 / +0,4 | +4,3 / +6,8 |
| **Só treinar mais** | original 1,8 mil → 10,4 mil iterações | — | **+3,0 / +4,1** |
| Só gradiente, mesmas iterações | original → grad | — | 0,0 / −0,5 |
| Rotações + gradiente, mesmas iterações | original → reduzido | — | +0,2 / +0,9 |
| **Enriquecimento completo, mesmas iterações** | original → enriquecido | — | **+1,3 / +2,7** |

## Análise

### 1. O otimizador explicava a queda de precisão do YOLO11

Com o `auto`, o YOLO11 enriquecido perdia precisão (87,5% → 84,5%) e F1 por tile. Com
AdamW fixo, essa perda quase some. O F1 por tile passa a ficar igual ou acima do original
(85,1% contra 84,7% no limiar 0,25; 90,5% contra 88,8% no 0,50), e o mAP50-95 sobe mais
(82,1% contra 81,4%). O MuSGD com lr 0,01, escolhido automaticamente, era pior para este
dataset nos dois modelos. **Conclusão: fixar `optimizer=AdamW` em todos os treinos.**

### 2. O `dfl=12` não era o problema

Trocar o `dfl` do DAN058 (12) pelo padrão (1,5) no YOLO11 mudou o mAP50-95 em no máximo
0,4 pp. No dataset enriquecido, aumentou o recall e baixou a precisão, com F1 por tile um
pouco melhor. O efeito é pequeno e está dentro da variação esperada entre treinos. Não
explica a diferença entre YOLO11 e YOLO26.

### 3. Por que o *augmentation* offline muda o resultado, se parte dele é redundante

O controle de mesmo número de passos responde: o ganho do enriquecimento tem **duas
partes de tamanhos bem diferentes**.

1. **A maior parte é treinar mais (cerca de 70%).** O dataset 6× maior, com as mesmas 100
   épocas, faz 6× mais atualizações de peso. Dando ao dataset original o mesmo número de
   iterações (578 épocas), o mAP50-95 do YOLO26 sobe de 79,4% para 82,4%, sem nenhuma
   imagem nova. Isso responde à pergunta da redundância: grande parte do efeito não vem do
   conteúdo das cópias. Os 100 épocas da Tabela 1 do DAN058 eram pouco para um dataset de
   1106 tiles, porque o melhor resultado do original longo só veio na época 458.
2. **O restante (cerca de 30%) vem do conteúdo, e só o pacote completo trouxe.** Com as
   mesmas iterações, o enriquecido completo ainda ficou à frente do original em todas as
   métricas: +1,3 pp de mAP50-95, +1,8 pp de recall, +2,7 pp de F1 por tile no limiar
   0,25 e +6,1 pp de precisão por tile no limiar 0,10. Os subconjuntos quase não se
   diferenciaram do original (gradiente: 0,0 pp; rotações + gradiente: +0,2 pp).
3. **O `auto` troca de otimizador**, visto no item 1. Com dataset grande o bastante, ele
   passa para o MuSGD, que piorou a precisão. Isso explica por que o enriquecimento
   parecia "piorar" o YOLO11 na primeira rodada.

Por que o pacote completo funciona melhor que as partes, se o online já espelha? Uma
hipótese: com 10 mil iterações, cada tile do original é visto cerca de 580 vezes, e cada
tile do enriquecido cerca de 100 vezes, em 6 versões. Combinadas com o *augmentation*
online, as cópias geram mais variações diferentes. Por exemplo, uma rotação de 90° seguida
do espelhamento online vira uma transposição, e o mosaico passa a juntar tiles com
orientações e iluminações variadas. Com menos repetição da mesma imagem, o modelo decora
menos. O experimento mostra o efeito, mas não isola esse mecanismo.

### 4. O que cada transformação faz de fato

* **Gradiente de iluminação sozinho: sem ganho próprio.** Na rodada de 100 épocas ele
  parecia o melhor custo-benefício (F1 por tile de 87,4% para 91,4%), mas com as mesmas
  iterações empatou com o original (82,4% de mAP50-95; F1 91,0% × 91,5%). **O ganho
  observado antes vinha de treinar mais**, não da variante em si. Isso corrige a
  conclusão da versão anterior deste documento.
* **Rotações de 90°/270° + gradiente: ganho pequeno**, +0,2 pp de mAP50-95 e +0,9 pp de F1
  por tile. Está dentro do ruído de uma seed.
* **Pacote completo (espelhamentos + rotações + fotométrica sorteada): o único com ganho
  claro** sobre o original de mesmo orçamento, consistente em todas as métricas. Não dá
  para atribuir o ganho a uma transformação específica, só ao conjunto.
* **Brilho/contraste e gamma:** não foram testados isoladamente. Entram só no pacote
  completo, sorteados junto com o gradiente.

### 5. YOLO11 × YOLO26

* **Com o dataset original, os dois empatam** (mAP50-95 79,3% × 79,4%). O YOLO26 tem
  F1 por tile melhor (87,4% × 84,7%).
* **Com o enriquecimento, o YOLO26 aproveita mais.** O enriquecido completo deu +4,3 pp de
  mAP50-95 no YOLO26 e +2,8 pp no YOLO11. Na precisão por tile a diferença é maior: +11,6 pp
  no YOLO26 e praticamente zero no YOLO11 (limiar 0,25). A hipótese é que a perda de ângulo
  própria do YOLO26 tire mais proveito de orientações novas, mas o experimento não isola
  essa causa, e os controles de passos foram feitos só no YOLO26.
* **O YOLO26 é mais leve:** 8% menos parâmetros, 15% menos GFLOPs e inferência um pouco
  mais rápida (1,4 ms × 1,6 ms por tile na T4), com o mesmo NMS.

## Conclusão

A melhor configuração é a da seção [Configuração recomendada](#configuração-recomendada):
**YOLO26n-obb + dataset enriquecido completo + AdamW fixo + cerca de 10 mil iterações.**

* **mAP50-95 de 83,7%** (DAN058: cerca de 72%, com um modelo 25× maior);
* **recall de 96,2%** por caixa e **F1 por tile de 94,2%** (precisão 89,6%, recall 99,4%,
  limiar 0,25), o que reduz o trabalho de validação manual.

Sobre o *augmentation* offline:

| Transformação | Recomendação |
| :--- | :--- |
| Pacote completo (espelhamentos + rotações 90°/270° + fotométrica sorteada) | **Usar.** Único com ganho claro além de treinar mais: +1,3 pp de mAP50-95 e +2,7 pp de F1 por tile com as mesmas iterações. |
| Gradiente sozinho | **Não usar isolado.** Com o mesmo orçamento, empatou com o original. |
| Rotações + gradiente, sem espelhamentos | **Não compensa.** Ganho dentro do ruído; o pacote completo é melhor e custa o mesmo tempo de GPU. |
| Sem *augmentation* offline | **Alternativa sem disco extra:** treinar o original por cerca de 580 épocas (10 mil iterações) chega a 82,4% de mAP50-95, 1,3 pp abaixo do recomendado. |

Com o mesmo número de iterações, o enriquecido não custa mais tempo de GPU que o
original (cerca de 90 a 100 min na T4 nos dois casos). O custo extra é só de disco
(cerca de 700 MB de cópias) e da geração do dataset (poucos minutos).

**Limitação:** uma seed por configuração. A vantagem do pacote completo sobre o original de
mesmo orçamento (+1,3 pp de mAP50-95) é pequena, mas aparece em todas as métricas e
limiares. As diferenças entre os subconjuntos (≤ 0,3 pp) devem ser tratadas como empate.

## Próximos passos sugeridos

* Repetir a configuração recomendada e o original de 10 mil iterações com 2 ou 3 seeds,
  para confirmar a margem de 1,3 pp.
* Testar o pacote completo sem os espelhamentos e sem a variante fotométrica, com 10 mil
  iterações, para saber qual parte do conjunto carrega o ganho.
* Testar orçamentos maiores (15 a 20 mil iterações): o original longo só atingiu o melhor
  resultado na época 458 de 578, o que sugere margem para treinar mais.
* Incluir **negativos difíceis** (áreas zebradas, telhados listrados, vagas), a principal
  fonte de falsos positivos restante.
* Avaliar o YOLO26 com a cabeça sem NMS (`nms=False`) e tamanhos maiores (`s`, `m`).
* Rodar o modelo recomendado no bloco F14–F15 (área não vista) para medir o desempenho em
  ortofoto inteira.

## Como reproduzir

```bash
# datasets (seed 0; o original é gerado junto em todas as chamadas)
python -m scripts.transformacao.enriquecer_dataset
python -m scripts.transformacao.enriquecer_dataset --nome crosswalk_grad --geometricas --fotometricas gradiente
python -m scripts.transformacao.enriquecer_dataset --nome crosswalk_rot --geometricas rot90 rot270 --sem-foto
python -m scripts.transformacao.enriquecer_dataset --nome crosswalk_reduzido --geometricas rot90 rot270 --fotometricas gradiente
python -m scripts.transformacao.visualizar_labels

# treino (exemplo: configuração recomendada)
python -m scripts.treino.treinar --data data/processed/crosswalk_enriquecido/data.yaml \
    --name ab_y26_enriq_adamw --model yolo26n-obb.pt --batch 64 --cache ram \
    --set optimizer=AdamW lr0=0.002 momentum=0.9 warmup_bias_lr=0.0

# controle de mesmo número de passos (exemplo: original com ~10,4 mil iterações)
python -m scripts.treino.treinar --data data/processed/crosswalk_original/data.yaml \
    --name ctl_y26_orig_10k --model yolo26n-obb.pt --epochs 578 --batch 64 --cache ram \
    --set optimizer=AdamW lr0=0.002 momentum=0.9 warmup_bias_lr=0.0 patience=173 close_mosaic=58 warmup_epochs=17

# avaliação e grade de previsões
python -m scripts.treino.avaliar runs/obb/*/weights/best.pt --saida data/reports/comparacao_ablacao.json
python -m scripts.treino.prever runs/obb/baseline/weights/best.pt runs/obb/ab_y26_enriq_adamw/weights/best.pt
```

No Colab foram usados `--batch 64 --workers 2 --cache ram`. As filas de treino
(`ablacao.sh` e `controles_v2.sh`) pulam treinos concluídos e retomam os interrompidos; a
`controles_v2.sh` também nunca sobrescreve um treino cujo checkpoint não possa ser lido.
Pesos e logs (`logs_ablacao/`, `logs_controles/`) ficam fora do repositório;
`comparacao_ablacao.json` e `comparacao_controles.json` estão em `data/reports/`.

## Referências

* Relatório DAN058: Identificação de faixas de pedestre utilizando ortofotos (IPPUC, 2025).
* [Levantamento de Estudos e Projetos Existentes](levantamento_projetos.md), Estudos 1, 2 e 3.
* BERRIEL, R. F. et al. Deep Learning-Based Large-Scale Automatic Satellite Crosswalk
  Classification. *IEEE Geoscience and Remote Sensing Letters*, 2017. Disponível em:
  https://ieeexplore.ieee.org/document/7979607.
* Ultralytics YOLO26. Disponível em: https://docs.ultralytics.com/models/yolo26/.
* Ultralytics YOLO11 OBB. Disponível em: https://docs.ultralytics.com/tasks/obb/.
* Ultralytics, *data augmentation*. Disponível em:
  https://docs.ultralytics.com/guides/yolo-data-augmentation/.
