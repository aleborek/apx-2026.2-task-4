# Ideias para melhorias futuras (2026-2)

## Anotar imagens originais

Anotar as imagens *originais* em vez dos *tiles*, e com todas
as classes possíveis, o que traria o vantagem de poder:

- Alterar o tamanho dos tiles sem refazer as anotações
- Filtrar dinamicamente as classes desejadas ao gerar os tiles

Isso daria um valor maior para as anotações, e reduziria muito trabalho manual.

Os passos seriam:

- 1. Anotar imagens originais com todas as classes
- 2.1. Definir o tamanho e overlap dos tiles
- 2.2. Definir as classes dos tiles
- 3.1. Gerar dinamicamente os tiles (em `images/`)
- 3.2. Gerar para cada tile, por exemplo, um JSON do X-AnyLabeling para
  visualização (em `images/`)
- 3.3. Gerar os labels da (em `labels/`)
- 3.4. Gerar o `classes.txt` com apenas as classes desejadas

## Classes

- Gerar mais de um modelo (cada um com classes diferentes),
  permitindo melhores identificações de classes similares
- Utilizar subclasses

## Cruzar dados geográficos

Utilizar dados do OpenStreetMap ou camadas do IPPUC para:

- Obter locais de maior probabilidade de certas sinalizações
- Obter locais exatos de algumas sinalizações

Isso pode facilitar a montagem do dataset ou uma melhor validação da VLM.

## Máscaras

- Testar impacto de cores diferentes
- Expandir máscaras para reduzir o ruído das quadras
- Suavizar máscaras para reduzir falhas

## Pré-tratamento

- Usar a camada EIXO_RUA para ajudar filtrar as imagens sem sinalização
- Tratar sombras
- Segmentação
- Estudar melhor diferentes tamanhos de tiles

## Treino

- Explorar melhor o *hyperparameter tuning*
- Explorar etapa de validação (depois do treino)
- Testar tamanhos diferentes de tiles

## Dataset

- Aproveitar/integrar datasets públicos
- Usar de scripts de corte de tiles (como usado na pipeline de inferência)
  e separação automática do dataset em `train/`, `val/` e `test/`
- Usar ferramentas específicas para versionamento de dataset
  (ou de dados grandes em geral), em nuvem própria

## Anotações

- Criar guidelines de anotação, para padronizar as anotações feitas por
  diferentes pessoas, por exemplo:
  - não deixar partes das caixas delimitadoras para fora, tentando cobrir a
    maior parte da sinalização dentro dos limites da imagem com uma única caixa
  - não anotar quando a parte da sinalização em uma imagem é muito pequena

## Detecção

- Explorar melhor os parâmetros de detecção
- Explorar paralelismo e batches
- Remover duplicados
- Classificar níveis de nitidez das sinalizações detectadas
- Identificar quando detecções próximas se referem a uma única sinalização
- Se houver sobreposição grande entre duas classes, deixar a com mais confiança
- Reduzir interferência de carros em cima de sinalização,
  através da identificação deles
- Elaborar forma de juntar detecções da mesma sinalização em imagens diferentes

## Camada final

- Transformação de pixel da deteção para coordenada real
- Gerar camada com:
  - Visualização no QGIS
  - Boa integração com o sistema web do IPPUC

## VLM

- Melhorar a alimentação de dados de contexto para a LLM
- Estudar melhor a quantização de LLMs para melhorar o desempenho computacional
  em máquinas mais fracas
- Melhorar a forma de lidar com as diferentes interfaces que cada LLM fornece
  (em um script único)
- Validar com LLM apenas quando houver confiança abaixo de um limite

## Deploy

- Preparar container
- Selecionar as etapas da pipeline pela linha de comando

## Levantamento

- Levantar melhor as ferramentas usadas na prática, entrando em contato com
  profissionais da área
- Levantar melhor as pesquisas similares que já foram realizadas
