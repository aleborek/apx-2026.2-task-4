# Rastreamento de Experimentos e Modelos

## MLflow

O principal ponto desta seção será esclarecer o que é o MLflow, como ele se compara com Weights & Biases, ClearML, Aim, TensorBoard e DVC Experiments (outras ferramentas semelhantes) e sua aplicação no treino do detector YOLO-OBB de faixas de pedestre. Ao final é discutida a integração com o SeaweedFS e o DVC, já descritos em [levantamento_dados.md](levantamento_dados.md).

> **Obs:** a API do MLflow mudou entre as versões 2.x e 3.x (por exemplo, `artifact_path` → `name` em `log_model`, e os *stages* do Model Registry foram substituídos por *aliases*). Recomenda-se verificar a documentação oficial da versão instalada antes de copiar os comandos.

---

### O que é o MLflow

MLflow é uma plataforma open source (Apache 2.0, mantida pela Linux Foundation com forte participação da Databricks) para gerenciar o ciclo de vida de modelos de Machine Learning. Seu uso mais comum é registrar **cada execução de treino** (parâmetros, métricas por época, pesos e gráficos) para comparar experimentos depois, sem planilhas manuais.

#### Arquitetura

Quatro componentes principais:

- **Tracking:** registra *runs* (execuções). Cada run guarda parâmetros, métricas, tags e artefatos.
- **Model Registry:** catálogo de modelos com versões numeradas e *aliases* (ex: `@producao`, `@candidato`).
- **Models:** formato padronizado de empacotamento (`MLmodel`) que permite carregar o modelo com uma API única (`mlflow.pyfunc.load_model`).
- **Projects:** empacota código + ambiente para reprodução (pouco usado quando já existe DVC).

#### Backend store e artifact store

O servidor separa duas coisas:

- **Backend store:** metadados (parâmetros, métricas, tags). Pode ser SQLite, PostgreSQL ou MySQL.
- **Artifact store:** arquivos grandes (pesos `.pt`, matrizes de confusão, CSVs). Pode ser pasta local ou S3 - **o SeaweedFS entra aqui**, via `MLFLOW_S3_ENDPOINT_URL`.

---

### Benefícios

#### Comparação lado a lado

A interface web mostra todos os runs de um experimento em tabela, com filtros e gráficos sobrepostos de métricas por época. Comparações como *baseline* vs. *enriquecido* ([comparacao_data_augmentation.md](comparacao_data_augmentation.md)) e YOLO11 vs. YOLO26 ([comparacao_yolo11_yolo26.md](comparacao_yolo11_yolo26.md)) deixam de depender de copiar números do terminal.

#### 100% local

Servidor **self-hosted**, sem conta em nuvem (IMPORTANTE!). Metadados em SQLite/PostgreSQL e artefatos no SeaweedFS. Nenhum dado sai da rede interna.

#### Integração nativa com Ultralytics

O Ultralytics já possui um *callback* de MLflow. Basta habilitar (`yolo settings mlflow=True`) e apontar `MLFLOW_TRACKING_URI`: parâmetros, métricas por época e pesos são registrados sem alterar o [treinar.py](../scripts/treino/treinar.py).

#### Model Registry com aliases

Cada modelo aprovado vira uma versão numerada (`detector-faixas` v1, v2, v3...). O alias `@producao` aponta para a versão em uso; trocar de modelo é mover o alias, sem alterar código de inferência.

#### Rastreabilidade

Quando executado dentro de um repositório Git, o MLflow grava o commit (`mlflow.source.git.commit`) em cada run. Somado ao hash do `.dvc`, é possível saber exatamente qual código + qual dataset geraram cada peso.

#### Leve

Um único processo Python (`mlflow server`). Não exige Kubernetes, Elasticsearch ou filas, ao contrário de ClearML.

### Notas de implementação e limitações do MLflow

#### Concorrência do SQLite

