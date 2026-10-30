# Armazenamento

## SeaweedFS

O principal ponto deste arquivo será esclarecer o que ele é, como ele se compara  com RustFS, Ceph, MinIO/AlStor e Garage (outras ferramentas semelhantes), sua aplicação em YOLO + VLM em ortofotos . Ao final é discutido a possível alternativa:  GeoNode + COG + MinIO AlStor.

> **Obs:** o status de manutenção e licenciamento de projetos como MinIO e RustFS pode mudar. Recomenda-se verificar a documentação oficial antes de decidir. Este guia incorpora notas sobre alta disponibilidade, limites de objeto e desenvolvimento local, com fontes indicadas para cada afirmação relevante.

---

### O que é o SeaweedFS

SeaweedFS é um sistema de armazenamento de objetos distribuído, desenvolvido em Go, projetado para armazenar bilhões de arquivos e servir com latência baixa. Acabou evoluindo para ser um sistema completo de storage compatível com S3.

#### Arquitetura

Três componentes: **Master Server** (coordenador, sem dados), **Volume Server** (armazena os dados em volumes físicos) e **Filer** (metadados, hierarquia de diretórios, lida com API S3/WebDAV/NFS). O Master não guarda arquivos, ele apenas mapeia quais volumes existem e onde.

#### Needle

Cada arquivo é um "needle" (agulha) costurado em volumes de tamanho fixo (padrão 30 GB). Um volume é um único arquivo no disco. Isso reduz drasticamente o número de *nodes* do sistema de arquivos subjacente - algo ideal para milhões de tiles de ortofoto.

---

### Benefícios

#### 100% local

Roda em hardware próprio. Nenhum dado sai da rede interna. Chave para projetos com restrição de dados sensíveis (imagens de cidade, infraestrutura crítica).

#### Escala horizontal simples

Adicionar um Volume Server é suficiente para aumentar capacidade. Sem operações de rebalanceamento manual. O Master distribui automaticamente.

#### API S3 nativa

Boto3, rclone, MinIO client, GDAL com vsiS3 — todos funcionam apontando para o endpoint local. Aparentemente, para essa parte esse projeto não usará.

#### Eficiente para arquivos grandes

TIFFs de 10–50 GB são armazenados como streams. Possui suporte  a range requests HTTP — fundamental para Cloud Optimized GeoTIFF (COG) que lê janelas parciais.

#### Tiering automático

Volumes frios migram automaticamente para discos mais lentos (ou para armazenamento em tape/cold). Hot data fica em NVMe e cold em HDD, sem requirir  intervenção manual.

#### Overhead operacional baixo

Comparado ao Ceph: sem CRUSH maps, sem PGs, sem OSDs com configuração complexa. 

### Notas de implementação e limitações do SeaweedFS

#### Alta disponibilidade (HA)

- **Master Server**: usa o protocolo **Raft** para eleger um líder e manter a consistência do cluster. Com múltiplos masters, há failover automático.
- **Volume Server**: a replicação é configurável por política. O fator de replicação pode ser definido em strings como `000`, `001`, `010`, `100`, `200`, controlando cópias no mesmo rack, mesmo datacenter ou datacenters diferentes.
- **Replicação síncrona ou assíncrona**: depende da configuração e do nível de consistência desejado. Para dados críticos, priorize replicação síncrona; para maior throughput, a assíncrona.

#### Tamanho de objeto e chunking

O modelo de needle/volume é eficiente, mas arquivos muito grandes podem exigir configuração adequada. Em geral, o Filer fatia arquivos grandes em **chunks** e os distribui pelos volumes. Para TIFFs de 10–50 GB, talvez seja necessário validar:

- limite de tamanho por needle/chunk;
- configuração dos Volume Servers;

#### Desenvolvimento local com `weed mini`

Para ambientes de desenvolvimento ou testes rápidos, o SeaweedFS oferece o comando `weed mini`, que sobe Master, Volume Server, Filer e S3 Gateway em um único processo Isso reduz drasticamente o tempo de setup inicial.

---

### Comparativo com as demais alternativas

| Sistema | Modelo | Setup | Escala alvo | Ideal para este projeto |
| :--- | :--- | :--- | :--- | :--- |
| *SeaweedFS* | Distribuído, needle/volume | Baixo|GB → TB | Sim - equilíbrio custo/operação/escala |
| *RustFS* | Compatível com S3, erasure coding | Baixo | GB → TB | Parcialmente, com ressalvas: projeto em amarurecimento/instável, atua melhor para streams de dados. |
| Ceph | Distribuído full-featured (RGW, RBD, CephFS) | Alto (dias) | TB → EB | Overkill para equipes pequenas; operação complexa |
| MinIO | S3 nativo, erasure coding | Muito baixo | GB → PB | **Repositório arquivado em fev/2026, sem manutenção**; menos eficiente em muitos arquivos pequenos |
| AlStor (MinIO Enterprise) | MinIO + suporte comercial + features enterprise | Muito baixo | GB → PB | Custo de licença; herda dependência do ecossistema MinIO — verificar status |
| Garage | Distribuído leve, geo-aware | Baixo | GB → TB | Ideal para múltiplos datacenters; para projeto local, não traz vantagem sobre MinIO/SeaweedFS. |

#### Ceph

O Ceph é ótimo em escala de datacenter, mas exige conhecimento especializado. Para este projeto, não faz sentido usar ele.

#### MinIO/AlStor

Menor tempo até funcionar. Para projetos que já usam código S3, MinIO é plug-and-play em horas (novamente, não vem ao caso). O AlStor adiciona suporte comercial e features enterprise (replicação ativa-ativa, políticas avançadas de retenção) para ambientes com exigências de SLA.

**Atenção:** o MinIO arquivou o repositório open source em 12 de fevereiro de 2026, passando de "maintenance mode" para "no longer maintained". Não recomendado para novos projetos.

#### Diferencial do SeaweedFS

