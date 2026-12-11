# Ajuste automático de hiperparâmetros (model.tune)

Relatório do card 42: testar o `model.tune()` do Ultralytics, que busca hiperparâmetros por
evolução genética, para ver se existe configuração melhor que a recomendada em
[analise_deteccao_faixas.md](analise_deteccao_faixas.md) (YOLO26n-obb, AdamW lr0=0,002,
momentum 0,9, batch 64, imgsz 256, ~10,4 mil iterações, enriquecimento 6×).

Data: novembro de 2026.

## Como o tuner funciona

* Cada iteração treina um modelo do zero com uma variação dos hiperparâmetros e guarda o
  fitness em `tune_results.ndjson`.
* A variação parte dos melhores resultados até ali: até 30 resultados, muta o melhor de cada
  geração; depois disso, usa a covariância dos melhores para sortear a próxima mutação.
* **A iteração 1 usa os valores passados sem mutação**, então ela é a configuração
  recomendada (a base de comparação).
* Fitness = mAP50-95 da validação (o Ultralytics zera o peso de P, R e mAP50).
* `--resume` continua a partir das linhas já gravadas no ndjson.

## Configuração do teste

| Item | Valor |
| :--- | :--- |
| Modelo | `yolo26n-obb.pt`, batch 64, imgsz 256, AdamW |
| Dataset | DAN058 + OSM revisado (recortado), enriquecido 6× |
| Treino | 8 226 tiles (1 371 originais), 9 528 faixas |
| Validação | `val` (393 tiles, 269 faixas) + `val_extra` (201 tiles, 136 faixas) |
| Iterações | 40 |
| Épocas por iteração | 8 (~1 030 iterações de gradiente, ~10% do treino completo) |
| Agendamento | warmup 0,24 época, close_mosaic 1, patience 5 (escalados para 8 épocas) |
| Ambiente | Google Colab, Tesla T4, Ultralytics 8.4.163, seed 0 |
| Tempo total | 5 h 31 min (~8,3 min por iteração) |

**Espaço de busca:** 18 parâmetros: otimização (lr0, lrf, momentum, weight_decay), pesos
da loss (box, cls) e as augmentations online (hsv, degrees, translate, scale, shear, flips,
mosaic, mixup, copy_paste). Ficaram fora:

* o `dfl`, porque o YOLO26 não tem DFL;
* warmup, close_mosaic e patience, que dependem do número de épocas;
* o otimizador e o batch, mantidos fixos.

### Validação menos saturada

A validação do DAN058 está perto do teto: recall por tile de 0,99 a 1,00 e mAP50 de 0,96.
Assim, as diferenças entre configurações somem no ruído. Para abrir espaço:

* as folhas **H11-NE, H11-NO, H11-SE e H11-SO**, que têm quase só tiles do OSM revisado,
  saíram do treino e viraram `images/val_extra`;
* o treino perde 8% das faixas, todas do OSM;
* a validação passa a ter uma área nova, nunca vista no treino.

O Ultralytics junta as duas pastas e calcula um único fitness. O script que monta esse
dataset é o `--preparar` do `tunar.py`.

## Resultados

![Fitness por iteração](../data/reports/tune42_fitness.png)

| Iteração | Fitness (mAP50-95) | mAP50 | P | R |
| :--- | :--- | :--- | :--- | :--- |
| 1 (recomendada) | 0,735 | 0,912 | 0,868 | 0,857 |
| **40** | **0,787** | **0,946** | 0,886 | 0,904 |
| 34 | 0,784 | 0,941 | 0,877 | 0,911 |
| 31 | 0,783 | 0,937 | 0,883 | 0,911 |
| 21 | 0,778 | 0,945 | 0,922 | 0,867 |
| 38 | 0,777 | 0,936 | 0,871 | 0,894 |

Média do fitness por bloco de 10 iterações:

| Iterações | 1–10 | 11–20 | 21–30 | 31–40 |
| :--- | :--- | :--- | :--- | :--- |
| Média | 0,734 | 0,733 | 0,761 | 0,763 |
| Máximo | 0,745 | 0,766 | 0,778 | 0,787 |

* O melhor ficou **+0,052 de mAP50-95** acima da base. Isso é cerca de 5 vezes a variação
  entre seeds medida no card 41, que foi de 0,011.
* O ganho não vem de uma iteração isolada:
  * os 5 melhores ficam todos entre 0,777 e 0,787;
  * da iteração 21 em diante, a média sobe cerca de 3 pontos.
* A busca ainda não estabilizou: o melhor saiu na última iteração.

### O que mudou

Valores da base comparados com os 5 melhores, e correlação de cada parâmetro com o fitness
nas 40 iterações:

| Parâmetro | Base | 5 melhores | Melhor (40) | Correlação |
| :--- | :--- | :--- | :--- | :--- |
| box | 7 | 12,3–17,3 | 17,33 | **+0,60** |
| cls | 0,5 | 2,0–2,4 | 2,40 | **+0,57** |
| degrees | 10 | 0–8 | 2,54 | **−0,70** |
| shear | 5 | 3,3–4,3 | 4,33 | −0,40 |
| mixup | 0,2 | 0–0,013 | 0 | −0,35 |
| copy_paste | 0,1 | 0,01–0,1 | 0,1 | −0,34 |
| translate | 0,2 | 0,19–0,35 | 0,19 | +0,34 |
| momentum | 0,9 | 0,896–0,919 | 0,896 | +0,34 |
| lr0 | 0,002 | 0,0016–0,0023 | 0,00217 | 0,00 |
| lrf | 0,01 | 0,01–0,20 | 0,198 | −0,04 |
| weight_decay | 0,0005 | 0,0002–0,0006 | 0,00057 | −0,05 |
| scale | 0,2 | 0,14–0,23 | 0,139 | −0,13 |
| hsv_s | 1,0 | 0,48–0,91 | 0,478 | −0,26 |
| hsv_v | 0,5 | 0,42–0,88 | 0,884 | +0,22 |

Os demais parâmetros (hsv_h, flipud, fliplr, mosaic) ficaram perto da base e têm correlação
desprezível.

**Leitura:**

* **Pesos da loss (box ↑, cls ↑).** É a mudança mais consistente: está em todos os 5
  melhores.
  * Com AdamW, multiplicar a loss inteira por uma constante quase não muda o treino, porque
    o otimizador normaliza a escala do gradiente. O que conta é a proporção entre os termos.
  * box e cls subiram; os termos de ângulo e L1, que não entram na busca, ficaram fixos.
    Na prática, eles perderam peso relativo.
  * A proporção box/cls caiu de 14 para cerca de 7: a classificação ganhou peso relativo.
* **Menos rotação online (degrees 10 → 0–8).** É o parâmetro mais ligado ao fitness.
  O enriquecimento offline já gera rotações de 90/270 graus e espelhamentos, e as faixas
  aparecem alinhadas às vias. A rotação contínua de ±10° parece atrapalhar mais do que
  ajudar.
* **Sem mixup.** A sobreposição de duas imagens confunde as listras da faixa. Os 5 melhores
  usam mixup de 0 a 0,013.
* **lr0, weight_decay e lrf não importam** dentro da faixa explorada: a configuração
  recomendada para o otimizador continua boa.

## Ressalvas

* **Iterações curtas.** Cada iteração tem ~10% do treino completo. Configurações que
  convergem mais rápido levam vantagem em 8 épocas. Isso favorece menos augmentation e pode
  favorecer mudanças de peso da loss que aceleram o início do treino. A vantagem pode
  diminuir ou sumir em ~75 épocas.
* **Viés de seleção.** O melhor de 40 sorteios tende a ser um resultado favorável. Parte do
  +0,052 é ruído e sorte da seed, já que cada iteração rodou uma vez só.
* **Fitness único.** O fitness mistura `val` e `val_extra`. Não dá para dizer se o ganho
  vem da área nova (OSM) ou da validação original.
* O tuner otimiza só o mAP50-95. As métricas por tile (P, R e F1@0,25), usadas para
  escolher o modelo no card 41, não entram na busca.

## Conclusão

O tuner encontrou uma configuração com mAP50-95 0,787 contra 0,735 da recomendada, em
iterações de 8 épocas. O padrão é consistente entre os melhores:

* box e cls mais altos;
* pouca rotação online;
* sem mixup.

O ganho ainda **não está confirmado no treino completo**. Antes de trocar a configuração
recomendada, é preciso retreinar com o treino completo (~10,4 mil iterações, seeds 0 e 1) e
comparar:

* recomendada × iteração 40;
* `val` e `val_extra` separados;
* métricas por tile.

Se o ganho se mantiver, os novos valores entram em `scripts/treino/config.py`.

## Como reproduzir

```bash
# dataset com val_extra (folhas H11 fora do treino)
python -m scripts.treino.tunar --preparar dataset --nome crosswalk_tune
# busca (iteração 1 = configuração recomendada)
python -m scripts.treino.tunar --data data/processed/crosswalk_tune/data.yaml --name tune42 \
    --epochs 8 --iterations 40 --workers 2 --cache ram
# retomar após queda da sessão
python -m scripts.treino.tunar ... --name tune42 --resume
# resumo (base, 5 melhores e ganho)
python -m scripts.treino.tunar --resumo runs/obb/tune42
```

Saídas:

* `runs/obb/tune42/tune_results.ndjson`: uma linha por iteração;
* `runs/obb/tune42/best_hyperparameters.yaml`: valores da iteração 40;
* `data/reports/tune42.json`: resumo gerado pelo `--resumo`;
* `data/reports/tune42_fitness.png`: gráfico do fitness por iteração.