SQLite atende bem um único usuário ou poucos treinos simultâneos. Com várias GPUs gravando ao mesmo tempo, pode ocorrer `database is locked`. Nesse caso, migrar o backend para PostgreSQL.

#### Artefatos proxied vs. diretos

- Com `--artifacts-destination s3://...`, o servidor faz o *proxy* dos artefatos: clientes só precisam do endereço do MLflow, sem credenciais S3.
- Com `--default-artifact-root s3://...` (sem proxy), cada cliente precisa de `MLFLOW_S3_ENDPOINT_URL` e das credenciais do SeaweedFS.

Para este projeto, o modo proxied é mais simples.

#### Sem autenticação por padrão

O `mlflow server` não tem login por padrão. Em rede interna é aceitável; para expor a mais pessoas, usar `--app-name basic-auth` ou um proxy reverso com autenticação.

#### Pesos do YOLO não são um "MLflow Model"

O callback do Ultralytics registra `best.pt` como **artefato**, não no formato `MLmodel`. Para usar o Model Registry, é preciso empacotar o peso com um wrapper `mlflow.pyfunc` (ver *Cheatsheet*).

---

### Comparativo com as demais alternativas

| Sistema | Modelo | Self-hosted | Model Registry | Setup | Ideal para este projeto |
| :--- | :--- | :--- | :--- | :--- | :--- |
| *MLflow* | Tracking + registry + formato de modelo | Sim (open source) | Sim | Baixo | Sim — integração com Ultralytics e S3 local |
| Weights & Biases | Tracking SaaS com UI rica | Só com licença | Sim | Muito baixo (cloud) | Descartado — dados e métricas vão para nuvem |
| ClearML | Tracking + orquestração + datasets | Sim (open source) | Sim | Médio/alto (MongoDB, Elasticsearch, Redis) | Overkill; sobrepõe funções do DVC |
| TensorBoard | Visualização de logs de treino | Sim (local) | Não | Muito baixo | Já gerado pelo Ultralytics; não compara runs de forma organizada |
| DVC Experiments | `dvc exp run` / `dvc exp show` no terminal | Sim (sem servidor) | Parcial (GTO) | Muito baixo | Complementar — versiona dados, mas a UI de comparação é limitada |

#### Weights & Biases

Melhor experiência de visualização do mercado, mas o padrão é enviar métricas e artefatos para a nuvem deles. A versão self-hosted (W&B Server) exige licença. Pela mesma restrição de dados que descartou o Roboflow, não faz sentido usar aqui.

#### ClearML

Completo: tracking, orquestração de filas de GPU, versionamento de datasets e serving. O servidor depende de MongoDB, Elasticsearch e Redis, portanto, para um ecossistema que já usa DVC para dados, é infraestrutura demais.

#### TensorBoard

O Ultralytics já grava logs de TensorBoard em `runs/obb/<nome>/`. Serve para olhar um treino isolado, mas não tem tabela de comparação, busca por parâmetros nem registry.

#### Diferencial do MLflow

É o meio-termo: mais organizado que TensorBoard, mais leve que ClearML e sem nuvem como W&B. A integração pronta com Ultralytics e o artifact store S3 reaproveitam a infraestrutura (SeaweedFS) já definida.

#### MLflow + DVC

**DVC versiona o dado e o pipeline** (o que entrou); **MLflow registra o resultado do treino** (o que saiu). O elo entre os dois é gravar, em cada run do MLflow, o commit Git e o hash do `.dvc` do dataset usado.

### Como aplicar no projeto

De forma geral, o MLflow pode ser usado em quatro frentes no projeto:

- **Experimentos de treino:** cada treino do detector vira um run, e runs relacionados (por exemplo, variações de augmentation, de arquitetura ou de seed) são agrupados em experimentos para facilitar a comparação.
- **Métricas e artefatos:** além do que o Ultralytics já registra, métricas próprias do projeto e arquivos gerados no treino (pesos, gráficos, relatórios) podem ser guardados no mesmo run, com os artefatos armazenados no SeaweedFS.
- **Versionamento de modelos:** o Model Registry pode indicar qual versão do modelo está aprovada para uso, evitando depender de caminhos fixos de arquivos.
- **Etapa de VLM:** o mesmo servidor pode acompanhar as avaliações da classificação pós-detecção, tratando modelo e prompt como parâmetros a serem comparados.

A organização exata (nomes de experimentos, métricas registradas, convenções do registry) pode ser definida conforme o uso.

---

# Enriquecimento de Dados (*Data Augmentation*)

## Albumentations

O principal ponto desta seção será esclarecer o que é o Albumentations, como ele se compara com torchvision, Kornia, imgaug e o augmentation nativo do Ultralytics, e sua aplicação no dataset de faixas de pedestre. Ao final é discutido como ele pode substituir as transformações escritas à mão no [enriquecer_dataset.py](../scripts/transformacao/enriquecer_dataset.py).

> **Obs:** em 2025 o repositório original `albumentations` (licença MIT) deixou de receber manutenção, e o desenvolvimento continuou no **AlbumentationsX** (pacote `albumentationsx`, licença dupla AGPL-3.0 / comercial; o import continua `import albumentations as A`). Para uso interno de pesquisa a AGPL não costuma ser problema, mas o status e o licenciamento devem ser verificados antes de distribuir o código.

---

### O que é

Albumentations é uma biblioteca Python de aumento de dados para visão computacional, construída sobre OpenCV e NumPy. Seu diferencial é aplicar a **mesma transformação geométrica** de forma consistente à imagem e às suas anotações (bounding boxes, keypoints, máscaras de segmentação), algo que precisa ser feito à mão quando se usa só OpenCV.

#### Conceitos

- **Transform:** uma operação (ex: `A.HorizontalFlip`, `A.RandomGamma`). Toda transform tem uma probabilidade `p` de ser aplicada.
- **Pixel-level:** altera só os valores dos pixels (brilho, contraste, ruído, blur). Anotações não mudam.
- **Spatial-level:** altera a geometria (flip, rotação, recorte). Caixas, keypoints e máscaras são transformados junto.
- **Compose:** encadeia transforms em um pipeline. Recebe `bbox_params` / `keypoint_params` para informar o formato das anotações.

#### Formatos de anotação

Bounding boxes em `yolo`, `coco`, `pascal_voc` ou `albumentations`. Keypoints em `xy`, `xya`, etc. Máscaras como arrays do mesmo tamanho da imagem.

---

### Benefícios

#### Anotações transformadas automaticamente

Hoje o [enriquecer_dataset.py](../scripts/transformacao/enriquecer_dataset.py) implementa à mão a fórmula de cada flip e rotação sobre os pontos da OBB. Com Albumentations, isso é responsabilidade da biblioteca — menos código para conferir com o [visualizar_labels.py](../scripts/transformacao/visualizar_labels.py).

#### Catálogo grande de transformações

Mais de 70 transforms prontas. As relevantes para os modos de falha vistos no [levantamento de projetos](levantamento_projetos.md) (sombra, pintura desgastada, oclusão por árvores):

- **Sombra / iluminação:** `RandomShadow`, `Illumination`, `RandomBrightnessContrast`, `RandomGamma`, `CLAHE`;
- **Pintura desgastada / baixa qualidade:** `GaussNoise`, `Downscale`, `ImageCompression`, `MotionBlur`;
- **Oclusão:** `CoarseDropout` (recortes retangulares simulando copas de árvores e veículos).

#### Rápido

Implementado sobre OpenCV, roda em CPU com desempenho suficiente para augmentation *online* dentro de um `DataLoader`, sem gargalo na GPU.

#### Reprodutível e serializável