Quando há milhões de arquivos pequenos (tiles de 640×640 px) somados a poucos arquivos gigantes (ortofotos TIFF de 20–50 GB), o modelo needle/volume do SeaweedFS é mais eficiente que o erasure coding do MinIO e RustFS. Range requests via HTTP funcionam nativamente para COG.

#### Garage

O diferencial do Garage é a distribuição geográfica com tolerância a falha entre datacenters independentes (zonas), algo discrepante em relação ao projeto atual.

### Como aplicar no projeto YOLO + VLM + ortofotos

#### Camada 1 — Armazenamento das ortofotos brutas (TIFF)

Ortofotos de cidade chegam como arquivos TIFF de 10–50 GB cada. Armazenados diretamente no SeaweedFS via API S3. O Filer expõe um endpoint compatível com GDAL (vsiS3 + HTTP range requests), então ferramentas geoespaciais (QGIS, rasterio, GDAL) acessam sem download completo.

#### Camada 2 — Tiles de treinamento (PNG/JPG)

O pipeline de tiling gera centenas de milhares de recortes. SeaweedFS armazena eficientemente — o modelo needle garante que 500.000 arquivos pequenos não fragmentem o sistema de arquivos do host[reference:32]. Dataset versionado como prefixo S3, como esse exemplo: `s3://ortofoto/tiles/v1/train/`.

#### Camada 3 — Pesos e artefatos de modelo

Checkpoints PyTorch (.pt), configs de experimento, métricas MLflow podem ser armazenados no mesmo cluster SeaweedFS. Integração com MLflow via S3 artifact store apontando para o endpoint local, configurando `MLFLOW_S3_ENDPOINT_URL`.

#### Camada 4 — Resultados de inferência (detecções + VLM)

Saídas do YOLO (bounding boxes em GeoJSON com coordenadas reprojetadas) e descritores textuais do VLM (ex: LLaVA local) armazenados como objetos JSON. Exemplo de estrutura: `s3://resultados/run-id/tile-id.json`. A consulta pode ser feita por prefixo via ListObjects.

#### Camada 5 — Máscaras de via e dados auxiliares

Shapefiles/GeoTIFF de máscara de via,  dados de referência para validação e anotações manuais (YOLO label .txt)   podem ser guardados no mesmo ecossistema do S3. Acesso pode ser feito via DVC (Data Version Control) com remote S3 apontando para SeaweedFS.

### GeoNode + Cloud Optimized GeoTIFF + SeedweedFS

Esta alternativa troca o foco de "storage de objetos genérico" por "plataforma geoespacial completa". O GeoNode é uma plataforma web de catálogo e publicação de dados geoespaciais (baseado em GeoServer + GeoWebCache + Django). O COG é um formato TIFF com layout interno otimizado para leitura parcial remota.

#### O que é Cloud Optimized GeoTIFF (COG)

Um GeoTIFF normal armazena dados linha por linha. Um COG reorganiza internamente os dados em **tiles internas** (ex: 512×512) e adiciona **overviews** (pirâmides de resolução). Isso permite que qualquer cliente que saiba fazer HTTP range requests leia apenas a janela espacial necessária — sem baixar o arquivo inteiro.

#### GeoNode como catálogo

Interface web para publicar, descobrir e visualizar camadas geoespaciais. Integra com GeoServer (WMS/WFS/WCS), PostGIS e permite controle de acesso por usuário/grupo. Útil quando há múltiplas equipes acessando as ortofotos e resultados de detecção.

#### Pipeline com GeoNode + COG + SeaweedFS

1. Ortofoto TIFF bruta → converter para COG via `gdal_translate -of COG` ou `rio cogeo`.
2. COG armazenado no SeaweedFS (S3 local).
3. GeoNode publica o COG apontando para o endpoint do SeaweedFS como storage backend.
4. GDAL/rasterio acessa via `vsicurl` ou `vsiS3` com range requests — só lê o tile spatial necessário.
5. Resultados de detecção publicados como camadas WFS no GeoNode (GeoJSON → PostGIS → GeoServer).
6. Equipes  visualizam detecções sobrepostas à ortofoto no GeoNode via navegador.

---

### Comparação direta: SeaweedFS vs GeoNode + COG + SeaweedFS

| Dimensão | SeaweedFS | GeoNode + COG + SeaweedFS |
| --- | --- | --- |
| Foco principal | Storage de objetos eficiente para ML pipeline | Plataforma geoespacial + catálogo + visualização |
| Tempo até funcionar | Horas (3 binários + config) | Dias (GeoNode + GeoServer + PostGIS + SeaweedFS) |
| Curva de aprendizado | Baixa (API S3 padrão) | Alta (Django admin, GeoServer layers, CRS, projections) |
| Leitura parcial de TIFF | Sim (range requests HTTP) | Sim (COG + range requests, mais otimizado) |
| Integração YOLO/PyTorch | Direta (boto3, s3fs, DataLoader) | Direta (idem) |
| Integração VLM local | Direta (lê objetos S3) | Direta (idem) |
| Visualização dos resultados | Nenhuma nativa (precisa QGIS ou app custom) | Excelente (GeoNode web, WMS, overlay de camadas) |
| Versioning de datasets | Sim (prefixos S3 + DVC) | Sim ( + GeoNode tem versionamento básico de layers) |
| Escalabilidade de storage | Alta (adiciona Volume Servers) | Alta (idem) |
| Consumo de recursos | Baixo (Go, ~200 MB RAM) | Alto (Django + GeoServer + PostGIS + Java) |
| Maturidade geoespacial | Nenhuma nativa (storage agnóstico) | Alta (padrões OGC, WMS/WFS/WCS, CRS nativo) |
| Multi-usuário / acesso web | Requer app adicional | Nativo (GeoNode auth, grupos, ACL) |
| Custo de licença | Open source gratuito | Open source gratuito |

---

### Recomendação por perfil de projeto

#### Somente Machine Learning - SeaweedFS

Se o objetivo é mover rápido no treinamento e inferência YOLO + VLM, SeaweedFS é a escolha certa. Pipeline de dados podem ser criados inteiramente via API S3 (boto3, s3fs, DVC), sem dependências geoespaciais pesadas. Tiles, pesos, resultados e máscaras acabam por ficar no mesmo cluster.  Foca em operação simples, baixo overhead, e escala quando necessário. 

