# Otimização e Inferência de Modelos

O principal ponto deste documento será esclarecer o que são o ONNX Runtime, o OpenVINO e o TensorRT, como eles se comparam entre si e com outras opções de inferência (PyTorch puro, `torch.compile`, NCNN, TFLite) e sua aplicação na etapa de **detecção** do projeto: rodar o detector YOLO-OBB de faixas de pedestre sobre as ortofotos inteiras, tile a tile. O guia prático está em [02-guia-otimizacao-inferencia.ipynb](../notebooks/02-guia-otimizacao-inferencia.ipynb).

> **Obs:** as três ferramentas mudaram bastante nas versões recentes. O Ultralytics trocou os argumentos `half`/`int8` por `quantize=16` / `quantize=8` (no `export` e também no `predict`/`val`); o TensorRT 11 passou a usar sempre redes *strongly typed* (a precisão vem do próprio ONNX, e não mais de flags do builder); o `onnxruntime-gpu` 1.30+ é compilado para CUDA 13; e o OpenVINO comprime os pesos para FP16 por padrão ao salvar. Os comandos deste documento foram testados com Ultralytics 8.4.224, ONNX Runtime 1.30, OpenVINO 2026.5, TensorRT 11.5 e PyTorch 2.14 (CUDA 13). Recomenda-se verificar a documentação oficial da versão instalada antes de copiá-los.

---

## Por que otimizar a inferência

Hoje o detector roda em **PyTorch**, pelo Ultralytics (`YOLO("best.pt").predict(...)`). Isso é ótimo para treinar e experimentar, mas não é o formato mais rápido para *usar* o modelo: o PyTorch carrega o framework inteiro de treino, executa camada por camada e não aproveita todas as otimizações do hardware.

Na detecção sobre as ortofotos, o mesmo modelo é chamado **milhares de vezes** (um tile de 256×256 por vez, ou em lotes). Qualquer ganho por tile se multiplica pela cidade inteira. As ferramentas deste documento fazem a mesma conta com menos trabalho:

- **Fusão de camadas:** junta operações vizinhas (ex: convolução + normalização + ativação) em uma só.
- **Escolha de kernels:** usa as instruções mais rápidas do hardware (AVX-512/AMX na CPU, Tensor Cores na GPU).
- **Precisão reduzida:** troca números de 32 bits (FP32) por 16 bits (FP16) ou inteiros de 8 bits (INT8), com perda pequena de acurácia, que **precisa ser medida**.

### O ponto de partida comum: ONNX

**ONNX** (*Open Neural Network Exchange*) é um formato aberto que descreve o modelo como um grafo de operações, independente do framework que o treinou. O Ultralytics exporta para ONNX com um comando (`model.export(format="onnx")`), e **as três ferramentas aceitam ONNX como entrada**. Na prática, o fluxo é:

`best.pt` (PyTorch) → `best.onnx` → ONNX Runtime **ou** OpenVINO **ou** TensorRT

#### Saída com ou sem NMS

O argumento `nms` do `export` escolhe qual cabeça do YOLO vai para o arquivo:

- **`nms=None` (padrão):** saída **crua**, com todas as caixas candidatas (`1 × (4 + classes + 1) × candidatas`). Precisa de NMS rotacionado depois, o que o `YOLO("best.onnx")` do Ultralytics já faz.
- **`nms=False`:** cabeça ***end-to-end*** do YOLO26, que devolve no máximo 300 caixas finais (`1 × 300 × 7`: `x, y, w, h, confiança, classe, ângulo`). Basta filtrar pela confiança, sem NMS: é a forma mais simples de usar o modelo **sem o Ultralytics**. O YOLO11 não tem essa cabeça.

As duas cabeças são partes diferentes do mesmo modelo e podem dar detecções um pouco diferentes. Para comparar um formato exportado com o `.pt`, use a mesma cabeça que o `predict` do `.pt` usa (no checkpoint testado, a crua).

---

## ONNX Runtime

### O que é o ONNX Runtime

