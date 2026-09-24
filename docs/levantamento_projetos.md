# Levantamento de Estudos e Projetos Existentes

Levantamento de alguns projetos/estudos existentes para compreender melhor o problema, de forma resumida.

**Métricas de Desempenho utilizadas nos artigos**:
* TP: Verdadeiros Positivos, FP: Falsos Positivos, FN: Falsos Negativos, M: total de deteções (TP + FP), GT: total de elementos reais (*ground truth*).
* **Correção/Precisão (Correctness/Precision)** = TP/M.
* **Completeza / Revocação (Completeness / Recall)** = TP/GT.
* **F1-score** = 2 * (Precisão * Recall) / (Precisão + Recall). Só será alto se tanto a precisão quanto a revocação forem satisfatórias simultaneamente.
* **Qualidade / IoU (Intersection over Union)** = TP / (TP + FP + FN). Mede a sobreposição entre a predição e o *ground truth*. Também definido como a razão entre a área de interseção e a área de união entre a predição e o *ground truth*.
* **mAP50** = média da precisão em diferentes limiares de confiança, considerando apenas predições com IoU >= 0,5.
* **mAP50-95** = média da precisão em diferentes limiares de confiança, considerando predições com IoU variando de 0,50 a 0,95.

---

## Síntese Comparativa dos Estudos

| Aspecto | Estudo 1 (Leon County - MDPI) | Estudo 2 (CrosswalkNet - arXiv) | Estudo 3 (Berriel et al. - IEEE) | Estudo 4 (HD Maps - CVPR) |
| :--- | :--- | :--- | :--- | :--- |
| **Paradigma** | Detecção (HBB) + Segmentação multitarefa | Detecção por Caixas Orientadas (OBB) | Classificação Binária (Patch-level) | Segmentação Semântica + MRF |
| **Arquitetura Base** | YOLOv5m + MTRE (ResNet50) | YOLOv8-Large modificado (Soft-CBAM + SPPF) | VGG-16 / AlexNet / GoogLeNet | FCN (VGG) + Structured Forests |
| **Pré-processamento** | Buffer vetorial de vias ($\approx 30\text{ m}$) + Tiling ($512\times512$) | Apenas Tiling ($1024\times1024$) sem corte de arruamento | Centralização por coordenadas de API ($200\times200$) | Buffer vetorial de vias ($\pm 15\text{ m}$) + Acumuladores 1D | 
| **Formato de Saída** | Bounding Box retangular e máscaras raster | Polígonos OBB rotacionados em Shapefile | Rótulo booleano por coordenada | Polilinhas e polígonos de faixas/bordas |
| **Alvos Principais** | Ciclovias e travessias | Faixas de pedestres | Faixas de pedestres | Faixas de pista, calçadas e vagas |
| **Gargalo Principal** | Oclusão por árvores e sombras | Demanda por HPC/GPU de alta performance | Não gera geometria vetorial do objeto | Falha em cruzamentos e curvas complexas |

---

## Informações mais importantes para a Task

1. **Adoção de Bounding Boxes Orientadas (OBB):**
   * Os resultados do Estudo 2 comprovam que caixas alinhadas aos eixos (HBB convencional) falham em vias diagonais e cruzamentos em ângulo, gerando sobreposições excessivas e falsos positivos de asfalto circundante. A equipe deve rotular a base de dados piloto já no padrão OBB (formato DOTA/YOLO-OBB) ou polígonos.

2. **Validação do Pré-processamento por Máscara de Vias (Buffer SIG):**
   * O Estudo 2 optou por não filtrar o arruamento e sofreu com falsos positivos em telhados listrados e garagens privadas. Já os Estudos 1 e 4 confirmam que aplicar uma máscara baseada no arruamento vetorial (base cartográfica de Curitiba) reduz drasticamente a área de inferência, corta o ruído fora da caixa de rolamento e economiza poder computacional.

3. **Estratégia de Fatiamento com Sobreposição (*Tiling with Overlap*):**
   * Ortomosaicos municipais possuem dimensões gigantescas (gigapixels). Fatiar as imagens em blocos menores (ex.: $640\times640$ ou $1024\times1024$) com uma sobreposição de 10% a 20% nas bordas — seguida de NMS pós-inferência — é essencial para não perder feições cortadas nas divisas dos blocos.