A visualização pode ser feita com QGIS lendo diretamente do endpoint S3.

#### Equipes com stakeholders não-técnicos - GeoNode + COG + SeaweedFS

Se o produto final inclui apresentar detecções para prefeituras, engenheiros de tráfego ou gestores que precisam visualizar resultados em mapas via browser, sem instalar nada, o GeoNode entrega isso nativamente. O pipeline de ML ainda roda em cima do SeaweedFS, e o GeoNode consome os COGs e GeoJSONs de resultado como camadas publicadas. Os gastos são concentrados na infraestrutura e na configuração inicial.

#### Híbrido

SeaweedFS atua como ferramenta de storage (ortofotos brutas, tiles, resultados JSON) e o GeoNode aponta para esse mesmo armazenamento via S3 para publicação de camadas finais. O pipeline de ML não interage com o GeoNode; só os GeoJSONs de resultado são publicados lá para visualização. Assim, o overhead do GeoNode não impacta o loop de treinamento.

# Versionamento e Rotulação

## DVC, X-AnyLabeling e FiftyOne

### DVC - Data Version Control

DVC é uma ferramenta open source que adiciona versionamento de dados e pipelines ML ao Git. Funciona como um "Git para arquivos grandes": o Git rastreia um arquivo `.dvc` de poucos bytes contendo o hash do dado, que redireciona ao dado real  num remote storage (local, S3, SeaweedFS, NFS):

- **Remote storage:** onde os dados reais ficam. Nesse caso é o SeaweedFS via S3.
- **.dvc file:** arquivo de metadados commitado no Git. Contém hash MD5/SHA256 do dado.
- **dvc.yaml:** define estágios do pipeline (dependências, outputs, comandos).
- **dvc.lock:** snapshot reprodutível de todo o pipeline.

### Uso do DVC

#### Exemplo de uso

1. **Inicialização:** `dvc init` dentro do repo Git. Cria estrutura `.dvc/`.

2. **Configuração do S3 local:** 
3- `dvc remote add -d seaweed s3://datasets/dvc-store` + `dvc remote modify seaweed endpointurl http://seaweedfs-host:8333`. Assim, os dados nunca saem da rede interna.

3. **Rastreamento:** `dvc add data/tiles/v1/` → gera `data/tiles/v1.dvc` com o hash. Depois, realiza commit do `.dvc` no Git.

4. **Versionamento:** `dvc push` → envia os dados para o SeaweedFS. Colaborador roda `dvc pull` e recebe exatamente os mesmos dados.

5. **Pipeline:** `dvc.yaml` com estágios: tiling → normalização → treino → avaliação. Cada estágio declara `deps` e `outs` com hash automático.

6. **Reprodução:** `dvc repro` reexecuta apenas estágios cujos inputs mudaram. Equivalente ao `make`, mas para ML.

7. **Experimentos:** `dvc exp run` + `dvc exp show` comparam métricas entre experimentos sem criar branches Git manualmente.

### Benefícios

#### Reprodutibilidade

Dado o mesmo commit  e o mesmo comando `dvc pull`, qualquer máquina na rede consegue reproduzir exatamente o mesmo estado de dados e pipeline. Isso é visto essencialmente  quando diferentes GPUs treinam variantes do modelo (importante).

#### Storage agnóstico

Funciona com S3, GCS, Azure, SSH, HDFS, HTTP,  e também com SeaweedFS via endpoint S3 customizado. Os dados nunca precisam ir para fora da rede.

#### Versionamento de datasets

Cada nova rodada de anotações gera uma nova versão do dataset. `git checkout v2-anotacoes` + `dvc checkout` restaura exatamente os tiles e labels daquela versão.

#### Pipeline declarativo (*stateless*)

O `dvc.yaml` documenta todo o pipeline de forma executável. Para usar ele, basta clonar o repositório, rodar `dvc repro` e o pipeline inteiro executa do zero.

#### Integração com Git (branches, tags, PR)

Feature branches do Git viram feature branches de dados. Tag `v1.0-release` no Git significa exatamente aquele dataset + modelo. Code review inclui revisão de mudanças nos dados.

#### Leve e sem servidor

DVC é um cliente CLI. Não precisa de servidor dedicado. O SeaweedFS já existente serve como remote. Contraste com LakeFS, que exige um servidor próprio rodando.

---

### Comparativo: DVC vs LakeFS vs Git LFS vs Deep Lake

| Sistema | Modelo mental | Servidor próprio | Pipeline ML | S3 local | Escala p/ este projeto |
| --- | --- | --- | --- | --- | --- |
| DVC | "Git para dados":  rastreia hashes, executa pipelines | Não (só remote storage) | Sim (dvc.yaml nativo) | Sim (endpoint custom) | Ideal — CLI leve, integra ao Git |
| LakeFS | "Git para data lakes": lida com branches e commits no próprio storage | Sim (servidor + Postgres) | Não nativo | Sim (expõe S3 API) | Poderoso mas pesado; melhor para equipes grandes com data lake estabelecido |
| Git LFS | Armazena binários grandes no Git com ponteiros | Depende do host (GitHub/Gitea/etc.) | Não | Não | Sem pipeline, sem experimentos, limite de banda em muitos hosts |
| Deep Lake | Tensor database para ML, datasets como arrays nD, integração com SQL e RAG | Não obrigatório | Parcial | Parcial (próprio formato) | Excelente para PyTorch DataLoader e otimização via GPU menos flexível para dados geoespaciais heterogêneos |

#### LakeFS

LakeFS é bom quando o storage já é um data lake S3 de múltiplos terabytes com dezenas de consumidores. Exige um servidor Postgres e um processo LakeFS rodando continuamente. Implementar isso nesse projeto seria um overhead gigantesca de complexidade.

#### Git LFS

Git LFS não possui extensão a pipelines, experimentos ou stages, sua única função é o armazenamento de binários grandes. Não permite `dvc repro` (reexecutar só o que mudou), tampouco comparar métricas entre experimentos.