ONNX Runtime (ORT) é o motor de inferência open source da Microsoft (licença MIT) para modelos ONNX. É o **"executor universal"**: o mesmo arquivo `.onnx` roda em CPU, GPU NVIDIA, GPU AMD, NPU etc., trocando apenas o *Execution Provider*.

#### Execution Providers

O ORT delega partes do grafo a *backends* chamados **Execution Providers (EPs)**, em ordem de prioridade:

- **CPUExecutionProvider:** padrão, roda em qualquer máquina.
- **CUDAExecutionProvider:** GPU NVIDIA via CUDA/cuDNN.
- **TensorrtExecutionProvider:** usa o TensorRT por baixo dos panos, sem sair da API do ORT.
- **OpenVINOExecutionProvider:** usa o OpenVINO por baixo dos panos (pacote separado).

Se um EP não suporta alguma operação, ela cai para o próximo da lista (normalmente a CPU).

#### Otimização de grafo

Ao carregar o modelo, o ORT reescreve o grafo (`GraphOptimizationLevel`): remove nós redundantes, funde operações e pré-calcula constantes. O nível padrão (`ORT_ENABLE_ALL`) já faz isso automaticamente.

---

### Benefícios

#### Portável

Um único `.onnx` e um único código de inferência para todas as máquinas da equipe. Trocar de CPU para GPU é mudar a lista de `providers`.

#### Leve

Só o pacote `onnxruntime` (ou `onnxruntime-gpu`), sem PyTorch. A detecção em produção não precisaria instalar o ambiente de treino inteiro.

#### Integração com Ultralytics

`YOLO("best.onnx")` carrega o modelo exportado e expõe a mesma API de `predict` e `val`. Os scripts atuais ([avaliar.py](../scripts/treino/avaliar.py), [prever.py](../scripts/treino/prever.py)) funcionam com o `.onnx` no lugar do `.pt`.

#### Quantização própria

O módulo `onnxruntime.quantization` gera modelos INT8 (`quantize_static`, com dados de calibração, ou `quantize_dynamic`). Para CNNs como o YOLO, o modo estático em formato QDQ é o indicado.

### Notas de implementação e limitações do ONNX Runtime

#### `onnxruntime` × `onnxruntime-gpu`

São pacotes diferentes e **não devem ser instalados juntos** (um sobrescreve o outro). O `onnxruntime-gpu` já inclui a CPU.

#### A versão de CUDA precisa bater (IMPORTANTE!)

O `onnxruntime-gpu` 1.30+ é compilado para **CUDA 13** e usa as bibliotecas CUDA/cuDNN instaladas pelo PyTorch (`import torch` antes de `import onnxruntime`). Com um PyTorch `cu128` (CUDA 12), o `CUDAExecutionProvider` **não carrega** e o ORT cai para a CPU, só com um aviso no log. Por isso o ambiente deve ser coerente: PyTorch `cu130` + `onnxruntime-gpu` + `tensorrt-cu13`. Sempre conferir `sess.get_providers()` depois de criar a sessão.

#### Desempenho "bom", não "máximo"

Em CPU Intel o OpenVINO costuma ser mais rápido, e em GPU NVIDIA o TensorRT costuma ser mais rápido. O ORT **troca um pouco de desempenho por portabilidade**. Os EPs de TensorRT e OpenVINO recuperam parte dessa diferença sem mudar de API. Na medição deste documento, o ORT com CUDA, um tile por vez, **não foi mais rápido que o ORT na CPU** (ver *Medição de referência*).

#### Quantização INT8: deixar a cabeça de fora

Quantizar a rede inteira corrompeu as detecções: somente **34%** das detecções do modelo original foram reencontradas. A cabeça do YOLO mistura, nos mesmos tensores, coordenadas em pixels (centenas) e confianças (0 a 1), e 8 bits não representam bem as duas escalas. Deixando fora da quantização as operações de decodificação da cabeça (`nodes_to_exclude`) e usando escalas por canal (`per_channel=True`), a concordância subiu para **93%**. O NNCF, chamado pelo Ultralytics no export do OpenVINO, já faz essa exclusão automaticamente e chegou a 99%.

#### Ganho do INT8 depende da CPU