4. **Tratamento de Oclusões e Desgaste (Sombras e Pinturas Apagadas):**
   * Todos os quatro estudos apontaram copas de árvores e sombras de edifícios altos como a principal causa de falsos negativos. Módulos de atenção espacial (como o Soft-CBAM) e *data augmentation* rigoroso focado em contraste/iluminação devem ser priorizados no treinamento do modelo piloto.

5. **Pipeline Direto de Vetorização (Pixel $\rightarrow$ Vetor):**
   * Devido a integração com ambientes SIG (Shapefile, GeoJSON ou GeoPackage em SIRGAS 2000 / UTM 22S), o pipeline de inferência em python deve acoplar bibliotecas geoespaciais (como `rasterio`, `geopandas` e `shapely`) para converter as coordenadas locais de predição do modelo em coordenadas cartográficas georreferenciadas de forma automática.


---

## Estudo 1: Automated Detection of Pedestrian and Bicycle Lanes from High-Resolution Aerial Images by Integrating Image Processing and Artificial Intelligence (AI) Techniques

[Link para o artigo](https://www.mdpi.com/2220-9964/14/4/135)

### Requisitos

* **Escopo**
  * **Objetivo Geral:** Automatizar a detecção, extração e mapeamento geoespacial de demarcações de ciclovias (*bicycle lanes*) e vias/faixas de pedestres (*pedestrian lanes*) a partir de ortofotos aéreas de altíssima resolução.
  * **Área de Aplicação:** Vias públicas estaduais (*ON system*) e municipais/locais (*OFF system*) no condado de Leon County, Flórida (EUA), incluindo áreas urbanas (Tallahassee) e rurais.
  * **Finalidade:** Alimentar o inventário de características viárias (*Roadway Characteristics Inventory - RCI*) de agências governamentais (como FDOT e USDOT), auxiliando na fiscalização de sinalizações desbotadas, planejamento de mobilidade ativa e correlação com estatísticas de sinistros (acidentes) de trânsito.

* **Métodos**
  * **Pré-processamento Geoespacial:**
    * Filtragem por intersecção com a camada vetorial (*shapefile*) de eixos de vias (*centerlines*).
    * Criação de um *buffer* de 100 pés (~30,5 m) em torno dos eixos viários para mascarar e remover áreas externas ao leito carroçável, reduzindo ruído e volume de dados.
    * Fatiamento (*tiling*) das ortofotos em recortes menores ($512\times512$ pixels a 0,5 pés/pixel) para viabilizar o processamento computacional.
  * **Arquiteturas de Deep Learning:**
    * **Detecção de Ciclovias:** Uso da arquitetura YOLOv5m para predição de caixas delimitadoras (*bounding boxes*) em torno dos símbolos e demarcações cicloviárias.
    * **Segmentação de Pedestres:** Framework multitarefa MTRE (*Multi-Task Road Extractor*) com arquitetura *Hourglass* e *backbone* ResNet50, integrando predições conjuntas de segmentação de pixels e orientação angular da via.
  * **Pós-processamento:**
    * Aplicação de Supressão Não-Máxima (*Non-Maximum Suppression* - NMS) com corte de sobreposição de 10% para eliminar duplicatas entre bordas de recortes adjacentes.
    * Vetorização dos resultados para shapefiles de pontos/polígonos e rasters segmentados para uso em GIS.

* **Ferramentas**
  * **GIS e Pré-processamento:** ArcGIS Pro e ArcGIS ModelBuilder (gerenciamento de *mosaic datasets*, criação de *buffers*, corte e anotação via *Deep Learning Toolbox*).
  * **Modelos de Visão Computacional:** YOLOv5 (versão média - YOLOv5m) e MTRE (*Hourglass* + ResNet50).
  * **Bases de Dados:**
    * Ortofotos aéreas de alta resolução (0,25 a 1,5 pés/pixel, predominância de 0,5 pés/pixel) do sistema APLUS (*Aerial Photo Look-Up System* - FDOT).
    * Base cartográfica vetorial de vias públicas do Florida Department of Transportation (FDOT).

* **Resultados**

| Categoria / Modelo | Limiar / Configuração | Completeza (Recall) | Correção (Precisão) | F1-Score |
| :--- | :--- | :--- | :--- | :--- |
| Ciclovia (YOLOv5) | Confiança a 75% | 58,36% | 99,35% | 73,53% |
| Ciclovia (YOLOv5) | Confiança a 25% | 81,87% | 89,43% | 85,48% |
| Ciclovia (YOLOv5) | Confiança a 10% | 88,92% | 81,55% | 85,08% |
| Pedestre (MTRE) | Segmentação Global | 73,42% | 52,91% | 61,50% |

  * **Mapeamento:** Extração e vetorização direta de 1.702 elementos cicloviários e 1.391 segmentos de pedestres integrados ao inventário espacial do condado de Leon.
* **Problemas**
  * **Oclusão e Sombreamento:** Copas de árvores sobre as pistas (*tree canopies*) e sombras de edifícios altos causaram falsos negativos significativos e quebra de continuidade nos vetores.
  * **Pinturas Desgastadas/Apagadas:** Sinalizações com desgaste ou desbotamento apresentaram scores de confiança muito baixos, exigindo a redução dos limiares de detecção (o que elevou a taxa de falsos positivos).
  * **Dificuldade na Segmentação de Calçadas/Pedestres:** Baixa precisão (52,91%) devido à falta de padronização visual, variação de pavimentação e mistura espectral entre o concreto da calçada e o asfalto circundante.
  * **Dependência de Resolução e Padrões Regionais:** O modelo requer ortofotos com resolução de pelo menos 0,5 pés/pixel ($\approx 15,24 cm/pixel$) e reflete padrões de sinalização viária específicos dos EUA/Flórida, demandando novo conjunto de treino para aplicação em outras regiões geográficas.

---

## Estudo 2: CrosswalkNet: An Optimized Deep Learning Framework for Pedestrian Crosswalk Detection in Aerial Images with High-Performance Computing

[Link para o artigo](https://arxiv.org/abs/2506.07885)

### Requisitos

* **Escopo**
  * **Objetivo Geral:** Desenvolver um framework robusto, eficiente e escalável de aprendizado profundo (*CrosswalkNet*) para a detecção automatizada de diferentes tipos de faixas de pedestres (*pedestrian crosswalks*) a partir de ortofotos aéreas de alta resolução.
  * **Tipos de Alvos:** Faixas do tipo zebra, continental e escada (*ladder*), além de demarcações delimitadas por duas linhas paralelas contínuas (com ou sem preenchimento colorido interno). Faixas sólidas/elevadas foram descartadas pelo volume reduzido de amostras.
  * **Área de Aplicação:** Estado de Massachusetts (EUA) como base principal de treino e validação em larga escala (>10.000 ortofotos anuais cobrindo todo o estado), com avaliação de generalização direta sem ajustes finos em Maine, New Hampshire e Virgínia.
  * **Finalidade:** Gestão de ativos de transporte (*transportation asset management*), suporte à análise de segurança viária de pedestres, avaliação de acessibilidade e integração direta com fluxos de planejamento urbano em GIS.

* **Métodos** 
  * **Pré-processamento**: inexistente, o modelo opera sobre imagens brutas.
  * **Detecção por Caixas Delimitadoras Orientadas (OBB - *Oriented Bounding Boxes*):**
    * Substituição das caixas alinhadas aos eixos convencionais (HBB, horizontal bounding box) por caixas rotacionadas (OBB), permitindo delimitar as faixas no ângulo exato em que se encontram no cruzamento.
    * Eliminação de ruídos externos (como o asfalto circundante) e prevenção de sobreposições errôneas entre faixas próximas que inviabilizariam a contagem correta dos ativos.
  * **Fatiamento de Imagens (*Slicing / Tiling*):**
    * Particionamento das ortofotos massivas ($10.000\times10.000$ pixels) em recortes menores e sobrepostos de $1024\times1024$ pixels.
    * A sobreposição entre blocos adjacentes garantiu contexto visual nas bordas e evitou a perda de faixas divididas pelo corte.
  * **Otimizações Arquiteturais sobre o YOLOv8-Large:**
    * **Soft-CBAM (*Soft-Convolutional Block Attention Module*):** Mecanismo sequencial de atenção em canal e espacial com *soft-pooling*, permitindo à rede focar em feições informativas e suprimir ruídos causados por sombras e oclusões.
    * **Dual-Branch SPPF (*Spatial Pyramid Pooling-Fast*):** Módulo de pooling em pirâmide com dois ramos paralelos (*max-pooling* e *soft-pooling*), preservando gradientes locais e fornecendo invariância a variações de escala das faixas.
    * **Escalonador Cosine Annealing:** Ajuste cíclico da taxa de aprendizado para escapar de mínimos locais e aprimorar a capacidade de generalização.
  * **Pós-processamento e Refinamento:**
    * Aplicação de Supressão Não-Máxima (NMS) adaptada a OBB para descartar predições duplicadas entre ladrilhos.
    * Classificação funcional e semântica das faixas detectadas em categorias úteis para engenharia de tráfego (*intersecção*, *meio de quadra* e *acesso/driveway*).
    * Conversão direta das predições para polígonos em formato *shapefile* georreferenciado.

* **Ferramentas**
  * **Plataforma de Visão Computacional / DL:** Arquitetura YOLOv8-Large adaptada com suporte a OBB e módulos customizados (Soft-CBAM e Dual-Branch SPPF) implementados em Python.
  * **Infraestrutura Computacional (HPC):** Cluster *Unity* (MGHPCC - *Massachusetts Green High Performance Computing Center*), operando com escalonador Slurm em Ubuntu 20.04 LTS e acelerado por nós com GPUs NVIDIA RTX 4090, V100 e A100 para viabilizar inferência paralela em larga escala.
  * **Integração Geoespacial:** Formatos vetoriais *polygon shapefile* integráveis a sistemas GIS padrão.
  * **Bases de Dados:**
    * Imagens aéreas de 15 cm/pixel (6 polegadas) do MassGIS (*Massachusetts Bureau of Geographic Information*) referentes aos levantamentos de 2019 e 2021.
    * Imagens de validação externa das agências estaduais do Maine (Bar Harbor), New Hampshire (Nashua) e Virgínia (Garrisonville).

* **Resultados**
  * **Base de Treinamento:** Criação de um conjunto contendo 23.938 instâncias de faixas de pedestres anotadas (18.885 no treino e 5.053 na validação).
  * **Desempenho Global (CrosswalkNet com YOLOv8-Large em RGB):**
    * **Correção (Precisão):** 96,5%.
    * **Completeza (Recall):** 93,3%.
    * **mAP50:** 96,9%.
    * **mAP50-95:** 86,8%.
  * **Impacto das Modificações Arquiteturais (Estudo de Ablação):**

| Configuração do Modelo | Precisão | Recall | mAP50 | mAP50-95 |
| :--- | :--- | :--- | :--- | :--- |
| Base YOLOv8 Large | 95,4% | 91,4% | 95,7% | 84,6% |
| + Soft-CBAM | 95,9% | 92,0% | 95,1% | 84,9% |
| + Dual-branch SPPF | 96,1% | 92,7% | 96,2% | 85,5% |
| + Cosine Annealing (CrosswalkNet Final) | **96,5%** | **93,3%** | **96,9%** | **86,8%** |

  * **Canais de Cor:** Imagens coloridas (RGB) superaram consistentemente variantes em escala de cinza (*grayscale*), confirmando que a informação cromática auxilia na separação entre asfalto e tinta.
  * **Generalização Regional (*Zero-Shot*):** Obteve detecções precisas em dados do Maine, New Hampshire e Virgínia sem necessidade de ajuste fino (*fine-tuning*) ou aprendizagem por transferência (*transfer learning*).

* **Problemas**
  * **Demandas Computacionais Severas:** Imagens com 100 milhões de pixels cada, somando dezenas de milhares de arquivos por estado, demandam clusters de High-Performance Computing (HPC) dedicados; a execução em hardware convencional torna-se inviável para monitoramento contínuo em larga escala.
  * **Ambiguidade em Estacionamentos:** Marcações de vagas, zebrados diagonais (*no-parking hash lines*) e setas em estacionamentos guardam forte semelhança geométrica com faixas de pedestres, demandando pós-processamento cuidadoso para evitar falsos positivos.
  * **Oclusão Física Severa e Sombras:** Embora o módulo Soft-CBAM tenha atenuado os efeitos, sombras escuras projetadas por prédios altos e a cobertura de folhagens de árvores continuam degradando a confiança da detecção em corredores urbanos densos.
  * **Exclusão de Padrões Residenciais Menores:** Faixas elevadas e travessias em blocos de paralelepípedo/pavimento intertravado não puderam ser incorporadas ao modelo final devido à escassez de amostras estatisticamente representativas na base.

---
## Estudo 3: Deep Learning-Based Large-Scale Automatic Satellite Crosswalk Classification

[Link para o artigo](https://ieeexplore.ieee.org/document/7979607)
[Link para o repositorio](https://github.com/rodrigoberriel/satellite-crosswalk-classification)

### Requisitos

* **Escopo**
  * **Objetivo Geral:** Propor e validar um pipeline totalmente automatizado para aquisição, anotação e classificação em larga escala de faixas de pedestres (*zebra crossings*) em imagens de satélite de alta resolução com redes neurais convolucionais (ConvNets).
  * **Tipos de Alvos:** Faixas de pedestres padrão zebra (classificação binária a nível de imagem/recorte: presença ou ausência de faixa).
  * **Área de Aplicação:** Escala global abrangendo 3 continentes (Europa, América e Ásia), 9 países e mais de 20 cidades (como Milão, Turim, Nova York, Niterói e Toyokawa), totalizando uma área geográfica aproximada de $135.000\text{ km}^2$.
  * **Finalidade:** Atualização automatizada de mapas digitais (OSM/Google Maps), suporte à mobilidade de pessoas com deficiência visual, subsídio para navegação de veículos autônomos e gestão de infraestrutura viária municipal em larga escala.

* **Métodos**
  * **Aquisição e Rotulagem Automática via Crowdsourcing:**
    * Extração de coordenadas geográficas de faixas conhecidas a partir do OpenStreetMap (OSM) via Overpass API, utilizando a tag `highway=crossing`.
    * Mineração automatizada de amostras negativas (sem faixa) dentro da pista: consulta de rotas viárias na Google Maps Directions API para traçar vetores entre faixas conhecidas, garantindo que os pontos negativos estejam sobre o asfalto.
    * Geração de pontos intermediários a cada $1,5 \times 10^{-4}$ graus ($\approx 16\text{ m}$) e remoção de duplicatas.
    * Aplicação de filtro de raio espacial para redução de ruídos de anotação: descarte de amostras negativas excessivamente próximas de faixas ($< 3 \times 10^{-4}$ graus, prevenindo falsos positivos) ou excessivamente distantes ($> 6 \times 10^{-4}$ graus, prevenindo falsos negativos por omissão no OSM).
  * **Pré-processamento de Imagens:**
    * Download de recortes aéreos via Google Static Maps API centralizados em cada coordenada obtida (nível de zoom 20, dimensões de $200\times225$ pixels, cobrindo uma área de $\approx 22\times25\text{m}$).
    * Recorte (*crop*) dos 25 pixels inferiores de cada imagem para remoção automática do logotipo e texto de copyright da Google, resultando em imagens finais de $200\times200$ pixels.
    * Redimensionamento (*upsampling*) via interpolação bilinear para $256\times256$ pixels e subtração do vetor médio do conjunto de treino.
        * **Subtração do vetor médio:** cálculo do vetor médio de cada canal RGB no conjunto de treino e subtração desse vetor de cada imagem individual, centralizando os dados em torno da origem e melhorando a convergência do treinamento no caso de redes convolucionais como a usada no estudo.
    * Aumento de dados (*data augmentation*): cortes aleatórios (*random cropping*) para as dimensões de entrada de cada rede e espelhamento horizontal aleatório em tempo de execução (*on-the-fly*).
  * **Modelagem e Protocolos de Treinamento:**
    * Avaliação comparativa de três arquiteturas convolucionais clássicas: AlexNet, VGG e GoogLeNet.
    * Uso de aprendizado por transferência (*fine-tuning*) a partir de pesos pré-treinados no ImageNet.
    * Adaptação da camada densa de saída para 2 classes (com e sem faixa), com taxa de aprendizado dez vezes maior na última camada.
    * Treinamento por 30 épocas com taxa de aprendizado inicial de $10^{-4}$, reduzida em $10\times$ em três etapas programadas.
  * **Protocolos de Validação:**
    * Separação estrita e não-contaminada: 70% treino, 10% validação e 20% teste.
    * Experimentos *Intra-based* (treino e teste na mesma região geográfica) em níveis de cidade, país, continente e global.
    * Experimentos *Cross-based* (treino em uma localidade e inferência em outra localidade não vista) e *Cross-level* (treino em nível global e teste em continentes específicos) para medir capacidade de generalização.
    * Validação do ruído com base em auditoria humana em 44.175 imagens.

* **Ferramentas**
  * **APIs Geoespaciais e Coleta:** OpenStreetMap Overpass API (extração de feições vetoriais colaborativas), Google Maps Directions API (roteamento no leito viário) e Google Static Maps API (coleta automatizada de imagens orbitais).
  * **Frameworks e Visão Computacional:** Redes Neurais Convolucionais baseadas em Caffe/Python (implementações de VGG-16, AlexNet e GoogLeNet pré-treinadas no ImageNet).
  * **Infraestrutura Computacional:** GPU dedicada NVIDIA Tesla K40.
  * **Bases de Dados:**
    * Dataset gerado contendo 245.768 imagens de satélite (74.047 positivas e 171.721 negativas).
    * Subconjunto de validação e calibração com 44.175 imagens auditadas/rotuladas manualmente por especialistas.

* **Resultados**
  * **Desempenho Global (Modelo VGG - Nível World):**
    * **Acurácia Global:** 97,11%.
    * **F1-Score:** 95,17%.
  * **Comparação entre Arquiteturas (Protocolo Intra):** A VGG-16 superou AlexNet e GoogLeNet em todas as localidades (ex.: 97,00% de acurácia e 95,10% de F1-Score em Milão).

| Arquitetura | Nível de Avaliação | Localidade / Dataset | Acurácia | F1-Score |
| :--- | :--- | :--- | :--- | :--- |
| AlexNet | Cidade | Milão | 96,69% | 94,56% |
| AlexNet | País | Itália | 96,06% | 93,53% |
| GoogLeNet | Cidade | Milão | 96,04% | 93,41% |
| GoogLeNet | País | Itália | 95,22% | 92,17% |
| **VGG** | Cidade | Milão | 97,00% | 95,10% |
| **VGG** | Cidade | Turim | 96,37% | 94,15% |
| **VGG** | País | Itália | 96,70% | 94,66% |
| **VGG** | **Global (World)** | **Global** | **97,11%** | **95,17%** |

  * **Capacidade de Generalização (Testes *Cross-based* e *Cross-level*):**
    * Modelos treinados em uma localidade e avaliados em outra mantiveram alta robustez (média de 94,8% de acurácia entre cidades/países diferentes).
    * O modelo global (*World*), quando avaliado diretamente em continentes individuais, obteve 96,66% de acurácia na América, 96,72% na Europa e 98,65% na Ásia.
  * **Robustez Frente ao Ruído do OSM:**
    * A taxa média de erro da anotação automática foi de apenas 4,59% (4,04% de FP e 4,83% de FN).
    * O treinamento com dados anotados 100% manualmente gerou um ganho de apenas ~2,00% na acurácia final em relação aos dados automáticos, confirmando a viabilidade de dispensar rotulagem humana para treinar o classificador.

* **Problemas**
  * **Natureza da Saída (Classificação vs Detecção):** O modelo fornece predição em nível de imagem (*patch-level* - binário), identificando se há ou não faixa no recorte de $22\times25\text{ m}$, sem prever caixas delimitadoras orientadas (OBB) ou delimitações vetoriais exatas da pintura.
  * **Ruído Residual em Dados Colaborativos:** Erros manuais cometidos por usuários voluntários do OSM ou cadastros desatualizados (como faixas removidas fisicamente mas mantidas no mapa) inserem ruídos inevitáveis na base de treinamento.
  * **Sensibilidade a Fatores Espectrais e Ambientais:** Variações no ângulo de elevação solar, diferenças de resolução entre sensores orbitais e presença de sombras densas de edificações/árvores representaram os casos mais frequentes de falha.
  * **Pinturas Desbotadas e Oclusões:** Faixas em estado avançado de desgaste viário ou parcialmente cobertas por veículos pesados apresentaram quedas acentuadas na confiança de classificação.
  ---
  ## Estudo 4: HD Maps: Fine-Grained Road Segmentation by Parsing Ground and Aerial Images

[Link para o artigo (IEEE Xplore)](https://ieeexplore.ieee.org/document/7780774)  
[Link para o artigo (CVF Open Access)](https://openaccess.thecvf.com/content_cvpr_2016/html/Mattyus_HD_Maps_Fine-Grained_CVPR_2016_paper.html)

### Requisitos

* **Escopo**
  * **Objetivo Geral:** Estender e refinar mapas cartográficos existentes por meio da segmentação semântica fina do leito viário, estimando automaticamente o número e a largura exata de faixas de rolamento (*road lanes*), vagas de estacionamento (*parking spots*), calçadas (*sidewalks*) e ciclovias a partir de imagens aéreas ortorretificadas e imagens terrestres estéreo.
  * **Tipos de Alvos:** Categorias semânticas em nível de subfaixa viária: faixas de rolamento individuais (até 6 pistas modeladas simultaneamente: $L_1$ a $L_6$, L:lane), áreas de estacionamento lateral/vagas ($P_1, P_2$, P:parking), calçadas/ciclovias ($S_1$ a $S_4$, S:sidewalk) e limites com edificações/vegetação de fundo ($B_1$ a $B_4$, B: background/building).
  * **Área de Aplicação:** Cidade de Karlsruhe (Alemanha), cobrindo uma área urbana de $3,23\text{ km}^2$ com $20$ sequências de trajetos urbanos do benchmark KITTI e mosaicos aéreos correspondentes.
  * **Finalidade:** Criação e atualização automatizada de mapas de alta definição (HD Maps) para sistemas de direção autônoma, auto-localização centimétrica de veículos em nível de faixa e redução drástica do custo manual de vetorização em cadastros municipais.

* **Métodos**
  * **Integração com SIG e Isolamento do Arruamento:**
    * Extração dos eixos centrais de logradouros (*road centerlines*) a partir do OpenStreetMap (OSM).
    * Criação de uma faixa de interesse (buffer) de $\pm 15\text{ metros}$ perpendiculares ao eixo viário do mapa vetorial para restringir o domínio de busca, eliminando áreas externas e reduzindo o espaço de inferência.
  * **Formulação por Campo Aleatório de Markov (MRF):**
    * Modelagem de cada segmento de via através de 15 variáveis aleatórias contínuas e ordenadas $y = (y_1, \dots, y_{15})$ que determinam a distância das fronteiras de cada classe em relação ao eixo central da via.
    * Mecanismo de colapso de variáveis ($y_i = y_{i-1}$), permitindo que regiões ausentes na via real (como ausência de calçada ou de faixa de estacionamento) tenham largura zero, garantindo a presença mandatória de ao menos uma faixa de tráfego ($L_6$).
  * **Potenciais de Energia Combinados:**
    * **Semântica Aérea:** Rede Neural Totalmente Convolucional (FCN pré-treinada no ILSVRC) com ajuste fino (*fine-tuning*) para classificação pixel a pixel (densa) de 5 classes: **pista de rolamento (*road*)**, **calçada (*sidewalk*)**, **estacionamento (*parking*)**, **edificação (*building*)** e **fundo/vegetação (*background*)**. Para avaliar diferentes hipóteses de largura viária sem somar pixels repetidamente, as probabilidades geradas são agregadas por acumuladores direcionais rápidos — uma generalização de imagens integrais alinhadas ao ângulo de cada trecho da via, permitindo consultas em tempo constante ($O(1)$).
    * **Bordas Aéreas:** Detector de bordas *Structured Forests* aplicado sobre as ortofotos para forçar que os limites das faixas e do meio-fio coincidam com transições abruptas de gradiente visual.
    * **Restrições Geométricas e Vias Paralelas:** Imposição de intervalos de largura plausíveis conforme normas técnicas de engenharia viária (faixas: $2,3\text{ a }4,6\text{ m}$; estacionamentos: $1,8\text{ a }4,5\text{ m}$; calçadas: $1,0\text{ a }3,0\text{ m}$), além de restrições rígidas para evitar sobreposição espacial entre vias paralelas próximas.
    * **Suavidade Longitudinal:** Penalização por distância $L_1$ entre predições de segmentos consecutivos ao longo do eixo da via ($|y_i^j - y_i^{j+1}|$).
    * **Fusão Opcional Aéreo-Terrestre:** Projeção homográfica de máscaras de câmeras veiculares terrestres para coordenadas UTM, modelando conjuntamente o ruído de deslocamento do GPS/IMU ($t \in [-4\text{m}, +4\text{m}]$).
  * **Inferência e Otimização:**
    * Resolução do problema NP-difícil por Descida de Coordenadas em Blocos (BCD - *Block Coordinate Descent*), alternando entre otimização ao longo da via, perpendicular à via e ajuste de alinhamento terrestre.
    * Aprendizado dos pesos dos termos de energia via SVM Estruturado (S-SVM) com algoritmo de planos de corte paralelos.

* **Ferramentas**
  * **Dados Cartográficos / GIS:** Vetores de eixo de vias (*centerlines*) do OpenStreetMap (OSM) e projeção de planos em coordenadas UTM.
  * **Modelos de Visão Computacional:** FCN / VGG-16 para segmentação semântica pixel a pixel e *Structured Edge Detector* para contornos viários.
  * **Algoritmos de Otimização:** *Block Coordinate Descent* (BCD) e *Structured Support Vector Machines* (S-SVM).
  * **Bases de Dados e Sensores:**
    * Dataset *Air-Ground-KITTI*: Ortofotos aéreas com GSD de $9\text{ cm/pixel}$ obtidas por câmera métrica em aeronave sobre Karlsruhe.
    * $7.603$ pares de imagens estéreo terrestres veiculares com receptores GNSS/IMU de alta precisão.
    * Anotação manual de referência de $3,23\text{ km}^2$ em polígonos fechados e polilinhas viárias ($70\text{ horas}$ de rotulagem).

* **Resultados**
  * **Desempenho na Segmentação Semântica (Modelo Baseado em Ortofoto Aérea - *Lane RoadParallel*):**
    * **Leito Viário / Faixas (Road):** $68,0\%$ de IoU, $80,9\%$ de F1-Score, $83,5\%$ de Precisão e $78,5\%$ de Recall.
    * **Erro Médio no Número de Faixas ($E_N$):** $0,555$ (erro médio absoluto $L_1$ em relação à contagem real de pistas).
    * **Vagas de Estacionamento (Parking):** $38,4\%$ de IoU, $55,5\%$ de F1-Score, $63,8\%$ de Precisão e $49,1\%$ de Recall.
    * **Calçadas (Sidewalk):** $39,5\%$ de IoU, $56,6\%$ de F1-Score, $63,5\%$ de Precisão e $51,1\%$ de Recall.
    * **Média Global das Classes:** IoU médio de $48,6\%$ e F1-Score médio de $64,3\%$.

| Modelo / Configuração | IoU Médio | F1-Score Médio | IoU Pista | F1-Score Pista | Erro Nº Faixas ($E_N$) | IoU Calçada | IoU Vagas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Linha de Base (Máttyus et al., 2015) | — | — | 62,1% | 76,4% | 0,730 | 31,8% | 36,1% |
| Linha de Base com FCN Profunda | — | — | 64,4% | 78,4% | 0,543 | 31,6% | 36,1% |
| *Lane* (Sem suavidade/paralelismo) | 43,6% | 59,6% | 61,9% | 76,5% | 0,707 | 38,3% | 37,0% |
| *Lane Parallel* (Com restrição de vias) | 44,8% | 60,3% | 66,5% | 79,9% | 0,555 | 39,5% | 38,4% |
| **Lane RoadParallel (Aéreo Completo)** | **48,6%** | **64,3%** | **68,0%** | **80,9%** | **0,555** | **39,5%** | **38,4%** |
| *Full Model* (Fusão Aéreo + Terrestre)** | 42,0% | 58,6% | 55,3% | 71,2% | 0,556 | 34,9% | 35,8% |

  *\*Valores do modelo com imagem terrestre avaliados estritamente nas regiões restritas com cobertura de câmeras veiculares disponíveis.*
  * **Correção de Posicionamento:** O alinhamento mútuo entre sensores reduziu o erro de georreferenciamento de $1,67\text{ m}$ (fornecido pelo GPS/IMU embarcado) para $0,57\text{ m}$ em relação à ortofoto.
  * **Eficiência Computacional:** Tempo de inferência de apenas $6\text{ segundos por quilômetro}$ linear de via processado em CPU convencional monocanal (*single-thread*).

* **Problemas**
  * **Incapacidade em Interseções Complexas:** O modelo foi estruturado sob a premissa de vias lineares/paralelas contínuas e não modela conexões de cruzamentos, rotatórias ou faixas de conversão (*turn lanes*).
  * **Ausência de Linhas Divisórias Pintadas:** Em vias pavimentadas sem sinalização horizontal pintada (como linhas seccionadas ou contínuas entre faixas), o modelo apresenta dificuldade em determinar com exatidão a quantidade real de faixas de rolamento.
  * **Oclusões no Sensoriamento Aéreo:** Copas densas de vegetação sobre a pista e sombras projetadas de edifícios altos quebram a coerência das bordas das calçadas e vagas no modelo Puramente Aéreo.
  * **Áreas de Pedestres e Vias Compartilhadas:** Ruas em centros urbanos densos sem segregação física nítida entre calçadas e leito viário (vias calçadas/compartilhadas) registraram elevadas taxas de confusão espectral.
  ---