---

### X-AnyLabeling

#### O que é

X-AnyLabeling é uma ferramenta de rotulação de imagens que integra modelos de IA (SAM, YOLO, Grounding DINO, etc.) diretamente na interface de anotação. Em vez de desenhar polígonos manualmente, o usuário clica em um objeto e o modelo segmenta automaticamente. É uma "evolução" do LabelMe com IA embutida.

#### Modelos integrados nativamente

**SAM / SAM2** — segmentação por clique (Meta AI). O usuário clica em um objeto, ele traça o polígono.\
**Grounding DINO** :  detecção por texto ("faixa de pedestre"). Encontra e marca automaticamente.\
**YOLO (qualquer versão)** : roda o próprio modelo treinado para pré-anotar novas imagens.\
**Custom model** : por exemplo, ele aceita um  modelo próprio  ONNX.

#### Fluxo/Pipeline

1. **Carregamento dos *tiles*** : Formato PNG/JPEG/JPG/etc  640 x 640  ou 512 x 512 recortado da ortofoto via pipeline DVC.

2. **Autoanotação**:  Por exemplo, com Grounding DINO: digitando "crosswalk", ele detecta todas as faixas de pedestre no tile com bounding boxes.

3. **Refinação**:  Usando SAM (*Segment Anything*), o usuário clica nas detecções incertas para gerar máscara de segmentação precisa em vez de bounding box retangular.

4. **Revisão humana**: Autoexplicativo. Falsos positivos (como telhados "listrados") são removidos aqui.

5. **Exportação**: formato YOLO (.txt), COCO JSON, Pascal VOC ou segmentação, diretamente para a pasta rastreada pelo DVC.

---

### FiftyOne (Voxel51)

FiftyOne é uma plataforma open source de curadoria, visualização e análise de datasets de visão computacional. Não é uma ferramenta de rotulação, ele é feito para complementá-lo: como identificar imagens problemáticas, duplicatas, amostras de difícil reconhecimento, e analisar onde o modelo erra com mais frequência.

#### Capacidades centrais

**Visualização interativa (GUI)**: possui integração com browser web local com filtros, tags e buscas por metadado.
**Uniqueness / embeddings**: detecta tiles quase duplicados.
**Hardness scoring**: identifica quais amostras o modelo acha mais difíceis.
**Evaluation**: compara predições com ground truth visualmente, por classe.
**Brain (UMAP/t-SNE)** — projeta embeddings em 2D para ver clusters do dataset.

#### FiftyOne + X-AnyLabeling

1. **FiftyOne analisa os tiles brutos**: calcula uniqueness, remove near-duplicatas (tiles quase idênticos do overlap do tiling). Em resumo, ele escolhe os mais relevantes para serem anotados.
2. **Envio do subset para anotação**: via integração com X-AnyLabeling ou por uma pasta nova.
3. **Rotulação**: com assistência dos modelos citados anteriormente. Depois, os labels YOLO são exportados.
4. **Versionamento pelo DVC**: o versionamento é aplicado ao novo dataset anotado (`dvc add`, `git commit`, `dvc push` para SeaweedFS).
5. **Treino**: o YOLO é treinado na nova versão do dataset.
6. **FiftyOne avalia o modelo trainado**: carrega predições e ground truth, mostra visualmente onde erra (falsos positivos de telhado, faixas não detectadas em sombra). Identifica os casos de falha para a próxima rodada de anotação.
7. **Loop**: o processo recomeça.

---

### Comparação

| Ferramenta | Tipo | IA embutida | Curadoria/análise | Local | Compartibilidade |
| --- | --- | --- | --- | --- | --- |
| X-AnyLabeling | Rotulação + IA | SAM, DINO, YOLO custom | Básica | Sim | Ideal para anotação assistida local |
| FiftyOne | Curadoria + avaliação | Embeddings, hardness, UMAP | Excelente | Sim | Ideal para análise de dataset e avaliação de modelo |
| Roboflow | Rotulação + plataforma | SAM, modelos pré-treinados | Média | Não (cloud obrigatório) | Descartado |
| CVAT | Rotulação profissional | Plugins (SAM parcial) | Básica | Sim (self-hosted) | Pequena, lida geralmente com modelos 3D e vídeos, bom para equipes,  e é mais pesado|
| LabelMe | Rotulação simples | Não | Não | Sim | Sem IA, sem curadoria:  muito lento para escala |
| Lightly AI | Curadoria / active learning | Embeddings, treinamento auto-suuervisionado | Excelente | Cloud (plano free limitado) | Descartado |

### Roboflow

A principal limitação é estrutural: ortofotos de cidades são dados sensíveis de infraestrutura pública. Roboflow exige upload para a nuvem deles. Não há como usar o plano pago de forma on-premise. Descartado por restrição de dados.

### Lightly AI

Lightly é excelente para curadoria por self-supervised learning — mas o plano gratuito tem limite de amostras e a versão enterprise também exige nuvem ou setup complexo on-premise. FiftyOne consegue entregar funcionalidades similares (uniqueness, embeddings UMAP), mas psuindo uma versão self-hosted.

### CVAT (como alternativa para equipes)

Se o projeto crescer para 3+ anotadores simultâneos, CVAT self-hosted (Docker Compose) tem gerenciamento de tarefas, filas de revisão e histórico de anotação. X-AnyLabeling é mais adequado para uso individual, enquanto CVAT é usado para equipes..

### VLM + FiftyOne (no loop de anotação)

Um VLM local (LLaVA, InternVL, Qwen) pode ser integrado ao FiftyOne para gerar descrições textuais automáticas de cada tile: "faixa de pedestre desgastada, sombra parcial, pavimento claro". Isso enriquece os metadados para filtragem e pode substituir parte da anotação manual em classes terciárias.

---

# Exemplo de pipeline

Integrando SeaweedFS com DVC, X-AnyLabeling e FiftyOne:

Ortofoto TIFF bruta → SeaweedFS (armazenamento) →  DVC (staging) → FiftyOne (curadoria) → X-AnyLabeling (anotação) → DVC (versionamento) → YOLO (treinamento) → DVC (staging) → FiftyOne (análise) → VLM (enriquecimento) → SeaweedFS (GeoJSON)

# Resumo

**SeaweedFS:** amazenamento de tudo - TIFFs brutos, tiles PNG, pesos .pt, GeoJSONs, anotações .txt. API S3 é local, nunca sai da rede.
**DVC:** versiona datasets e pipelines. Cada `git tag` corresponde a um estado exato de dados + modelo. `dvc repro` reexecuta do ponto de mudança.
**FiftyOne:** curador e avaliador. Elimina near-duplicatas antes de anotar. Após treino, mostra exatamente onde o modelo erra e prioriza os casos para a próxima rodada.
**X-AnyLabeling:** anotador assistido. SAM para segmentação precisa, Grounding DINO para auto-detecção por texto, modelo YOLO em treinamento para pré-rotular novas imagens.
**YOLO:** detector. Treinado nas anotações versionadas pelo DVC. Inferência sobre tiles mascarados (máscara de via, também no SeaweedFS).
**VLM local (LLaVA/InternVL):** descreve tiles em linguagem natural. Integrado ao FiftyOne como metadado por amostra. Útil para classes terciárias onde a anotação manual é escassa.

---

# *Cheatsheet*

## DVC

Este guia contém os principais comandos do **DVC (Data Version Control)** divididos por categorias para facilitar o uso no dia a dia de projetos de Machine Learning.

---

### 1. Configuração Inicial

```bash
dvc init                              # Inicializa o DVC no repositório Git
dvc config core.analytics false       # Opcional: Desativa coleta de dados anônimos
```

### 2. Sincronização do armazenamento

```bash
# Local (Outra pasta ou HD Externo)
dvc remote add -d meu_remoto /mnt/shared/dvc_cache

# Amazon S3
dvc remote add -d meu_remoto s3://meu-bucket-dados/projeto

# Google Drive
dvc remote add -d meu_remoto gdrive://0B79...id_da_pasta_drive

# Google Cloud Storage (GCS)
dvc remote add -d meu_remoto gs://meu-bucket/projeto
```

---

### 3. Gerenciamento

| Ação| Comando | Git |
| :--- | :--- | :--- |
| **Rastrear arquivo/pasta** | `dvc add dados/dataset.csv` | `git add dados/dataset.csv.dvc .gitignore` |
| **Enviar dados para a nuvem** | `dvc push` | *(Não precisa de comando Git)* |
| **Baixar dados do remoto** | `dvc pull` | Executado após um `git pull` |
| **Atualizar dados locais** | `dvc checkout` | Executado após um `git checkout <branch>` |

### 4. Verificação de estado

```bash
dvc status                            # Mostra mudanças nos dados locais vs cache/remoto
dvc data status                       # Visão detalhada do ciclo de vida dos arquivos
```

---

### 5. *Checkout*

```bash
git checkout 4a2b1c3                  # 1. Volta para o commit desejado no Git
dvc checkout                          # 2. Sincroniza e restaura os dados daquele commit
```

---

### 6. *Diff*

```bash
dvc diff                              # Compara os dados atuais com o último commit do Git
dvc diff HEAD~1                       # Compara dados atuais com a versão de 1 commit atrás
dvc metrics show                      # Exibe métricas de desempenho do modelo
```

---

### 7. Pipelines de Dados (`dvc.yaml`)

Serve para conectar os scripts, dados e outputs em um pipeline automatizado e reprodutível.

#### Criando Etapas (Stages)

- `-n`: Nome da etapa
- `-d`: Dependência (se mudar, a etapa precisa rodar de novo)
- `-o`: Output / Saída (o que a etapa gera e o DVC deve rastrear)

```bash
# Etapa de Processamento
dvc stage add -n processar \
              -d src/process.py -d dados/raw.csv               
              -o dados/clean.csv \
              python src/process.py

# Etapa de Treinamento
dvc stage add -n treinar \
              -d src/train.py -d dados/clean.csv   
              -o modelos/modelo.pkl \
              python src/train.py
```

#### Executando e Visualizando o Pipeline

```bash
dvc repro                             # Executa apenas as etapas modificadas ou desatualizadas
dvc dag                               # Mostra visualmente no terminal a árvore do pipeline (grafo)
```

---

### 8. Limpeza

```bash
dvc gc                                # Remove arquivos do cache local que não pertencem a nenhum commit
dvc gc --cloud                        # ATENÇÃO: Remove dados antigos do armazenamento remoto
```

---

## SeaweedFS

**SeaweedFS** é um sistema de arquivos distribuído para armazenar bilhões de arquivos e servi-los com rapidez. Um único binário `weed` expõe Master, Volume Server, Filer e S3 Gateway — tudo sobre os mesmos dados, com busca O(1) por blob.

---

### 1. Arquitetura

| Componente | Porta | Responsabilidade |
| :--- | :--- | :--- |
| **Master** (`weed master`) | 9333 | Rastreia volumes (não arquivos), atribui `fileId`. Não está no caminho de leitura. |
| **Volume** (`weed volume`) | 8080 | Armazena blobs em arquivos de volume append-only. 16 bytes de índice em memória por blob. |
| **Filer** (`weed filer`) | 8888 | Adiciona caminhos lógicos e diretórios; expõe HTTP, S3, WebDAV e FUSE. |

---

### 2. Inicialização

#### Instalação

```bash
curl -fsSL https://raw.githubusercontent.com/seaweedfs/seaweedfs/master/install.sh | bash
```

#### `weed mini` — Tudo em um processo (desenvolvimento / single-node)

```bash
# Com autenticação S3
AWS_ACCESS_KEY_ID=admin AWS_SECRET_ACCESS_KEY=secret S3_BUCKET=meu-bucket \
  weed mini -dir=./data

# Sem autenticação (desenvolvimento local)
weed mini -dir=./data
```

*Sobe Master, Volume, Filer e S3 Gateway de uma vez. Endpoint S3 em `http://localhost:8333`.*