O ganho do INT8 depende de a CPU ter instruções para inteiros (VNNI/AMX: Intel recentes, AMD Zen 4+). Sem elas, o modelo INT8 pode ficar **mais lento** que o FP32: no Ryzen 5 5600X (Zen 3) testado, o ORT INT8 com a cabeça em FP ficou mais lento que o FP32. Sempre medir.

---

## OpenVINO

### O que é o OpenVINO

OpenVINO (*Open Visual Inference and Neural network Optimization*) é o toolkit open source da Intel (Apache-2.0) para otimizar e executar modelos em **hardware Intel**: CPU, GPU integrada/dedicada Intel e NPU. Também roda em CPUs x86 de outros fabricantes (como AMD) e em ARM, mas as otimizações mais agressivas são para Intel.

#### Arquitetura

- **Model Conversion:** `ov.convert_model` converte ONNX (ou o modelo PyTorch diretamente) para a representação interna; `ov.save_model` grava em **IR** (par `.xml` + `.bin`).
- **Runtime:** `ov.Core().compile_model(modelo, "CPU")` compila o modelo para o dispositivo escolhido (`CPU`, `GPU`, `NPU` ou `AUTO`).
- **Performance hints:** em vez de ajustar threads à mão, informa-se o objetivo: `LATENCY` (um tile de cada vez, o mais rápido possível) ou `THROUGHPUT` (o máximo de tiles por segundo, com várias requisições em paralelo).
- **NNCF:** biblioteca companheira para quantização INT8 pós-treino com dados de calibração.

---

### Benefícios

#### Melhor opção para CPU

Se a máquina que rodar a detecção **não tiver GPU NVIDIA**, o OpenVINO é normalmente a opção mais rápida em CPU Intel. Usa instruções específicas (AVX-512, VNNI, AMX) e ajusta threads e memória sozinho a partir do *hint*.

#### Pesos em FP16 por padrão

`ov.save_model` grava os pesos em FP16, reduzindo o arquivo pela metade, normalmente sem perda de acurácia. A CPU executa em FP32 ou BF16 conforme o suporte do processador.

#### INT8 integrado ao Ultralytics

`model.export(format="openvino", quantize=8, data="data.yaml")` quantiza com o NNCF usando imagens do próprio dataset como calibração, sem código extra.

#### Throughput com `AsyncInferQueue`

Para processar uma ortofoto inteira, o modo `THROUGHPUT` com fila assíncrona mantém todos os núcleos ocupados, processando vários tiles ao mesmo tempo.

### Notas de implementação e limitações do OpenVINO

#### Não usa GPU NVIDIA

O OpenVINO só acelera GPUs **Intel**. Em uma máquina com GPU NVIDIA, ele roda na CPU.

#### CPU AMD

Funciona (as máquinas de desenvolvimento da equipe usam AMD Ryzen), mas parte das otimizações e do ganho com INT8 é específica de Intel. Mesmo assim, no Ryzen 5 5600X testado o INT8 do OpenVINO foi o formato mais rápido em CPU. Medir na máquina de produção antes de decidir.

#### ONNX *end-to-end* do YOLO26

O OpenVINO 2026.5 **rejeita** o ONNX exportado com a cabeça *end-to-end* (`nms=False`): a checagem de formas do `GatherElements` dessa cabeça é mais rígida que a especificação do ONNX. O ONNX com a saída crua (padrão) é lido normalmente. Para usar a cabeça *end-to-end* no OpenVINO, exportar pelo Ultralytics (`export(format="openvino", nms=False)`), que converte direto do PyTorch sem passar pelo ONNX.

#### Calibração representativa

O INT8 aprende as faixas de valores a partir das imagens de calibração. Elas devem ser **tiles reais do projeto** (com a área fora da via em preto), e não imagens genéricas, caso contrário, a perda de acurácia aumenta.

---

## TensorRT

### O que é o TensorRT

TensorRT é o SDK da NVIDIA para inferência de alto desempenho em **GPUs NVIDIA**. Ele lê o ONNX e constrói um ***engine***: um arquivo compilado especificamente para **aquela GPU** e **aquela versão do TensorRT**, com as camadas fundidas e os kernels mais rápidos já escolhidos (por teste, durante o *build*).

