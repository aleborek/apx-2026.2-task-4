# Comparação: YOLO11 vs. YOLO26 na detecção de faixas de pedestres

Relatório do experimento que compara o YOLO11 com o YOLO26, versão
mais nova da Ultralytics. Os testes são os mesmos da
[comparação de *data augmentation*](comparacao_data_augmentation.md): cada modelo foi
treinado com o dataset original e com o dataset enriquecido.

Data: setembro de 2026.

## Do que se trata

O YOLO26 traz mudanças de arquitetura voltadas a modelos leves:

* **cabeça sem NMS (*end-to-end*)**: uma segunda cabeça, treinada junto com a
  tradicional, já entrega as detecções finais, sem a etapa de supressão de duplicatas.
  **Neste experimento ela não foi usada**; ver [Uso de NMS](#uso-de-nms);
* **sem DFL** (*Distribution Focal Loss*) na regressão das caixas;
* **perda de ângulo própria** para caixas orientadas (OBB).

A pergunta do experimento: **trocar o YOLO11 pelo YOLO26 melhora a detecção de faixas?**

## Configuração

| | YOLO11 | YOLO26 |
|---|---|---|
| Modelo | `yolo11n-obb` | `yolo26n-obb` |
| Parâmetros | 2,65 M | 2,45 M |
| Custo | 6,6 GFLOPs | 5,6 GFLOPs |
| Dataset | original (1106 tiles) e enriquecido (6636 tiles) | Idem |
| Validação | 393 tiles (164 positivos, 229 negativos), 269 faixas | Idem |
| Hiperparâmetros | Tabela 1 do DAN058, até 100 épocas, `patience=30` | Idem |
| Hardware | Google Colab, Tesla T4, *batch* 64 | Idem |

O dataset enriquecido e as variantes geradas (espelhamentos, rotações de 90°/270° e uma
variante fotométrica) estão descritos na
[comparação de *data augmentation*](comparacao_data_augmentation.md#variantes-geradas-offline).

O hiperparâmetro `dfl=12` da tabela do DAN058 não se aplica ao YOLO26, que não usa DFL.

### Uso de NMS

**Os dois modelos foram avaliados com NMS.** Isso foi conferido no código do Ultralytics
8.4.163 (a versão usada no Colab) e com um teste de predição:

* o parâmetro `nms` tem padrão `None`, que significa "NMS externo";
* a cabeça sem NMS do YOLO26 só é ativada com `nms=False`, que não foi passado em nenhum
  treino, validação ou predição;
* no treino, o YOLO26 otimiza as duas cabeças juntas (`E2ELoss`), então a cabeça sem NMS
  existe nos pesos, mas as métricas deste relatório vêm da cabeça tradicional + NMS.

A comparação entre YOLO11 e YOLO26 é, portanto, justa nesse ponto: os dois usam o mesmo
pós-processamento. Medir o YOLO26 com `nms=False` fica como próximo passo.
Os demais parâmetros são idênticos.

### Épocas executadas

A parada antecipada (*early stopping*) encerra o treino quando o modelo passa 30 épocas
sem melhorar. O peso salvo (`best.pt`) é sempre o da melhor época.

| Treino | Épocas executadas | Melhor época | Tempo (T4) |
| :--- | :--- | :--- | :--- |
| YOLO11 original | 100 | 89 | 17 min |
| YOLO11 enriquecido | 79 (parada antecipada) | 49 | 70 min |
| YOLO26 original | 100 | 98 | 19 min |
| YOLO26 enriquecido | 94 (parada antecipada) | 64 | 91 min |

## Resultados

### Métricas de detecção (por caixa)

| Métrica | YOLO11 original | YOLO11 enriquecido | YOLO26 original | YOLO26 enriquecido |
| :--- | :--- | :--- | :--- | :--- |
| Precisão | 87,5% | 84,5% | 84,8% | **91,9%** |
| Recall | **91,4%** | 91,2% | 89,0% | 90,3% |
| mAP50 | 94,5% | 94,5% | 93,8% | **95,4%** |
| mAP50-95 | 79,3% | 81,4% | 79,4% | **82,6%** |

### Métricas por tile ("o tile tem faixa?")

Mesmo critério do Estudo 1 do [levantamento](levantamento_projetos.md): um tile conta
como positivo se tiver ao menos uma detecção acima do limiar. Formato: P / R / F1.

| Limiar | YOLO11 original | YOLO11 enriquecido | YOLO26 original | YOLO26 enriquecido |
| :--- | :--- | :--- | :--- | :--- |
| 0,10 | 65,2 / 99,4 / 78,7 | 65,7 / 99,4 / 79,1 | 71,6 / 100 / 83,5 | 80,4 / 100 / **89,1** |
| 0,25 | 74,5 / 98,2 / 84,7 | 71,6 / 98,2 / 82,8 | 78,0 / 99,4 / 87,4 | 86,7 / 99,4 / **92,6** |
| 0,50 | 82,0 / 97,0 / 88,8 | 78,8 / 97,6 / 87,2 | 85,4 / 96,3 / 90,5 | 91,0 / 98,8 / **94,7** |

### Velocidade de inferência

Tempo por imagem de 256×256 na validação (T4):

| Modelo | Inferência | Pós-processamento |
| :--- | :--- | :--- |
| YOLO11n-obb | 1,6–1,7 ms | 2,2–3,0 ms |
| YOLO26n-obb | 1,4 ms | 1,6–2,0 ms |

## Análise

1. **O YOLO26 com dataset enriquecido foi o melhor em quase tudo.** Ele liderou precisão,
   mAP50, mAP50-95 e todas as métricas por tile. A única exceção foi o recall por caixa,
   em que o YOLO11 original ficou 1,1 pp acima.
2. **Os falsos positivos caíram.** O ponto fraco do YOLO11 eram os tiles sem faixa
   marcados como positivos (áreas zebradas e marcações diagonais). Com o limiar de 0,25,
   a precisão por tile subiu de 74,5% (YOLO11 original) para 86,7% (YOLO26 enriquecido),
   sem perder recall (99,4%). Em uma validação com 229 tiles negativos, essa é a diferença
   mais relevante para a validação manual, que anteriormente precisou-se descartar mais de 2.000
   falsos positivos.
3. **O enriquecimento funcionou melhor no YOLO26.** No YOLO11, o dataset enriquecido
   melhorou o mAP50-95 mas piorou a precisão. No YOLO26, melhorou todas as métricas: +7,1 pp
   de precisão, +1,6 pp de mAP50 e +3,2 pp de mAP50-95. Uma hipótese é que a perda de
   ângulo própria do YOLO26 aproveite melhor as rotações de 90°/270° do dataset
   enriquecido. O experimento não isola essa causa.
4. **Com o dataset original, os dois modelos empatam.** O YOLO26 original tem mAP50-95
   praticamente igual (79,4% contra 79,3%) e melhor F1 por tile, com recall por caixa um
   pouco menor. A vantagem clara do YOLO26 só aparece com o dataset enriquecido.
5. **O YOLO26 é mais leve e mais rápido.** Tem cerca de 8% menos parâmetros, 15% menos
   GFLOPs e inferência um pouco mais rápida, mesmo usando NMS como o YOLO11. Isso
   importa na inferência sobre a cidade inteira. Com a cabeça sem NMS (`nms=False`), o
   pós-processamento poderia ficar ainda mais simples, mas isso não foi medido. O treino, por outro lado, foi um
   pouco mais demorado (91 min contra 70 min no enriquecido, em parte porque rodou mais
   épocas antes da parada).

## Conclusão

A combinação **YOLO26n-obb + dataset enriquecido** é a mais indicada para seguir com a
detecção de faixas de pedestres:

* **mAP50-95 de 82,6%**, contra cerca de 72% do DAN058 com o modelo `x`, muito maior;
* **precisão por tile de 91% com recall de 98,8%** (limiar 0,5), o que reduz o trabalho
  de validação manual;
* **modelo menor e mais rápido** que o YOLO11 equivalente.

Os resultados vêm de **uma execução por configuração**. As diferenças do YOLO26
enriquecido para os demais (de 5 a 10 pp na precisão por tile) são maiores que as
observadas no primeiro experimento, mas vale confirmar com mais *seeds* antes de
fechar a escolha.

## Próximos passos sugeridos

* Repetir o YOLO26 enriquecido com 2 ou 3 *seeds* para confirmar a vantagem.
* Avaliar o YOLO26 com a cabeça sem NMS (`nms=False`) e comparar métricas e tempo.
* Testar tamanhos maiores do YOLO26 (`s`, `m`) no Colab, já que a T4 comporta.
* Incluir **negativos difíceis** (áreas zebradas, vagas, marcações diagonais) no treino,
  a principal fonte de falsos positivos restante.
* Rodar o modelo escolhido sobre uma ortofoto inteira da área piloto para medir o tempo
  real de inferência.

## Como reproduzir

Os mesmos scripts da [comparação anterior](comparacao_data_augmentation.md#como-reproduzir),
trocando o modelo com `--model`:

```bash
python -m scripts.treino.treinar --data data/processed/crosswalk_original/data.yaml --name yolo26_baseline --model yolo26n-obb.pt
python -m scripts.treino.treinar --data data/processed/crosswalk_enriquecido/data.yaml --name yolo26_enriquecido --model yolo26n-obb.pt
python -m scripts.treino.avaliar runs/obb/{baseline,enriquecido,yolo26_baseline,yolo26_enriquecido}/weights/best.pt
python -m scripts.treino.prever runs/obb/{baseline,enriquecido,yolo26_baseline,yolo26_enriquecido}/weights/best.pt
```

No Colab (Tesla T4) foram usados `--batch 64 --workers 2 --cache ram`. Os pesos dos quatro
modelos (`runs/obb/*/weights/best.pt`), o `comparacao_yolo11_yolo26.json` e a grade
`previsoes_yolo11_yolo26.png` estão em `data/reports/`.

## Referências

* Relatório DAN058: Identificação de faixas de pedestre utilizando ortofotos (IPPUC, 2025).
* [Comparação: baseline vs. dataset enriquecido](comparacao_data_augmentation.md).
* [Levantamento de Estudos e Projetos Existentes](levantamento_projetos.md), Estudo 1.
* Ultralytics YOLO26. Disponível em: https://docs.ultralytics.com/models/yolo26/.
* Ultralytics YOLO11 OBB. Disponível em: https://docs.ultralytics.com/tasks/obb/.