#### Processos separados

```bash
weed master -mdir=./master_data                        # 1. Master
weed volume -dir=./vol_data -mserver=localhost:9333    # 2. Volume
weed filer  -master=localhost:9333                     # 3. Filer
weed s3     -filer=localhost:8888  -port=8333          # 4. S3 Gateway
```

#### Docker

```bash
docker run -p 8333:8333 -v weed-data:/data \
  -e AWS_ACCESS_KEY_ID=admin \
  -e AWS_SECRET_ACCESS_KEY=secret \
  -e S3_BUCKET=meu-bucket \
  chrislusf/seaweedfs
```

---

### 3. Operações com Arquivos

#### Via Filer (caminhos lógicos)

```bash
curl -F file=@ortofoto.tiff http://localhost:8888/dados/              # upload
curl http://localhost:8888/dados/ortofoto.tiff                        # download
curl -H "Accept: application/json" http://localhost:8888/dados/       # listar
```

#### Via S3 (AWS CLI)

```bash
aws configure set default.s3.endpoint_url http://localhost:8333

aws s3 cp ortofoto.tiff s3://datasets/raw/                            # upload
aws s3 ls s3://datasets/tiles/v1/ --recursive                         # listar prefixo
aws s3 rm s3://datasets/tiles/v1/ --recursive                         # deletar prefixo

# Range request (leitura parcial para COG)
aws s3api get-object --bucket datasets --key raw/ortofoto.tiff \
  --range "bytes=0-1023" chunk.bin
```

---

### 4. Replicação

Flag `-defaultReplication` no Master — string `XYZ` onde **Z** = cópias no mesmo servidor, relevante para uso local com um único nó ou dois servidores (X e Y não se aplicam para nosso caso):

| Código | Descrição |
| :--- | :--- |
| `000` | Sem replicação (padrão). |
| `001` | 2 cópias em 2 servidores diferentes (mínimo: 2 Volume Servers). |

---

### 5. Integrações úteis

```bash
weed filer.mount -filer=localhost:8888 -dir=/mnt/seaweedfs   # mount FUSE local
weed webdav      -filer=localhost:8888                        # acesso WebDAV
```

---

### 6. Manutenção

```bash
weed shell               # Prompt interativo do cluster
```

```bash
cluster.status           # Estado do cluster
volume.list              # Lista volumes, tamanhos e ocupação
volume.vacuum            # Compacta blobs deletados (libera espaço em disco)
volume.fix.replication   # Corrige réplicas faltantes
```

---

## FiftyOne

**FiftyOne** é uma plataforma open source de curadoria, visualização e avaliação de datasets de visão computacional. Roda localmente com interface web - os dados nunca saem da rede.

---

### 1. Instalação

```bash
pip install fiftyone                  # Instalação base
pip install fiftyone-brain            # Brain: uniqueness, embeddings, hardness

# Linux: o pip do fiftyone não inclui o binário MongoDB — instalar separado:
pip install fiftyone-db-ubuntu2204    # Ubuntu 22.04+
# pip install fiftyone-db-rhel        # Red Hat / CentOS
```

---

### 2. Carregando Datasets

#### Pasta de imagens (tiles PNG brutos, sem labels)

```python
import fiftyone as fo

dataset = fo.Dataset.from_images_dir(
    "/mnt/seaweedfs/tiles/v1/",       # pasta com os tiles recortados da ortofoto
    name="ortofoto-tiles-v1",
)
```

#### Formato YOLO (tiles + labels .txt)

```python
dataset = fo.Dataset.from_dir(
    dataset_dir="/mnt/seaweedfs/tiles/v1/",
    dataset_type=fo.types.YOLOv5Dataset,
    name="ortofoto-tiles-v1-anotado",
)
```

#### Via S3 / SeaweedFS (boto3 + s3fs)

```python
import s3fs, fiftyone as fo

fs = s3fs.S3FileSystem(
    key="admin", secret="secret",
    client_kwargs={"endpoint_url": "http://localhost:8333"},
)
# Montar como pasta local ou iterar caminhos para Dataset.from_images()
paths = ["s3://datasets/tiles/v1/" + f for f in fs.ls("datasets/tiles/v1/")]
dataset = fo.Dataset.from_images(paths, name="ortofoto-seaweed-v1")
```

---

### 3. Visualização Interativa (App)

```python
session = fo.launch_app(dataset)      # Abre no browser em http://localhost:5151
fo.launch_app(dataset, remote=True)   # Servidor headless (acesso por SSH tunnel)
```

| Recurso no App | Como usar |
| :--- | :--- |
| Filtrar por tag | Painel esquerdo → Tags → selecionar `reviewed`, `hard`, etc. |
| Filtrar por label | Painel esquerdo → Labels → classe (ex: `crosswalk`) |
| Filtrar por confiança | Barra deslizante no painel de Labels |
| Inspecionar sample | Clique no tile → overlay de bounding boxes e metadados |

---

### 4. Curadoria com Brain

#### Uniqueness — encontrar near-duplicatas e tiles redundantes

```python
import fiftyone.brain as fob

# Requer torch instalado (pip install torch --index-url https://download.pytorch.org/whl/cpu)
fob.compute_uniqueness(dataset)       # Adiciona campo `uniqueness` (0 = duplicata, 1 = único)

# Alternativa sem torch: passar embeddings pré-computados (histograma de cor)
import numpy as np
from PIL import Image

def color_histogram(filepath, bins=32):
    img = Image.open(filepath).convert("RGB").resize((64, 64))
    arr = np.array(img)
    hist = np.concatenate([np.histogram(arr[:,:,c], bins=bins, range=(0,256))[0] for c in range(3)])
    return hist.astype(np.float32) / (np.linalg.norm(hist) + 1e-8)

embeddings = np.stack([color_histogram(s.filepath) for s in dataset.iter_samples()])
fob.compute_uniqueness(dataset, embeddings=embeddings)

# Selecionar os 20% menos únicos (candidatos a remover antes de anotar)
low_uniq = dataset.sort_by("uniqueness").limit(int(0.2 * len(dataset)))
low_uniq.tag_samples("near-duplicate")
```