#### Build × runtime

- **Build (uma vez, demorado):** `trt.Builder` + `trt.OnnxParser` → `build_serialized_network` → arquivo `.engine`. Pode levar minutos, porque o TensorRT testa várias implementações de cada camada.
- **Runtime (sempre, rápido):** `trt.Runtime.deserialize_cuda_engine` carrega o `.engine` e executa com `execute_async_v3`.

#### Precisão no TensorRT 11

A partir do TensorRT 11, as redes são sempre ***strongly typed***: a precisão de cada camada é a que está no ONNX. Para FP16 ou INT8, o ONNX é convertido antes com o **NVIDIA ModelOpt** (`modelopt.onnx.autocast` para FP16, `modelopt.onnx.quantization` para INT8). As antigas flags `BuilderFlag.FP16`/`INT8` e os calibradores do TensorRT 10 não existem mais. O `export(format="engine", quantize=16)` do Ultralytics cuida disso internamente, chamando o ModelOpt.

---

### Benefícios

#### Menor latência em GPU NVIDIA

É a opção mais rápida quando há GPU NVIDIA disponível, principalmente em FP16, que usa os Tensor Cores (presentes desde a geração Turing, a das RTX 20xx).

#### Integração com Ultralytics

`model.export(format="engine", quantize=16)` gera o `.engine`, e `YOLO("best.engine")` o carrega com a mesma API de `predict`/`val`.

#### Também acessível pelo ONNX Runtime

O `TensorrtExecutionProvider` do ORT usa o TensorRT sem lidar com engines manualmente. É um meio-termo útil para testar o ganho antes de adotar a API nativa.

### Notas de implementação e limitações do TensorRT

#### Engine não é portátil

O `.engine` só roda na **mesma arquitetura de GPU**, **mesma versão do TensorRT** e **mesmo sistema operacional** em que foi construído (há modos de compatibilidade, com custo de desempenho). Por isso, o artefato versionado (DVC/MLflow) deve ser o **ONNX**, e o engine é reconstruído em cada máquina de destino.

#### GPU suportada

O TensorRT 11 exige *compute capability* 7.5 ou maior (Turing em diante). A RTX 2060 das máquinas de desenvolvimento tem exatamente 7.5. GPUs mais antigas (Pascal, Volta) precisam do TensorRT 10.4 ou anterior.

#### Licença e instalação

A biblioteca é gratuita, mas proprietária da NVIDIA (parsers, plugins e exemplos são open source). Os pacotes pip (`tensorrt-cu12`/`tensorrt-cu13`) trazem tudo o que é necessário, mas são grandes (~1–2 GB) e dependem do driver NVIDIA instalado. Usar o mesmo CUDA do PyTorch e do ONNX Runtime (hoje, `tensorrt-cu13`).

#### Instalar o ModelOpt antes

O export FP16 do Ultralytics precisa do `nvidia-modelopt[onnx]`. Se ele não estiver instalado, o Ultralytics o instala sozinho no meio da exportação (*AutoUpdate*), e no teste isso **rebaixou** o `onnx` (1.23 → 1.21) e o `onnxruntime-gpu` (1.32 → 1.30) sem aviso. Instalar o ModelOpt junto com o resto do ambiente evita a surpresa.

#### Build lento e memória

O build consome bastante memória de GPU e tempo: cerca de 1 min (FP32, API nativa) e 2,5 min (FP16, pelo Ultralytics) para o `yolo26n-obb` na RTX 2060. Em GPUs de 6 GB, limitar o *workspace* (`set_memory_pool_limit`) evita falhas de memória.

#### *Stream* própria

Ao chamar `execute_async_v3` pela API nativa, usar uma *stream* CUDA própria (não a padrão): na *stream* padrão o TensorRT insere sincronizações extras e avisa no log que o desempenho cai.

---

## Comparativo entre as três e as demais alternativas