`A.Compose(..., seed=42)` fixa a aleatoriedade, e `A.save(transform, "aug.yaml")` grava o pipeline em arquivo. Esse YAML pode ser rastreado pelo DVC e registrado como artefato no MLflow — o augmentation vira parte versionada do experimento.

#### Integração com Ultralytics

Se o pacote estiver instalado, o Ultralytics já aplica algumas transforms do Albumentations (blur, CLAHE, tons de cinza) com probabilidade baixa durante o treino. Versões recentes também aceitam uma lista customizada de transforms no `train()` — verificar na versão instalada.

### Notas de implementação e limitações do Albumentations

#### OBB (caixas orientadas)

O formato de bounding box clássico é alinhado aos eixos. Para YOLO-OBB, a forma mais segura é tratar os **4 cantos de cada caixa como keypoints** (`format="xy"`, `remove_invisible=False`), transformar e reagrupar de 4 em 4. Para transformações que deformam o retângulo (shear, perspectiva), refazer a caixa com `cv2.minAreaRect`. Versões recentes do AlbumentationsX podem ter suporte nativo a OBB — verificar.

#### Máscara de arruamento

As transformações fotométricas do projeto foram escritas como **multiplicativas** para que a área fora da via (preta) continue em 0. Várias transforms do Albumentations são **aditivas** (ex: o brilho de `RandomBrightnessContrast`) e "acendem" o preto. A solução é passar a máscara de via como `mask=` no `Compose` e zerar a imagem fora dela depois da transformação.

#### Redundância com o augmentation online

O experimento de [comparação de augmentation](comparacao_data_augmentation.md) mostrou que flips offline acrescentam pouco porque o Ultralytics já espelha online (`fliplr` 0,7, `flipud` 0,1). **Albumentations é mais útil para o que o Ultralytics não cobre: rotações de 90°/270°, sombra direcional e oclusão.**

---

### Comparativo com as demais alternativas

| Biblioteca | Execução | Anotações suportadas | Licença | Ideal para este projeto |
| :--- | :--- | :--- | :--- | :--- |
| *Albumentations(X)* | CPU (OpenCV) | bbox, keypoints, máscara | MIT (original, sem manutenção) / AGPL-3.0 (X) | Sim — catálogo amplo, anotações transformadas junto |
| torchvision.transforms.v2 | CPU/GPU (tensores) | bbox, máscara | BSD | Parcialmente — catálogo fotométrico menor, sem sombra/iluminação |
| Kornia | GPU, diferenciável | bbox, máscara, keypoints | Apache-2.0 | Útil se o augmentation virar gargalo; mais complexo |
| imgaug | CPU | bbox, keypoints, máscara, polígonos | MIT | Descartado — sem manutenção desde 2020 |
| Ultralytics (nativo) | CPU, online | Todas as tarefas YOLO, incluindo OBB | AGPL-3.0 | Já em uso — mosaic, mixup, HSV, flips; pouco controle fino |
| OpenCV à mão | CPU | O que for implementado | Apache-2.0 | Situação atual — funciona, mas cada transform exige conferir a geometria |

#### torchvision.transforms.v2

Suporta caixas e máscaras desde a v2, e funciona bem com tensores na GPU. Falta o catálogo de efeitos fotométricos voltados a imagens aéreas (sombra, iluminação direcional, dropout por regiões).

#### Kornia

Implementa augmentation em GPU e de forma diferenciável. Vale a pena quando o carregamento de dados limita o treino, o que não é o caso com tiles de 256×256.

#### imgaug

Foi a referência antes do Albumentations, inclusive com suporte a polígonos, mas está abandonado e tem incompatibilidades com versões recentes de NumPy.

#### Diferencial do Albumentations

Combina catálogo grande, desempenho em CPU e transformação consistente das anotações. Para este projeto, substitui as funções escritas à mão por transforms testadas, e adiciona as que faltam (sombra realista, oclusão) com poucas linhas.

### Como aplicar no projeto YOLO + VLM + ortofotos

