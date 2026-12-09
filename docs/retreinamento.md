# Retreinamento do detector à medida que entram novas detecções

Este documento descreve como o detector de sinalização é retreinado quando entram novas folhas
anotadas ou detecções revisadas. Também registra a linha de base atual, que serve de comparação.
O dataset é o descrito em [dataset_sinalizacao.md](dataset_sinalizacao.md).

## Ciclo

```mermaid
flowchart LR
    A[Folhas anotadas e revisadas] --> B[montar_dataset]
    B --> C[filtrar_classes]
    C --> D{Re-tunar?}
    D -- sim --> E[tunar]
    D -- não --> F[treinar]
    E --> F
    F --> G[figuras: métricas no teste]
    G --> H{Melhor que o modelo atual?}
    H -- sim --> I[Novo modelo atual]
    H -- não --> F
    I --> J[revisao_fp nas folhas]
    J --> K[Revisão no X-AnyLabeling]
    K --> A
```

1. **Entrada de dados.**
   - Uma folha nova entra no dataset quando é anotada, revisada por outra pessoa e marcada na
     seção "Revisão" do README da pasta de anotação.
   - As detecções do modelo só entram depois de conferidas por uma pessoa. O modelo nunca
     anota sozinho.
2. **Detecções novas (`revisao_fp`).** O modelo atual roda em todos os tiles e separa dois
   casos:
   - tiles sem anotação que receberam alguma detecção;
   - tiles anotados com uma detecção (confiança ≥ 0,5) que não cruza nenhuma caixa.

   Cada caso sai com um JSON do X-AnyLabeling, em que as caixas do modelo estão marcadas com
   `description: modelo <conf>`. O revisor apaga o que é erro e ajusta o que é marca real.
   Depois:
   - o tile que ficou com marca vai para a pasta da folha e sai de `no/`;
   - o tile que ficou sem marca continua em `no/`, como negativo confirmado.
3. **Remontar o dataset.**
   - Os comandos são `montar_dataset` e `filtrar_classes`, com as classes do detector.
   - Quando a lista de folhas muda, o sorteio dos blocos muda e o teste também.
4. **Retreinar.**
   - Por padrão, o treino parte dos pesos pré-treinados (`yolo26n-obb.pt`) e usa os
     hiperparâmetros da última busca (tabela abaixo).
   - Treinar a partir do modelo anterior fica só como comparação: ele já viu tiles que, no
     novo sorteio, podem ter ido para o teste.
5. **Comparar no mesmo teste.**
   - O teste mudou, então o número antigo não serve de referência. Rode `figuras` com o
     modelo atual e com o novo no teste novo.
   - O novo modelo substitui o atual se o mAP50-95 de `ftp-1` não cair mais que 0,01 (o ruído
     entre épocas) e o geral subir, ou se cair o número de tiles negativos com detecção.

## Quando refazer a busca de hiperparâmetros

A busca custa cerca de 40 treinos curtos, por isso não é repetida a cada retreino. Ela é
refeita quando:

- entra uma classe nova, como `mae` ou `mcc`;
- o número de tiles com marca no treino cresce mais de 50% desde a última busca;
- muda o tamanho do tile ou a resolução da ortofoto.

## Quando incluir `mae` e `mcc`

Hoje há 36 e 37 instâncias de treino, respectivamente. `mac`, com 182, chegou a 0,716 de
mAP50-95 no teste. Como referência, cada classe entra no detector quando passa de ~150
instâncias no treino. Antes disso, a marca fica como fundo, já que o `filtrar_classes` tira a
caixa.

## Configuração atual (3 classes: ftp-1, mac, pare)

Busca com `model.tune` (evolução genética): 40 tentativas de 22 épocas a 512 px. O fitness é
o mAP50-95 da validação. A melhor tentativa (24) chegou a 0,798, contra 0,787 da configuração
inicial.

| Parâmetro | Valor | Parâmetro | Valor |
| :--- | ---: | :--- | ---: |
| modelo | yolo26n-obb | imgsz | 512 |
| épocas | 221 (~10,4 mil iterações) | batch | 64 |
| optimizer | AdamW | lr0 / lrf | 0,001 / 0,01 |
| momentum | 0,872 | weight_decay | 0,00083 |
| warmup_epochs | 6,63 | close_mosaic | 22 |
| box / cls | 7,91 / 0,364 | degrees | 0 |
| hsv_h / hsv_s / hsv_v | 0,029 / 0,403 / 0,9 | translate / scale / shear | 0,073 / 0,009 / 4,80 |
| flipud / fliplr | 0,473 / 0,652 | mosaic / mixup / copy_paste | 0,776 / 0,587 / 0,188 |

