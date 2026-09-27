# Comparação: baseline vs. dataset enriquecido por *data augmentation*

Relatório do experimento que compara o treino do detector de faixas de pedestres
com o dataset original do relatorio do ippuc e com uma versão enriquecida por *data augmentation*
offline, técnica vista nos estudos do [levantamento de projetos](levantamento_projetos.md).

Data: setembro de 2026.

## Do que se trata

O Estudo 3 (Berriel et al.) aumenta o dataset com espelhamentos. A síntese do
levantamento (item 4) aponta que sombras e pinturas desgastadas foram a principal
causa de falsos negativos nos quatro estudos e recomenda *data augmentation* focado em
contraste e iluminação. A pergunta do experimento: **popular o dataset com cópias
transformadas das imagens melhora o modelo?**

## Dataset

Foi usado o `dataset_ready` do projeto DAN058 (`Relatorio_final_DAN058.pdf`), que já
chega pré-processado:

| Item | Situação |
|---|---|
| Máscara de arruamento | Aplicada (áreas fora da via em preto) |
| Recorte | Tiles de 256×256 RGB (4 tiles de borda menores) |
| Anotação | YOLO-OBB (caixas orientadas), 1 classe `crosswalk` |
| Treino | 1106 tiles (840 positivos, 266 negativos) |
| Validação | 393 tiles (164 positivos, 229 negativos), 269 faixas |

Ajustes necessários: o `data.yaml` original apontava para um caminho do Windows e os
arquivos `.cache` e `Thumbs.db` eram lixo. Os scripts geram um `data.yaml` próprio sem
alterar o `dataset_ready`.

## Abordagens comparadas

| | Baseline | Enriquecido |
|---|---|---|
| Treino | 1106 tiles originais | 6636 tiles (originais + 5 variantes de cada) |
| Validação | Mesma (393 tiles) | Mesma (393 tiles) |
| Modelo | `yolo11n-obb` | `yolo11n-obb` |
| Hiperparâmetros | Tabela 1 do DAN058, até 100 épocas | Idem |
| Épocas executadas | 100 (melhor: 89), 17 min | 79 (melhor: 49, parada antecipada), 70 min |

### Variantes geradas (offline)

Para cada tile de treino, positivo ou negativo:

* **Geométricas** (as caixas OBB são transformadas junto):
  * espelhamento horizontal;
  * espelhamento vertical;
  * rotação de 90°;
  * rotação de 270°.
* **Fotométrica**: uma variante sorteada entre:
  * brilho/contraste;
  * gamma;
  * **gradiente linear de iluminação** em direção aleatória, simulando sombra.

  Todas são multiplicativas, então a máscara preta continua preta.

A conferência visual das caixas transformadas foi feita com
`scripts/transformacao/visualizar_labels.py`.

Nos dois experimentos continua ativo o *augmentation* online do Ultralytics (flips,
rotação de até 10°, HSV, mosaic, mixup), com os mesmos parâmetros do relatorio. A
diferença está só no conjunto de treino.

## Resultados

Treino e avaliação no Google Colab (GPU Tesla T4), com a mesma validação para os dois.

### Métricas de detecção (por caixa)

| Métrica | Baseline | Enriquecido | Diferença |
| :--- | :--- | :--- | :--- |
| Precisão | **87,5%** | 84,5% | −3,0 pp |
| Recall | **91,4%** | 91,2% | −0,2 pp |
| mAP50 | **94,5%** | **94,5%** | 0 |
| mAP50-95 | 79,3% | **81,4%** | +2,1 pp |

### Métricas por tile ("o tile tem faixa?")

Mesmo critério do Estudo 1: um tile conta como positivo se tiver ao menos uma detecção
acima do limiar de confiança.

| Limiar | Baseline P / R / F1 | Enriquecido P / R / F1 |
| :--- | :--- | :--- |
| 0,10 | 65,2% / 99,4% / 78,7% | 65,7% / 99,4% / **79,1%** |
| 0,25 | 74,5% / 98,2% / **84,7%** | 71,6% / 98,2% / 82,8% |
| 0,50 | 82,0% / 97,0% / **88,8%** | 78,8% / 97,6% / 87,2% |

### Referências