#### Camada 1 — Augmentation offline (substituir o `enriquecer_dataset.py`)

As funções atuais têm equivalentes diretos:

| Atual (`enriquecer_dataset.py`) | Albumentations |
| :--- | :--- |
| `hflip` / `vflip` | `A.HorizontalFlip` / `A.VerticalFlip` |
| `rot90` / `rot270` | `A.RandomRotate90` (ou `A.Rotate(limit=(90, 90))`) |
| `brilho_contraste` | `A.RandomBrightnessContrast` + reaplicar máscara |
| `gamma` | `A.RandomGamma` |
| `gradiente` | `A.Illumination(mode="linear")` ou `A.RandomShadow` |

#### Camada 2 — Negativos difíceis e oclusão

Os próximos passos da comparação de augmentation sugerem incluir **áreas zebradas** e marcações diagonais como negativos. Albumentations não cria esses exemplos, mas permite multiplicá-los (rotações, iluminação) depois de coletados. `CoarseDropout` simula oclusão parcial de faixas por árvores.

#### Camada 3 — Augmentation online

Transforms leves (`RandomShadow`, `CoarseDropout`, `GaussNoise`) podem ser aplicadas durante o treino via integração com o Ultralytics, sem multiplicar o tamanho do dataset em disco (o enriquecido offline ocupou cerca de 700 MB a mais e treinou 6× mais devagar por época).

#### Camada 4 — Versionamento do pipeline

O pipeline salvo com `A.save(...)` em `configs/augmentation.yaml` entra como dependência no `dvc.yaml` (estágio de enriquecimento) e como artefato no run do MLflow. Assim, qualquer mudança nas transformações é detectada pelo `dvc repro` e fica registrada no experimento.

---

# Exemplo de pipeline

Integrando MLflow e Albumentations ao fluxo já definido (SeaweedFS + DVC + FiftyOne + X-AnyLabeling):

Dataset anotado (DVC) → Albumentations (augmentation offline/online, `augmentation.yaml` versionado) → YOLO (treinamento) → MLflow (parâmetros, métricas, pesos no SeaweedFS) → FiftyOne (análise de erros) → MLflow Model Registry (`detector-faixas@producao`) → Detecção nas ortofotos → VLM (classificação)

# Resumo

**MLflow:** registra cada treino (parâmetros, métricas por época, pesos) e compara runs na interface web. Artefatos no SeaweedFS via S3. Model Registry com aliases define qual peso vai para a detecção.
**Albumentations:** aumenta o dataset aplicando a mesma transformação à imagem e às caixas. Cobre sombra, iluminação e oclusão, os principais modos de falha. Pipeline serializável em YAML e versionado pelo DVC.
**DVC + MLflow:** DVC diz *com quais dados* o modelo foi treinado; MLflow diz *que resultado* esse treino deu. O commit Git e o hash do `.dvc` ligam os dois.

---

# *Cheatsheet*

## MLflow

Este guia contém os principais comandos do **MLflow** divididos por categorias para o uso com o treino YOLO do projeto.

---

### 1. Instalação

```bash

pip install mlflow boto3              # boto3: artifact store S3 (SeaweedFS)  
uv pip install mlflow boto3           # Mais rápido
```

### 2. Servidor

```bash
# Local (artefatos em disco) — interface em http://localhost:5000
mlflow server --backend-store-uri sqlite:///mlflow.db --port 5000

# Artefatos no SeaweedFS (modo proxied)
export MLFLOW_S3_ENDPOINT_URL=http://localhost:8333 AWS_ACCESS_KEY_ID=admin AWS_SECRET_ACCESS_KEY=secret
mlflow server --backend-store-uri sqlite:///mlflow.db --artifacts-destination s3://mlflow-artifacts --host 0.0.0.0
```

*O bucket `mlflow-artifacts` precisa existir no SeaweedFS (`aws s3 mb s3://mlflow-artifacts`). No modo proxied, os clientes só precisam de `MLFLOW_TRACKING_URI`.*