#### Similarity / Embeddings — clustering visual (UMAP)

```python
fob.compute_similarity(
    dataset,
    model="clip-vit-base32-torch",    # embeddings visuais via CLIP
    brain_key="img_sim",
)
# No App: painel Brain → img_sim → scatter plot 2D dos tiles por similaridade visual
```

#### Hardness — amostras que o modelo acha mais difíceis

```python
fob.compute_hardness(dataset, "predictions")   # requer campo de predições carregado
# Adiciona campo `hardness`; altos valores = tiles ambíguos para o modelo
dataset.sort_by("hardness", reverse=True).tag_samples("hard")
```

---

### 5. Avaliação de Modelo

```python
# Carregar predições do YOLO (arquivo JSON de detecções ou via SDK Ultralytics)
from ultralytics import YOLO
import fiftyone.utils.ultralytics as fou

model = YOLO("runs/detect/train/weights/best.pt")
fou.add_yolo_detections(dataset, model, label_field="predictions")

# Avaliar contra ground truth
results = dataset.evaluate_detections(
    "predictions",
    gt_field="ground_truth",
    eval_key="eval",
    iou=0.5,
)

results.print_report()                # mAP, precision, recall por classe
results.plot_confusion_matrix()       # matriz de confusão interativa
```

#### Inspecionar erros por tipo

```python
# Filtrar falsos positivos (FP) — detecções sem GT correspondente
fp_view = dataset.filter_labels("predictions", fo.ViewField("eval") == "fp")
session.view = fp_view                # Exibe no App somente os tiles com FP

# Filtrar falsos negativos (FN) — GT sem predição correspondente
fn_view = dataset.filter_labels("ground_truth", fo.ViewField("eval") == "fn")
```

---

### 6. Integração com o Projeto

#### Enriquecer tiles com descrição do VLM local

```python
# Após inferência do LLaVA/InternVL, adicionar descrição como metadado por sample
for sample in dataset:
    sample["vlm_descricao"] = gerar_descricao_vlm(sample.filepath)  # sua função
    sample.save()

# Filtrar no App por conteúdo textual do campo VLM
dataset.match(fo.ViewField("vlm_descricao").contains_str("sombra"))
```

#### Exportar subset curado para anotação no X-AnyLabeling

```python
subset = dataset.match_tags("hard").match_tags("near-duplicate", bool=False)
subset.export(
    export_dir="/mnt/seaweedfs/tiles/v1-subset-anotacao/",
    dataset_type=fo.types.ImageDirectory,
)
# → pasta entregue ao X-AnyLabeling para anotação assistida
```

---

### 7. Exportação e Loop com DVC

```python
# Após anotação no X-AnyLabeling, recarregar labels e exportar em YOLO
dataset.export(
    export_dir="data/tiles/v2-anotado/",
    dataset_type=fo.types.YOLOv5Dataset,
    label_field="ground_truth",
)
```

```bash
# Versionar o novo dataset anotado com DVC
dvc add data/tiles/v2-anotado/
git add data/tiles/v2-anotado.dvc .gitignore
git commit -m "dataset: adiciona tiles curados FiftyOne + anotação v2"
dvc push # envia para SeaweedFS (remote S3 configurado)
```

| Etapa | Ferramenta | Saída |
| :--- | :--- | :--- |
| Curadoria pré-anotação | FiftyOne Brain (uniqueness) | subset de tiles relevantes |
| Anotação assistida | X-AnyLabeling (SAM, DINO) | labels YOLO `.txt` |
| Versionamento | DVC + SeaweedFS | `data/tiles/v2-anotado.dvc` no Git |
| Treinamento | YOLO | pesos `best.pt` |
| Avaliação pós-treino | FiftyOne evaluate_detections | mAP, FP/FN por tile |
| Enriquecimento | VLM local (LLaVA) | campo `vlm_descricao` por sample |

---

---

# 🧪 Relatório de Teste

> **Sobre**
> Esta seção registra os resultados de um teste prático executado em ambiente isolado, usando os arquivos reais do repositório (`data/img/H10/h10.tif`) como dados de entrada. **Nenhum arquivo fora do sandbox foi modificado.** O objetivo foi verificar se os comandos do cheatsheet acima funcionam tal como escritos — e corrigir os que não funcionaram.

---

## Sandbox

<details>
<summary><strong>Especificações técnicas (clique para expandir)</strong></summary>

| Item | Valor |
| :--- | :--- |
| Sistema | Linux (Ubuntu 22.04) |
| Python | 3.11.16 |
| Sandbox path | `/tmp/.../scratchpad/sandbox/` |
| Dados de entrada | `data/img/H10/h10.tif` — 64 MB, 5336 × 4002 px, 3 bandas |
| Tiles gerados | 25 × PNG 256 × 256 px (via rasterio) |
| SeaweedFS | v4.51 (`weed` binary, linux\_amd64) |
| DVC | 3.67.1 + dvc-s3 3.3.0 |
| FiftyOne | 1.22.1 + fiftyone-brain 0.25.0 |
| fiftyone-db-ubuntu2204 | 0.4.0 (MongoDB embutido) |
| boto3 / s3fs | 1.43.117 / 2026.9.0 |

</details>

---

## O que funcionou

### SeaweedFS — `weed mini`

**Como:** download do binário oficial, `weed mini -dir=./data` em processo único.

**O que foi validado:**

- **Upload via Filer** (porta `8888`):

  ```bash
  curl -F "file=@tile.png" http://localhost:8888/tiles/
  # → {"name":"tile.png","size":105072}
  ```

- **Download via Filer** com verificação de integridade:

  ```bash
  curl http://localhost:8888/tiles/tile.png -o downloaded.png
  md5sum tile.png downloaded.png   # ✓ idênticos
  ```

- **API S3** (porta `8333`) via boto3:

  ```python
  s3.create_bucket(Bucket="datasets")                          # ✓
  s3.put_object(Bucket="datasets", Key="tiles/v1/tile.png")   # ✓
  s3.get_object(Bucket="datasets", Key="tiles/v1/tile.png")   # ✓
  ```