| Ferramenta | Hardware alvo | Formato | FP16 / INT8 | Portabilidade do artefato | Setup | Ideal para este projeto |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| PyTorch (Ultralytics `.pt`) | CPU, GPU NVIDIA | `.pt` | FP16 em GPU | Alta (precisa do PyTorch) | Já em uso | Treino e experimentação; referência de acurácia |
| *ONNX Runtime* | CPU, GPU NVIDIA/AMD, NPU (via EPs) | `.onnx` | Sim (QDQ) | **Alta** — o mesmo arquivo em tudo | Baixo | Sim — formato padrão de distribuição e detecção portátil |
| *OpenVINO* | CPU/GPU/NPU Intel (roda em x86 em geral) | IR (`.xml` + `.bin`) | Sim (NNCF) | Alta | Baixo | Sim — se a detecção rodar em servidor **sem GPU NVIDIA** |
| *TensorRT* | GPU NVIDIA | `.engine` | Sim (ModelOpt) | **Baixa** — por GPU e versão | Médio | Sim — se a detecção rodar em **GPU NVIDIA** |
| `torch.compile` / TorchScript | CPU, GPU | `.pt` | Parcial | Média | Baixo | Ganho menor; continua dependendo do PyTorch |
| NCNN / TFLite (LiteRT) / CoreML | Celular, ARM, Apple | próprios | Sim | Média | Médio | Descartado — não há execução em dispositivo móvel no projeto |

### PyTorch puro

Continua sendo a referência: é onde o modelo é treinado e onde a acurácia é medida. Todo modelo exportado deve ser comparado com o `.pt` original antes de ser adotado.

### `torch.compile` / TorchScript

Otimizam o modelo sem sair do PyTorch, mas o ganho de inferência é menor e o ambiente de produção continua precisando do PyTorch inteiro.

### NCNN, TFLite (LiteRT), CoreML

Feitos para celulares, placas ARM e Apple. O projeto processa ortofotos em computadores, então não se aplicam.

### Diferencial de cada um

- **ONNX Runtime:** o mais **portátil**. Um arquivo, qualquer máquina. Bom padrão quando não se sabe onde o modelo vai rodar.
- **OpenVINO:** o mais **rápido em CPU** (especialmente Intel). Indicado se a produção for um servidor sem GPU.
- **TensorRT:** o mais **rápido em GPU NVIDIA**. Indicado se houver GPU, ao custo de reconstruir o engine em cada máquina.

Os três não são excludentes: todos partem do mesmo ONNX, e o ORT consegue usar OpenVINO e TensorRT como *Execution Providers*.

### ONNX + MLflow + DVC

O **ONNX** é o artefato a ser versionado (DVC) e registrado junto ao `best.pt` no run do MLflow ([levantamento_modelos.md](levantamento_modelos.md)). IR do OpenVINO e engine do TensorRT são **derivados** dele e podem ser regenerados na máquina de destino a partir do mesmo arquivo.

## Medição de referência

Medido com o [notebook](../notebooks/02-guia-otimizacao-inferencia.ipynb) em uma máquina de desenvolvimento da equipe (AMD Ryzen 5 5600X, 6 núcleos; NVIDIA RTX 2060, 6 GB; WSL2), com o `yolo26n-obb` **pré-treinado** (DOTA, 15 classes) e 48 tiles de 256×256 recortados das imagens aéreas do `dota8`. É um retrato de **ordem de grandeza**, não um benchmark: uma única execução, sem o modelo e os tiles do projeto.

| Formato | Dispositivo | Inferência (ms/tile) | Concordância com o `.pt` |
| :--- | :--- | ---: | ---: |
| PyTorch FP32 (referência) | CPU | 12,6 | 100% |
| ONNX Runtime FP32 | CPU | 4,1 | 100% |
| ONNX Runtime INT8 (rede inteira) | CPU | 3,6 | 34% |
| ONNX Runtime INT8 (cabeça em FP) | CPU | 4,5 | 93% |
| OpenVINO FP32 | CPU | 4,6 | 100% |
| **OpenVINO INT8** | CPU | **2,6** | 99% |
| PyTorch FP32 | GPU | 9,2 | 100% |
| PyTorch FP16 | GPU | 10,9 | 100% |
| ONNX Runtime FP32 (CUDA) | GPU | 9,1 | 100% |
| **TensorRT FP16** | GPU | **1,7** | 100% |