A busca removeu a rotação (`degrees` 0) e a variação de escala, e aumentou o espelhamento e o
mixup.

## Linha de base

O treino parou por *early stopping* (patience 66) na época 191. A melhor época de validação
foi a 125.

| | Validação | Teste |
| :--- | ---: | ---: |
| Precisão | 0,965 | 0,894 |
| Revocação | 0,928 | 0,936 |
| mAP50 | 0,977 | 0,939 |
| mAP50-95 | 0,824 | 0,771 |

| Classe (teste) | Instâncias | Precisão | Revocação | mAP50-95 |
| :--- | ---: | ---: | ---: | ---: |
| ftp-1 | 208 | 0,92 | 0,96 | 0,828 |
| mac | 45 | 0,89 | 0,98 | 0,716 |
| pare | 32 | 0,87 | 0,87 | 0,770 |

- Por tile, só 2 dos 121 tiles de teste com marca ficaram sem detecção.
- O erro mais comum é o falso positivo: 17 dos 455 tiles sem marca receberam detecção, quase
  sempre `ftp-1` com confiança entre 0,7 e 0,9.
- Na primeira rodada do `revisao_fp`, sobre os 4.157 tiles, saíram 223 para revisão: 104
  negativos com detecção e 119 com marca extra. A maior parte está nas folhas H10 e H11, o que
  indica faixas reais sem anotação. Essa revisão é a primeira volta do ciclo.
- O `last.pt` foi melhor no teste que o `best.pt` (mAP50-95 de 0,784 contra 0,771). A
  validação oscila ±0,01 entre épocas, e o *early stopping* corta as épocas finais sem mosaico.
  Nos retreinos, use patience maior que o número de épocas e compare os dois pesos.

## Comandos

```bash
pip install -r requirements.txt

python -m scripts.transformacao.montar_dataset --origem <pasta tiles_mask_filter> --saida dataset_sinalizacao
python -m scripts.transformacao.filtrar_classes --entrada dataset_sinalizacao --saida dataset_3cls --classes ftp-1 mac pare

# busca (só quando necessário); --epocas-ref escala warmup, close_mosaic e patience
python -m scripts.treino.tunar --data dataset_3cls/data.yaml --name tune_3cls --model yolo26n-obb.pt \
    --epochs 22 --epocas-ref 221 --imgsz 512 --batch 64 --iterations 40
python -m scripts.treino.tunar --resumo runs/obb/tune_3cls

python -m scripts.treino.treinar --data dataset_3cls/data.yaml --name treino_3cls --model yolo26n-obb.pt \
    --epochs 221 --batch 64 --workers 8 --set optimizer=AdamW warmup_bias_lr=0.0 imgsz=512 \
    warmup_epochs=6.63 close_mosaic=22 patience=300 lr0=0.001 lrf=0.01 momentum=0.87171 \
    weight_decay=0.00083 box=7.90735 cls=0.36381 hsv_h=0.02863 hsv_s=0.40272 hsv_v=0.9 degrees=0.0 \
    translate=0.07308 scale=0.00891 shear=4.79511 flipud=0.47311 fliplr=0.65189 mosaic=0.77612 \
    mixup=0.58702 copy_paste=0.18836

# métricas no teste, curvas e exemplos (repetir com --pesos last.pt e com o modelo anterior)
python -m scripts.treino.figuras --run runs/obb/treino_3cls --tune runs/obb/tune_3cls \
    --data dataset_3cls/data.yaml --saida apresentacao/treino_3cls

# tiles para revisão (usar o dataset com todas as classes)
python -m scripts.utils.revisao_fp --pesos runs/obb/treino_3cls/weights/best.pt \
    --dataset dataset_sinalizacao --saida revisao_fp
```

## Cuidados

- O `--resume` herda o `workers` do checkpoint. Um run iniciado com `--workers 1` continua
  lento mesmo numa máquina com mais CPUs.
- Faça a predição em lotes. Passar a lista inteira de tiles num único `predict` esgota a
  memória da GPU, e o `revisao_fp` já divide em blocos de 32.
- Não use `--fraction` para testes rápidos neste dataset. A lista de imagens é ordenada, e
  `negative/` vem antes de `positive/`.