> **Nota sobre credenciais:** `weed mini` sem `-s3.config` aceita qualquer string como `access_key`/`secret_key`. Para produção, criar um `s3config.json` com identidades reais.

---

### DVC — versionamento completo

**Como:** repo Git zerado no sandbox, remote apontando para pasta local (simulando o SeaweedFS).

**Fluxo validado passo a passo:**

| Passo | Comando | Resultado |
| :---: | :--- | :--- |
| 1 | `dvc init` | ✅ Estrutura `.dvc/` criada |
| 2 | `dvc remote add -d local_remote <path>` | ✅ Remote configurado |
| 3 | `dvc add data/` | ✅ `data.dvc` gerado com hash SHA256 |
| 4 | `dvc push` | ✅ **26 files pushed** ao remote |
| 5 | `git clone <sandbox-repo> <clone-dir>` | ✅ Clone sem dados (só `.dvc`) |
| 6 | `dvc pull` (no clone) | ✅ **25 tiles recuperados** — idênticos aos originais |

---

### 🔍 FiftyOne — curadoria (com ajustes)

**Como:** 25 tiles carregados do sandbox, uniqueness calculado, subset exportado.

**Funcionamento:**

```python
dataset = fo.Dataset.from_images_dir("/sandbox/tiles/", name="sandbox-tiles")
# → Dataset: name=sandbox-tiles, media_type=image, num_samples=25

fob.compute_uniqueness(dataset, embeddings=embeddings)  # ver ajuste 2
dataset.sort_by("uniqueness").limit(5).tag_samples("near-duplicate")

subset = dataset.match_tags("near-duplicate", bool=False)  # ver ajuste 3
subset.export(export_dir="/sandbox/tiles-curated/", dataset_type=fo.types.ImageDirectory)
# → 20 de 25 imagens exportadas
```

---

## Correções aplicadas 

### Fix 1 — MongoDB não incluído no `pip install fiftyone` no Linux

> **Onde:** ao executar qualquer operação FiftyOne, o processo trava aguardando MongoDB.
>
> **Por que:** o `fiftyone` no PyPI para Linux não empacota o binário `mongod`. Sem ele, o FiftyOne não consegue inicializar seu banco interno.
>
> **Correção:**
>
> ```bash
> pip install fiftyone-db-ubuntu2204   # Ubuntu 22.04+
> # pip install fiftyone-db-rhel       # Red Hat / CentOS
> ```

---

### Fix 2 — `compute_uniqueness` requer PyTorch

> **Onde:** `fob.compute_uniqueness(dataset)` falha com `ImportError: torch not found` quando torch não está instalado.
>
> **Por que:** o modelo padrão de embeddings do Brain é baseado em PyTorch. Sem o pacote, o download do modelo não é possível.
>
> **Correção:**
> Adicionada alternativa com embeddings pré-computados via histograma de cor (numpy + PIL) — funciona sem GPU e sem torch, suficiente para detecção de near-duplicatas.

---

### Fix 3 — `dataset.exclude_tags()` não existe na v1.22

> **Onde :** `dataset.match_tags("hard").exclude_tags("near-duplicate")` lança `AttributeError`.
>
> **Por que:** o método `exclude_tags` foi renomeado em versões recentes. Na v1.22 o equivalente é `match_tags(tag, bool=False)`.
>
> **Correção:**
>
> ```python
> # Antes
> dataset.match_tags("hard").exclude_tags("near-duplicate")
>
> # Depois
> dataset.match_tags("hard").match_tags("near-duplicate", bool=False)
> ```

---

## O que falta 

<details>
<summary><strong>Componentes não testados e pré-requisitos para cada um</strong></summary>

### X-AnyLabeling

É uma aplicação Qt com interface gráfica. Exige variável `DISPLAY` ou servidor X11/Wayland — indisponível em ambiente headless.

**Uso:**

```bash
pip install x-anylabeling
x-anylabeling          # abre a GUI no desktop
```

Ou via AppImage pré-compilado (sem instalação): disponível em [github.com/CVHub520/X-AnyLabeling/releases](https://github.com/CVHub520/X-AnyLabeling/releases).

---

### VLM local (LLaVA / InternVL / Qwen)

Não testado (ausência de instalação da estrutura)

**Uso (via Ollama):**

```bash
ollama pull llava:7b
ollama serve &
# Python: chamar API HTTP localhost:11434
```

---

### YOLO training +  FiftyOne

Não-testado: requer dataset anotado em formato YOLO (`.txt` + `data.yaml`), que por sua vez depende do X-AnyLabeling ter anotado os tiles.

**Pré-requisitos:**

1. Tiles anotados pelo X-AnyLabeling
2. `pip install ultralytics`
3. `yolo train data=data.yaml model=yolo11n.pt epochs=50`
4. `fiftyone.utils.ultralytics.add_yolo_detections(...)` — testável após treino

---

### DVC + SeaweedFS S3 real

**O que foi testado:** remote local (pasta). A integração S3 real requer:

```bash
dvc remote add -d seaweed s3://datasets/dvc-store
dvc remote modify seaweed endpointurl http://localhost:8333
dvc remote modify seaweed access_key_id admin
dvc remote modify seaweed secret_access_key secret
```

</details>

---

## Status

```text
Ortofoto TIFF → SeaweedFS  ✅ validado
              → DVC        ✅ validado
              → FiftyOne   ✅ validado (3 fixes aplicados)
              → X-AnyLabeling  ⏭ GUI — não testado
              → YOLO treino    ⏭ requer anotações
              → FiftyOne eval  ⏭ requer modelo treinado
              → VLM local      ⏭ requer GPU + modelo
              → SeaweedFS GeoJSON  ⏭ requer inferência
```

> **Resumo:** o núcleo de armazenamento e versionamento, e a camada de curadoria pré-anotação estão validados e funcionando. O restante do pipeline depende de infraestrutura (GPU, display) ou de dados que só existirão após a primeira rodada de anotação manual.