*Inferência:* mediana do tempo da rede (`r.speed["inference"]` do Ultralytics), um tile por vez. *Concordância:* fração das detecções do `.pt` em FP32 reencontradas com IoU rotacionado ≥ 0,9.

O que os números mostram:

- **Sair do PyTorch compensa na CPU:** ONNX Runtime e OpenVINO em FP32 são cerca de **3× mais rápidos** que o `.pt`, com as mesmas detecções.
- **INT8 bem feito:** o OpenVINO INT8 (NNCF) foi o mais rápido em CPU, com 99% de concordância. O INT8 do ONNX Runtime exige deixar a cabeça de fora (34% → 93%) e, nesta CPU sem VNNI, não ficou mais rápido.
- **GPU com um tile por vez é desperdiçada:** PyTorch e ONNX Runtime na GPU ficaram em ~9 ms, mais lentos que a CPU, porque um tile de 256×256 é pequeno demais e o custo fixo de cada chamada domina. Somente o TensorRT (que funde camadas e usa FP16) foi o mais rápido no geral (1,7 ms).
- **Lote e paralelismo:** processando os tiles em **lotes** na GPU (PyTorch), a vazão foi de 62 tiles/s (lote 1) para **515 tiles/s** (lote 48). Na CPU, a fila assíncrona do OpenVINO (`THROUGHPUT`) foi de 240 para **422 tiles/s**.
- **Pré e pós-processamento pesam:** quanto mais rápida a rede, mais pesa o resto. No TensorRT, o tempo total por tile (incluindo o pré e o pós-processamento em Python) foi de 1,7 para 4,2 ms, 2,5× o da rede sozinha. Otimizar a rede não basta: a detecção precisa processar em lote.

## Como aplicar no projeto

De forma geral, a otimização de inferência pode entrar em quatro frentes:

- **Exportação junto com o treino:** ao final de cada treino aprovado, exportar o `best.pt` para ONNX com o tamanho de entrada do projeto (`imgsz=256`) e guardá-lo como artefato.
- **Validação de equivalência:** rodar o [avaliar.py](../scripts/treino/avaliar.py) com o modelo exportado no lugar do `.pt` e conferir se mAP e F1 por tile se mantêm. Só adotar FP16/INT8 se a diferença for aceitável. Para INT8, preferir o caminho do OpenVINO/NNCF, calibrado com tiles reais do projeto.
- **Escolha do backend pela máquina de produção:** TensorRT se houver GPU NVIDIA; OpenVINO se for só CPU; ONNX Runtime como opção padrão e para máquinas variadas.
- **Detecção nas ortofotos:** processar os tiles **em lote** (GPU) ou com **fila assíncrona** (CPU). Pelas medições acima, isso pesa tanto quanto a escolha do motor.

A escolha final depende do hardware em que a detecção vai rodar, que ainda precisa ser definido com o IPPUC.

---

# Exemplo de pipeline

Integrando a otimização ao fluxo já definido (SeaweedFS + DVC + MLflow + Albumentations):

Treino YOLO (`best.pt`) → Exportação para ONNX (`imgsz=256`, versionado no DVC e registrado no MLflow) → Validação (`avaliar.py` com o `.onnx` vs. o `.pt`) → Conversão na máquina de destino (OpenVINO IR **ou** engine TensorRT) → Detecção nas ortofotos (tiles em lote) → VLM (classificação)

# Resumo

**ONNX Runtime:** executa o mesmo `.onnx` em qualquer hardware trocando o *Execution Provider*. O mais portátil e o mais simples de instalar.
**OpenVINO:** converte o modelo para IR e o otimiza para CPU (e GPU/NPU Intel). A melhor opção quando não há GPU NVIDIA. INT8 com NNCF integrado ao Ultralytics.
**TensorRT:** compila um engine para uma GPU NVIDIA específica. O mais rápido em GPU, mas o engine precisa ser reconstruído em cada máquina e versão.
**ONNX como artefato:** versiona-se o ONNX; IR e engine são derivados dele. Qualquer formato otimizado precisa ser validado contra o `.pt` antes de ser usado.
**Medição:** fora do PyTorch, a CPU ficou ~3× mais rápida; OpenVINO INT8 (CPU) e TensorRT FP16 (GPU) foram os mais rápidos, mantendo as detecções. Processar com fila assíncrona (CPU) ou em lote (GPU) multiplicou a vazão por quase 2× e por 8×, respectivamente.