* **Relatorio do Ippuc** (`yolo11x-obb`, mesmo dataset): mAP50-95 de aproximadamente 0,72. Os dois
  modelos deste experimento, bem menores (`n`, 2,6 M de parâmetros), ficaram acima.
* **Baseline treinado localmente** (GeForce MX150): mAP50 92,7% e mAP50-95 77,6%. A
  diferença para o Colab vem do hardware e do *batch* (32 contra 64).

## Análise

1. **Localização melhor com o enriquecido.** O mAP50 empatou, mas o mAP50-95 subiu 2,1 pp.
   Os dois modelos encontram as mesmas faixas, e o enriquecido desenha caixas mais justas.
   As rotações de 90°/270° mostram ao modelo orientações que o *augmentation* online
   (rotação de até 10°) não cobre, o que ajuda a estimar o ângulo da OBB.
2. **Mais falsos positivos com o enriquecido.** A precisão por caixa caiu 3 pp e o F1 por
   tile caiu nos limiares 0,25 e 0,50. O recall ficou praticamente igual. As variantes não
   ajudaram a separar a faixa de padrões parecidos. Na inspeção visual, boa parte dos
   falsos positivos são **áreas zebradas** e marcações diagonais, a confusão já prevista em
   [Classes Iniciais de Sinalização](Classes_Iniciais_Sinalização.md). Alguns casos
   parecem faixas reais sem anotação.
3. **Os espelhamentos offline acrescentam pouco.** O treino online já espelha as imagens
   (`fliplr` 0,7 e `flipud` 0,1), então as cópias espelhadas são quase redundantes.
4. **Custo.** O enriquecido tem 6× mais imagens, ocupa cerca de 700 MB a mais em disco e
   treina cerca de 6× mais devagar por época (70 min contra 17 min na T4, mesmo parando
   na época 79 por *early stopping*, `patience=30`).

## Conclusão

Nenhuma abordagem vence em tudo. As diferenças são pequenas (2 a 3 pp) e vêm de uma única
execução, então estão perto da variação esperada entre treinos.

* Se o objetivo for a **geometria da faixa** (polígono para o SIG), o **enriquecido** é
  melhor, pelo mAP50-95.
* Se o objetivo for **contar ou localizar faixas por ponto**, como no relatorio, o
  **baseline** entrega o mesmo recall com menos falsos positivos e custo bem menor.

O *data augmentation* offline sozinho não resolve o maior problema observado, que é a
confusão com áreas zebradas.

## Possives próximos passos

* Ablação: enriquecer só com as rotações de 90°/270°, que parecem ser a parte útil, e
  medir de novo.
* Repetir com 2 ou 3 *seeds* para confirmar se as diferenças são reais.
* Incluir **negativos difíceis** (áreas zebradas, vagas, marcações diagonais) no treino
  para reduzir os falsos positivos.
* Revisar os falsos positivos da validação: alguns parecem erros de anotação.

## Como reproduzir

```bash
python -m scripts.transformacao.enriquecer_dataset   # gera data/processed/crosswalk_{original,enriquecido}
python -m scripts.transformacao.visualizar_labels    # confere as caixas das variantes
python -m scripts.treino.treinar --data data/processed/crosswalk_original/data.yaml --name baseline
python -m scripts.treino.treinar --data data/processed/crosswalk_enriquecido/data.yaml --name enriquecido
python -m scripts.treino.avaliar runs/obb/baseline/weights/best.pt runs/obb/enriquecido/weights/best.pt
python -m scripts.treino.prever runs/obb/baseline/weights/best.pt runs/obb/enriquecido/weights/best.pt
```

O `comparacao.json` e a grade `previsoes.png` estão em `data/reports/`.

## Referências

* Relatório DAN058: Identificação de faixas de pedestre utilizando ortofotos (IPPUC, 2025).
* [Levantamento de Estudos e Projetos Existentes](levantamento_projetos.md), Estudos 1, 2 e 3.
* BERRIEL, R. F. et al. Deep Learning-Based Large-Scale Automatic Satellite Crosswalk
  Classification. *IEEE Geoscience and Remote Sensing Letters*, 2017. Disponível em:
  https://ieeexplore.ieee.org/document/7979607.
* Ultralytics YOLO11 OBB. Disponível em: https://docs.ultralytics.com/tasks/obb/.