---

### 3. Integração com Ultralytics

```bash
yolo settings mlflow=True                         # habilita o callback (False desabilita)
export MLFLOW_TRACKING_URI=http://localhost:5000  # sem ela, grava em runs/mlflow
export MLFLOW_EXPERIMENT_NAME=faixas/augmentation MLFLOW_RUN=baseline
```

| O que o callback registra | Quando |
| :--- | :--- |
| Hiperparâmetros (`imgsz`, `hsv_*`, `fliplr`...) | Início do treino |
| Métricas (`mAP50`, `mAP50-95`, losses) | A cada época |
| Pesos (`best.pt`, `last.pt`) e gráficos | Fim do treino |

---

### 4. API Python (métricas customizadas)

```python
mlflow.set_experiment("faixas/augmentation")
with mlflow.start_run(run_name="avaliacao"):       # ou run_id="<id>" para um run existente
    mlflow.log_params({"modelo": "yolo11n-obb"})
    mlflow.log_metrics({"tile_f1_050": 0.888})
    mlflow.log_artifact("data/reports/comparacao.json")
```

---

### 5. Model Registry

O `best.pt` precisa ser empacotado como MLflow Model (`pyfunc`) para entrar no registry:

```python
class DetectorFaixas(mlflow.pyfunc.PythonModel):
    def load_context(self, ctx): self.model = YOLO(ctx.artifacts["pesos"])
    def predict(self, ctx, tiles): return [r.obb.xyxyxyxyn.tolist() for r in self.model(list(tiles))]

mlflow.pyfunc.log_model(name="detector", python_model=DetectorFaixas(),
                        artifacts={"pesos": "best.pt"}, registered_model_name="detector-faixas")
MlflowClient().set_registered_model_alias("detector-faixas", "producao", version=1)
modelo = mlflow.pyfunc.load_model("models:/detector-faixas@producao")
```

---

### 6. Consulta e comparação

```python
runs = mlflow.search_runs(experiment_names=["faixas/augmentation"],
                          order_by=["metrics.`metrics/mAP50-95(B)` DESC"])
```

| Recurso na interface | Como usar |
| :--- | :--- |
| Comparar runs | Selecionar 2+ runs → *Compare* |
| Gráfico por época | Aba *Model metrics* do run |
| Filtrar runs | Barra de busca: `params.fliplr = "0.7"` |
| Baixar pesos | Aba *Artifacts* → `weights/best.pt` |

---

### 7. Limpeza

```bash
mlflow gc --backend-store-uri sqlite:///mlflow.db   # apaga runs marcados como deletados
```

---

## Albumentations

**Albumentations** é uma biblioteca de aumento de dados que transforma imagem e anotações (caixas, keypoints, máscaras) de forma consistente.

---

### 1. Instalação

```bash
pip install albumentationsx           # sucessor mantido (AGPL-3.0 / comercial); "albumentations" = original MIT
uv pip install albumentationsx        # Mais rápido
```

---

### 2. Pipeline básico (caixas YOLO alinhadas aos eixos)

```python
transform = A.Compose(
    [A.HorizontalFlip(p=0.5), A.RandomRotate90(p=0.5), A.RandomBrightnessContrast(p=0.5)],
    bbox_params=A.BboxParams(format="yolo", label_fields=["classes"]), seed=42,
)
out = transform(image=img, bboxes=[[0.5, 0.5, 0.2, 0.1]], classes=[0])
```

---

### 3. OBB via keypoints (formato do projeto)

Cada caixa OBB do YOLO tem 4 cantos normalizados. Eles são passados como keypoints em pixels:

```python
transform = A.Compose([...], keypoint_params=A.KeypointParams(format="xy", remove_invisible=False))
kps = (pts * [w, h]).reshape(-1, 2)                   # pts: (n_caixas, 4, 2) normalizados
out = transform(image=img, keypoints=kps)
novos_pts = np.clip(np.array(out["keypoints"]).reshape(-1, 4, 2) / [w, h], 0, 1)
```

*Para shear/perspectiva, refazer cada caixa com `cv2.minAreaRect` sobre os 4 pontos transformados.*

---

### 4. Preservando a máscara de arruamento

```python
via = (img.max(axis=2) > 0).astype(np.uint8)          # 1 = via, 0 = fora da via (preto)
out = transform(image=img, mask=via, keypoints=kps)
out["image"][out["mask"] == 0] = 0                    # reaplica o preto fora da via
```

*A máscara acompanha as transformações geométricas e é ignorada pelas fotométricas.*

---

### 5. Transforms úteis para ortofotos

| Problema | Transform | Exemplo |
| :--- | :--- | :--- |
| Sombra de prédios | `RandomShadow` | `A.RandomShadow(num_shadows_limit=(1, 3), p=0.3)` |
| Iluminação desigual | `Illumination` | `A.Illumination(mode="linear", p=0.3)` |
| Brilho/contraste | `RandomBrightnessContrast` | `A.RandomBrightnessContrast(0.2, 0.2, p=0.5)` |
| Exposição | `RandomGamma` | `A.RandomGamma(gamma_limit=(60, 160), p=0.3)` |
| Pintura desgastada / baixo contraste | `CLAHE` | `A.CLAHE(clip_limit=2.0, p=0.2)` |
| Resolução menor | `Downscale` | `A.Downscale(scale_range=(0.5, 0.9), p=0.2)` |
| Compressão JPEG | `ImageCompression` | `A.ImageCompression(quality_range=(60, 100), p=0.2)` |
| Ruído do sensor | `GaussNoise` | `A.GaussNoise(std_range=(0.02, 0.08), p=0.2)` |
| Oclusão (árvores, veículos) | `CoarseDropout` | `A.CoarseDropout(num_holes_range=(1, 4), p=0.3)` |
| Orientação da faixa | `RandomRotate90` | `A.RandomRotate90(p=0.5)` |

*Os nomes de parâmetros acima seguem a API 2.x; versões 1.x usam nomes diferentes (ex: `var_limit` em vez de  `GaussNoise`).*

---

### 6. Combinadores

```python
A.OneOf([A.RandomBrightnessContrast(), A.RandomGamma()], p=0.8)  # aplica exatamente uma
A.SomeOf([...], n=2)                                             # aplica n sorteadas
A.ReplayCompose([...])                                           # grava os parâmetros sorteados
```

*`OneOf` reproduz o comportamento atual do `enriquecer_dataset.py`, que sorteia uma única variante fotométrica.*

---

### 7. Visualização e conferência

*Para conferir as caixas transformadas, salvar a saída e usar `python -m scripts.transformacao.visualizar_labels`.*

---

### 8. Serialização e versionamento

```python
A.save(transform, "configs/augmentation.yaml", data_format="yaml")   # A.load(...) para carregar
mlflow.log_artifact("configs/augmentation.yaml")                     # registra no run do MLflow
```

```bash
dvc stage add -n enriquecer -d configs/augmentation.yaml -o data/processed/crosswalk_enriquecido \
              python -m scripts.transformacao.enriquecer_dataset
```

| Etapa | Ferramenta | Saída |
| :--- | :--- | :--- |
| Definição do augmentation | Albumentations | `configs/augmentation.yaml` |
| Geração do dataset enriquecido | `enriquecer_dataset.py` + DVC | `data/processed/crosswalk_enriquecido` |
| Treino | YOLO + callback MLflow | run com parâmetros, métricas e `best.pt` |
| Avaliação por tile | `avaliar.py` + `mlflow.log_metrics` | F1/P/R por limiar no mesmo run |
| Promoção | MLflow Model Registry | `detector-faixas@producao` |