---

# *Cheatsheet*

## Exportação (Ultralytics)

Ponto de partida comum para as três ferramentas.

### 1. Instalação

```bash
# Ambiente coerente em CUDA 13 (sem GPU NVIDIA: troque cu130 por cpu e onnxruntime-gpu por onnxruntime)
uv pip install torch torchvision --index-url https://download.pytorch.org/whl/cu130
uv pip install ultralytics onnx onnxslim onnxruntime-gpu openvino nncf pyyaml
uv pip install tensorrt-cu13 "nvidia-modelopt[onnx]"    # só com GPU NVIDIA
```

### 2. Exportar

```python
from ultralytics import YOLO

model = YOLO("runs/obb/<nome>/weights/best.pt")
model.export(format="onnx", imgsz=256)                        # best.onnx (saída crua, NMS depois)
model.export(format="onnx", imgsz=256, nms=False)             # cabeça end-to-end do YOLO26 (1, 300, 7)
model.export(format="openvino", imgsz=256)                    # best_openvino_model/
model.export(format="openvino", imgsz=256, quantize=8,
             data="data/processed/<dataset>/data.yaml")     # best_int8_openvino_model/
model.export(format="engine", imgsz=256, quantize=16)         # best.engine (precisa de GPU NVIDIA)
```

### 3. Usar o modelo exportado

```python
model = YOLO("best.onnx")              # ou "best_openvino_model/", ou "best.engine"
r = model.predict("tile.png", imgsz=256, conf=0.25)[0]
print(r.obb.xywhr, r.obb.conf, r.speed)  # speed: ms de pré, inferência e pós-processamento

YOLO("best.pt").predict("tile.png", imgsz=256, device=0, quantize=16)   # FP16 na GPU (antigo half=True)
model.predict(lista_de_tiles, imgsz=256, device=0, batch=16)            # lote: muito mais tiles/s na GPU
```

```bash
# Avaliação com o script do projeto, trocando apenas o caminho do modelo
python -m scripts.treino.avaliar runs/obb/<nome>/weights/best.onnx
```

---

## ONNX Runtime

### 1. Instalação

```bash
uv pip install onnxruntime        # só CPU
uv pip install onnxruntime-gpu    # CPU + CUDA 13 + TensorRT EP (não instalar junto com o anterior)
```

### 2. Inferência

```python
import numpy as np
import torch                                          # antes do onnxruntime: carrega CUDA/cuDNN
import onnxruntime as ort

print(ort.get_available_providers())
sess = ort.InferenceSession("best.onnx", providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
print(sess.get_providers())                           # confere se o CUDA carregou de fato
entrada = sess.get_inputs()[0].name                  # "images", formato (1, 3, 256, 256)
x = np.zeros((1, 3, 256, 256), np.float32)            # RGB, CHW, valores em [0, 1]
saida = sess.run(None, {entrada: x})[0]

# Com o ONNX end-to-end (nms=False), as detecções saem prontas:
deteccoes = saida[0][saida[0][:, 4] >= 0.25]          # (k, 7): x, y, w, h, conf, classe, ângulo
```

### 3. Opções de sessão

```python
so = ort.SessionOptions()
so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
so.intra_op_num_threads = 6                           # núcleos físicos
sess = ort.InferenceSession("best.onnx", so, providers=["CPUExecutionProvider"])
```

### 4. Quantização INT8 (estática, QDQ)

