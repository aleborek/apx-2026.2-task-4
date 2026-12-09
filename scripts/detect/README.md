# Detecção de sinalização horizontal (`detectar_faixas.py`)

Script que tenta detectar sinalização horizontal em ortofotos grandes,
usando um modelo YOLO já treinado (hoje: só a classe `crosswalk` — faixa
de pedestre "clássica", listras brancas). Corta a imagem em tiles do
tamanho de treino, roda o modelo tile a tile, e funde detecções
duplicadas nas bordas de tiles vizinhos.

**Isto não é um detector confiável de produção ainda.** Ver a seção
[O problema do falso positivo](#o-problema-do-falso-positivo--mitigado-sem-pré-processar-a-imagem)
antes de usar a saída pra qualquer coisa séria.

## Fluxo completo (pré-processar → detectar → revisar)

Esta pasta cobre as etapas 2 e 3. A etapa 1 (isolar via/quadra e
melhorar qualidade da imagem antes de detectar) vive em
`scripts/preprocess/` numa branch separada (`feature/11-pre-processing`)
e vai se juntar a este fluxo quando as branches forem unidas.

```
ortofoto crua
     │
     ▼
1. PRÉ-PROCESSAMENTO (scripts/preprocess/, outra branch)
   isolar via/quadra + corrigir sombra
     │
     ▼
2. DETECÇÃO — detectar_faixas.py
   sliding window + YOLO + NMS por polígono + filtros
     │  CSV: confiança + polígono de cada detecção
     ▼
3. REVISÃO/ANOTAÇÃO — classificar_deteccoes.py
   VLM classifica cada recorte + redesenha por classe
     │
     ▼
CSV final + imagem anotada
```

Sem a etapa 1, `detectar_faixas.py` ainda funciona direto na imagem
crua — só depende mais dos filtros internos (NMS, tamanho físico,
`--vias`) pra segurar o falso positivo. Ver resultado testado abaixo.

## Instalação

```bash
pip install ultralytics opencv-python numpy rasterio
```

`ultralytics` traz o `torch` junto (é o framework do YOLO). Em Mac com
Apple Silicon, o script usa o GPU (`mps`) por padrão — muda de ~7min pra
~45s numa ortofoto de 7500×10000px. Sem GPU, use `--device cpu`.

## Uso

```bash
python detectar_faixas.py <entrada.tif> <pasta_saida> [opções]
```

```bash
python detectar_faixas.py data/amostra_orto/G21-SO_ORTO.tif /tmp/deteccoes \
    --conf 0.15
```

### O que sai

- `<nome>_deteccoes.csv` — uma linha por detecção: confiança + os 4
  cantos do polígono (coordenadas de pixel da imagem original).
- `<nome>_anotado.tif` — a imagem inteira com as detecções desenhadas.

### Opções principais

| Flag | Pra que serve | Padrão |
|---|---|---|
| `--modelo` | Pesos `.pt` (OBB ou detecção comum) | `runs/obb/train7/weights/best.pt` |
| `--tile` | Tamanho do tile em pixels — **tem que bater com o `imgsz` do treino** (ver `args.yaml` do run) | `256` |
| `--sobreposicao` | Overlap entre tiles vizinhos, pra não cortar faixa na borda | `32` |
| `--conf` | Confiança mínima por detecção | `0.25` |
| `--iou-nms` | Limiar pra fundir detecções repetidas entre tiles | `0.3` |
| `--device` | `mps` (GPU Mac), `cuda`, ou `cpu` | `mps` |
| `--vias ARQUIVO` | `EIXO_RUA` - checa cobertura viária real do tile antes de detectar e pula se não tiver (exige imagem georreferenciada) | desativado |
| `--cobertura-minima N` | Metros de via mínimos dentro do tile pra não pular, só com `--vias` | `200.0` |
| `--forcar` | Detecta mesmo se `--vias` indicar pouca/nenhuma malha viária | desativado |
| `--largura-min` / `--largura-max` | Descarta detecção com lado curto do polígono fora dessa faixa em metros (só com imagem georreferenciada) — faixas reais confirmadas ficam entre 4-5m, fragmento/blob fica bem abaixo | `3.0` / `10.0` |
| `--sem-filtro-tamanho` | Desativa o filtro de tamanho acima | desativado |

**Fusão de detecções (NMS)**: usa o polígono real de cada detecção (via
`shapely`), não a caixa envolvente axis-aligned — uma faixa rotacionada
tem caixa envolvente bem maior que a forma real, então a versão antiga
(caixa) deixava passar duplicata da mesma faixa vista em tiles vizinhos.

## Datasets em `data/amostra_orto/`

Material de um projeto já concluído do IPPUC (relatório
`Relatorio_final_DAN058.pdf` dentro da pasta), reaproveitado como ponto
de partida:

- **`Relatorio_final_DAN058.pdf`** — relatório do projeto que gerou o
  modelo YOLO usado aqui (detecção de faixa de pedestre em Curitiba via
  ortofoto). Bom pra entender de onde vêm os pesos e o dataset.
- **`yolo11x-obb.pt`, `yolov8x.pt`** — pesos-base genéricos do
  Ultralytics, só o ponto de partida do treino. **Não são o modelo
  treinado** — não usar direto.
- **`runs/obb/train7/weights/best.pt`** — o modelo treinado de verdade,
  com caixas orientadas (acompanha rotação da faixa). É o padrão do
  `detectar_faixas.py`. `runs/detect/` é uma linhagem alternativa com
  caixa não-rotacionada, não usada por padrão.
- **`dataset_ready/`** — imagens e anotações usadas pra treinar o
  modelo (formato YOLO-OBB). Útil só se for re-treinar/fine-tunar.
- **`*_ORTO.tif`** (`G21-SO`, `H20-SE`, `I24-SE`, `I5-SO`) — as 4
  ortofotos de teste deste projeto. Vinham sem CRS; use
  `georreferenciar_amostra.py` (nesta pasta) pra georreferenciar antes
  de usar `--vias` ou qualquer filtro geoespacial:
  ```bash
  python georreferenciar_amostra.py --tudo data/amostra_orto data/amostra_orto/georreferenciado
  ```
- **`base_arruamento/EIXO_RUA.shp`** — eixo das ruas de Curitiba (CRS
  SIRGAS 2000). É o que `detectar_faixas.py --vias` usa pra checar se o
  tile tem malha viária real antes de detectar.

## O problema do falso positivo — mitigado sem pré-processar a imagem

**Primeiro teste** (`detectar_faixas.py` direto no `G21-SO_ORTO.tif`
crua, antes de qualquer correção): das 4 detecções de maior confiança
(0,61–0,74), **todas eram falso positivo** — telhado, carro, vaga de
estacionamento. Nenhuma faixa de pedestre real.

O foco deste script é só detecção (YOLO + VLM) - não tem etapa de
pré-processamento/isolamento de imagem embutida (essa etapa vive em
`scripts/preprocess/`, outra branch). Em vez disso, o falso positivo é
tratado com três camadas dentro do próprio `detectar_faixas.py`:

1. **NMS por polígono real** (não caixa envolvente) - funde duplicata da
   mesma faixa vista em tiles vizinhos.
2. **Filtro de tamanho físico** (`--largura-min`/`--largura-max`) -
   descarta detecção cujo lado curto, convertido pra metros via o pixel
   real da imagem georreferenciada, é implausível pra faixa de pedestre
   (fragmento/blob de telhado costuma ser bem menor que 3m).
3. **Checagem de malha viária** (`--vias`) - pula o tile inteiro se não
   tiver rua mapeada de verdade perto (ver `I24-SE` abaixo).

**Teste com as três camadas ativas, direto na imagem crua** (sem
nenhuma isolamento), em `H20-SE_ORTO.tif` georreferenciado, `--conf 0.2`:

- 140 detecções cruas → 112 depois do NMS → **73 finais** depois do
  filtro de tamanho.
- Revisão manual: as **10 de maior confiança (0,88-0,96) são todas faixa
  de pedestre real**. Na cauda de baixa confiança (~0,20-0,22) ainda
  aparece algum falso positivo (telhado com padrão listrado) - é aí que
  entra a próxima camada, a classificação por VLM (seção abaixo), que
  serve exatamente pra filtrar esse resíduo sem precisar isolar a
  imagem antes.

### `I24-SE` — exceção instrutiva pro filtro de malha viária

Testamos `--vias` nos 4 tiles de amostra. `I24-SE` é uma **área
rural/alagada** (várzea de rio, quase sem construção). A princípio
suspeitamos de "% de área classificada como quadra" como indicador de
"tem rua de verdade aqui", mas checamos e **não é um bom sinal**:
`I24-SE` tem 91,5% de quadra, mais que os outros 3 tiles (68-87%) -
a base de quadras classifica área rural como quadra também, não é
exclusivo de zona urbana. O sinal que realmente discrimina é o
**comprimento de via do `EIXO_RUA` dentro do tile**: `I24-SE` tem **0
metros** de via mapeada (zero trechos), contra 4.447-11.423m nos outros
3.

`detectar_faixas.py --vias EIXO_RUA.shp` mede esse comprimento antes de
detectar e pula o tile (sem gastar tempo rodando o modelo) se ficar
abaixo de `--cobertura-minima` (padrão 200m) - use `--forcar` pra
detectar mesmo assim. Testado: pula `I24-SE` (0m) e segue normal em
`G21-SO` (4.447m).

### O que ainda falta / próximos passos

- **Ponto cego sistemático confirmado nos 3 tiles urbanos** (`G21-SO`,
  `H20-SE`, `I5-SO`): telhado com textura de telha/corrugado (padrão de
  linhas claras) gera falso positivo na cauda de baixa confiança em
  todos eles - não é peculiaridade de um tile só. Investigamos o
  dataset de treino (`dataset_ready/images/train/negative/`): os
  negativos já vêm mascarados (fundo preto fora da via, confirma que o
  treino original isolava a rua antes) e **não incluem telhado cru sem
  máscara** como exemplo negativo - por isso o modelo nunca aprendeu a
  rejeitar esse padrão. Resolve juntando com a etapa de
  pré-processamento (outra branch) ou adicionando telhado como negativo
  num re-treino.
- **VLM não pega esse tipo de falso positivo** (testado em `G21-SO`: 0
  `FALSO` em 30 detecções, incluindo os 2 falsos positivos conhecidos) -
  só serve pra caso fácil (ex.: vegetação pura, sem nada parecido com
  pintura).
- O modelo detecta pintura branca retangular em geral, não só
  crosswalk — pra separar isso, provavelmente precisa de mais classes
  de treino ou um filtro de forma/proporção em cima da OBB.
- Georreferenciamos só os 4 tiles de amostra; se entrar tile novo, rodar
  `georreferenciar_amostra.py` de novo (funciona pra qualquer célula que
  exista na grade `ARTICULACAO`, ver `data/raw/articulacao_grade/README.md`).

Trate a saída do `detectar_faixas.py` como **candidatos pra revisão
manual**, igual o projeto original fazia (e lá, ~29% das detecções
automáticas eram descartadas na validação humana) — não como uma camada
pronta.

## Classificação com VLM (`classificar_deteccoes.py`)

Segunda etapa opcional, depois do YOLO: passa cada recorte detectado por
um modelo de visão pequeno pra classificar o que realmente é. Segue o
padrão que `docs/language_models/README.md` recomendou desde o início -
LLM/VLM entra **depois** do detector, pra interpretar um recorte já
achado, não pra localizar sinalização na ortofoto (isso ele faz mal).

```bash
pip install "transformers==4.55.4" accelerate einops timm torchvision
python classificar_deteccoes.py deteccoes.csv ortofoto.tif deteccoes_classificadas.csv
```

Classes: `CROSSWALK`, `INSCRICAO`, `LINHA`, `OUTRO`, `FALSO` (nenhuma
sinalização visível - vegetação, telhado, carro etc.). Use
`--descartar-falso` pra já tirar do CSV o que o VLM achou que é lixo do
detector.

### Por que InternVL3.5 e não Qwen3-VL / GeoChat / EarthDial

Comparei os 4 citados em `docs/language_models/README.md` pra rodar
**localmente nesta máquina (~8GB de RAM, sem GPU dedicada)**:

| Modelo | Variante viável em 8GB? | Instalação | Por que descartado (ou não) |
|---|---|---|---|
| **InternVL3.5** | Sim — `1B` (1,1B parâmetros) | `pip install transformers` puro, `AutoModel.from_pretrained(..., trust_remote_code=True)` | **Escolhido**: só ele cabe confortavelmente, sem repo/conda customizado, licença MIT |
| Qwen3-VL | **Atualização**: existe variante oficial pequena, `Qwen3-VL-4B-Instruct` — em MLX 4-bit roda bem nesta máquina (ver seção abaixo) | `pip install mlx-vlm` | Não mais descartado por inviabilidade — ver `classificar_deteccoes_qwen.py` |
| GeoChat | Não — sem variante pequena documentada | Ambiente conda dedicado, stack LLaVA-1.5 completa | Instalação pesada e específica; treinado majoritariamente em satélite de baixa resolução, não ortofoto de 8cm/px |
| EarthDial | Não — backbone Phi-3-mini (~3,8B) + foco multi-sensor | Repo de pesquisa (CVPR 2025), sem integração `transformers` direta | Mais pesado, voltado a dado multi-sensor/multi-temporal que não é o nosso caso (RGB comum) |

**Testado manualmente em 3 recortes reais** (`InternVL3.5-1B`,
`transformers==4.55.4` — versões mais novas de `transformers` quebram o
código customizado do modelo):

| Recorte | Classificação do VLM | Correto? |
|---|---|---|
| Faixa de pedestre real (H20-SE, conf. YOLO 0,94) | `CROSSWALK` | Sim |
| Inscrição "PARE" (G21-SO, conf. YOLO 0,43) | `CROSSWALK` | Parcial — é sinalização real, mas errou o tipo |
| Falso positivo em vegetação (I24-SE, conf. YOLO 0,59) | `FALSO` | **Sim** — filtrou exatamente o tipo de lixo que o YOLO gera fora da distribuição de treino |

Conclusão prática: o VLM de 1B **não é confiável pra distinguir toda
subclasse** de sinalização ainda, mas já serve como filtro extra de
"isso é sinalização de verdade ou é lixo do detector" - útil em conjunto
com o filtro de tamanho físico, não no lugar dele.

**Atualização, testado em `G21-SO`**: rodamos as 30 detecções finais
desse tile (inclui os dois falso positivo já conhecidos - o telhado com
padrão listrado e o pátio de terra/carro) pelo VLM. Resultado: **`0
FALSO` em 30** - o VLM classificou os dois falso positivo conhecidos
como `LINHA`, não pegou nenhum. Ou seja, o sucesso em `I24-SE`
(vegetação) foi um caso fácil (não tem nada parecido com pintura ali);
telhado com listra e chão de terra com padrão claro **enganam o VLM de
1B do mesmo jeito que enganam o YOLO** - faz sentido, os dois são
modelos de visão, e o padrão visual é genuinamente ambíguo até pra
revisão manual rápida. **Não dá pra contar com o VLM pra limpar esse
tipo específico de falso positivo** - isso só se resolve evitando que
esse padrão chegue no detector (ou seja, de novo, a etapa de
pré-processamento que isola a via antes de detectar).

**Rodado nas 25 detecções finais de `H20-SE`** (já passadas pelo NMS por
polígono + filtro de tamanho): `10 CROSSWALK`, `15 LINHA`, `0 FALSO`.

**Conferimos manualmente as 15 `LINHA`, uma por uma.** Nenhuma é falso
positivo (todas têm sinalização real) - nisso o VLM acertou (bate com o
teste anterior, que também pegou certo a vegetação). Mas a
**subclassificação em `LINHA` não é confiável**:

| O que realmente é (visto manualmente) | Quantas das 15 |
|---|---|
| Faixa de pedestre clássica completa (era pra ser `CROSSWALK`) | 6 |
| Hachurado diagonal amarelo / área zebrada (classe própria, não é "linha") | 4 |
| Inscrição/texto no chão - "PARE", símbolo (era pra ser `INSCRICAO`) | 2 |
| Ambíguo/sombra, difícil dizer mesmo olhando | 2 |
| Linha simples de verdade | 1 |

O VLM de 1B parece usar `LINHA` como resposta "eu não tenho certeza" em
vez de reconhecer faixa parcial/ocluída por carro como `CROSSWALK`,
hachurado como classe própria, ou texto como `INSCRICAO`. Conclusão
prática: hoje o VLM serve bem só pra binário **"tem sinalização real ou
é lixo do detector"** (`FALSO` vs. o resto) - não confiar ainda na
subclasse que ele escolhe entre `CROSSWALK`/`LINHA`/`INSCRICAO`/`OUTRO`.
Melhorar isso provavelmente exige um modelo maior (4B/8B) ou prompt com
exemplos (few-shot), não testado ainda.

## Alternativa: Qwen3-VL (`classificar_deteccoes_qwen.py`)

Mesmo CLI de `classificar_deteccoes.py` (mesmo prompt, mesmas classes,
mesma lógica de recorte), trocando o modelo por
**Qwen3-VL-4B-Instruct**, na versão MLX quantizada em 4-bit (formato
nativo da Apple Silicon - é o que cabe em ~8GB de RAM sem GPU dedicada;
em precisão normal o modelo não cabe nesta máquina):

```bash
pip install mlx-vlm
python classificar_deteccoes_qwen.py deteccoes.csv ortofoto.tif deteccoes_classificadas.csv
```

Mesmas flags de `classificar_deteccoes.py` (`--modelo`, `--margem`,
`--descartar-falso`). Testado nas 55 detecções de `H20-SE` + `G21-SO`:
resultado e desempenho completos em
`docs/language_models/teste_qwen3vl.md` - resumo rápido: ~1,7s por
recorte, ~4,2GB de pico de memória, e acertou os dois falsos positivos
conhecidos (telhado listrado, pátio de terra) que o InternVL3.5 não
pegava. Ainda é candidato em avaliação, não o padrão do pipeline - ver
`docs/language_models/decisao_llm_pipeline.md` pro critério de troca.