```python
from onnxruntime.quantization import CalibrationDataReader, QuantFormat, quantize_static
from onnxruntime.quantization.shape_inference import quant_pre_process

class Leitor(CalibrationDataReader):
    def __init__(self, tensores): self.it = iter([{"images": t} for t in tensores])
    def get_next(self): return next(self.it, None)

quant_pre_process("best.onnx", "best_pre.onnx", skip_symbolic_shape=True)

# Deixa fora da quantização a decodificação da cabeça (último bloco, exceto as convoluções)
import onnx
nos = onnx.load("best_pre.onnx").graph.node
fora = [n.name for n in nos if (n.name.startswith("/model.23/") and n.op_type != "Conv")
        or not n.name.startswith("/model.")]
quantize_static("best_pre.onnx", "best_int8.onnx", Leitor(tiles_calibracao), quant_format=QuantFormat.QDQ,
                nodes_to_exclude=fora, per_channel=True)
```

---

## OpenVINO

### 1. Instalação

```bash
uv pip install openvino nncf
```

### 2. Conversão e inferência

```python
import openvino as ov

core = ov.Core()
print(core.available_devices)                         # ex: ['CPU', 'GPU']
modelo = ov.convert_model("best.onnx")
ov.save_model(modelo, "best.xml")                     # pesos em FP16 por padrão (compress_to_fp16=False desliga)
compilado = core.compile_model("best.xml", "CPU", {"PERFORMANCE_HINT": "LATENCY"})
saida = compilado(x)[compilado.output(0)]
```

### 3. Throughput com fila assíncrona

```python
compilado = core.compile_model("best.xml", "CPU", {"PERFORMANCE_HINT": "THROUGHPUT"})
fila = ov.AsyncInferQueue(compilado)                  # número ideal de requisições paralelas
fila.set_callback(lambda req, i: resultados.__setitem__(i, req.get_output_tensor(0).data.copy()))
for i, tile in enumerate(tiles):
    fila.start_async({0: tile}, userdata=i)
fila.wait_all()
```

### 4. Benchmark pela linha de comando

```bash
benchmark_app -m best.xml -d CPU -hint latency
benchmark_app -m best.xml -d CPU -hint throughput
```

---

## TensorRT

### 1. Instalação

```bash
# Mesmo CUDA do PyTorch e do onnxruntime-gpu; o ModelOpt é usado no FP16/INT8 do TensorRT 11
uv pip install tensorrt-cu13 "nvidia-modelopt[onnx]"
```

### 2. Build do engine (API Python, TensorRT 11)

```python
import tensorrt as trt

logger = trt.Logger(trt.Logger.WARNING)
builder = trt.Builder(logger)
network = builder.create_network()                    # sempre strongly typed no TRT 11
parser = trt.OnnxParser(network, logger)
assert parser.parse_from_file("best.onnx")
config = builder.create_builder_config()
config.set_memory_pool_limit(trt.MemoryPoolType.WORKSPACE, 1 << 30)   # 1 GiB
open("best.engine", "wb").write(builder.build_serialized_network(network, config))
```

### 3. FP16 / INT8 no TensorRT 11

```bash
uv pip install nvidia-modelopt[onnx]
python -m modelopt.onnx.autocast --onnx_path best.onnx --output_path best_fp16.onnx        # FP16
python -m modelopt.onnx.quantization --onnx_path best.onnx --calibration_data calib.npz    # INT8 (Q/DQ)
```

### 4. Inferência (buffers do PyTorch)

```python
import torch

engine = trt.Runtime(logger).deserialize_cuda_engine(open("best.engine", "rb").read())
ctx = engine.create_execution_context()
nomes = [engine.get_tensor_name(i) for i in range(engine.num_io_tensors)]
entrada = torch.zeros(1, 3, 256, 256, device="cuda")
saida = torch.empty(tuple(ctx.get_tensor_shape(nomes[1])), device="cuda")
ctx.set_tensor_address(nomes[0], entrada.data_ptr())
ctx.set_tensor_address(nomes[1], saida.data_ptr())
stream = torch.cuda.Stream()                          # stream própria (a padrão força sincronizações)
ctx.execute_async_v3(stream.cuda_stream)
stream.synchronize()
```

### 5. Linha de comando

O `trtexec` **não vem** no pacote pip; ele faz parte do TensorRT completo (tarball/`.deb` da NVIDIA) ou dos contêineres NGC. Com ele instalado:

```bash
trtexec --onnx=best.onnx --saveEngine=best.engine     # build + benchmark
trtexec --loadEngine=best.engine                      # só benchmark
```
