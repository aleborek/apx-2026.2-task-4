# OpenStreetMap como fonte de rótulos para a sinalização horizontal

Relatório do card que replica a técnica do Estudo 3 (Berriel et al.) do
[levantamento](levantamento_projetos.md): usar as travessias do OpenStreetMap (OSM) para
rotular imagens automaticamente e aumentar o dataset sem anotação manual. Também avalia
outros usos do OSM no projeto.

Por enquanto o foco é só a classe atual (faixa de pedestres) e o dataset que já temos.

Data: outubro de 2026.

## Do que se trata

Berriel et al. baixaram as travessias do OSM (`highway=crossing`), recortaram imagens
centradas nelas como positivos e pontos de via longe delas como negativos. Mediram 4,6% de
erro nesses rótulos automáticos e um ganho de só cerca de 2% ao trocar por rótulos manuais.

As perguntas deste card:

1. **Qual é a qualidade do OSM em Curitiba?** Cobertura, alinhamento e taxa de erro.
2. **Adicionar tiles rotulados pelo OSM ao dataset atual melhora o detector?**
3. **Que outros usos do OSM valem um card próprio?**

## Dados extraídos

`scripts/osm/extrair_osm.py` baixa da Overpass API as tags de interesse dentro do limite
municipal e grava `osm_curitiba.gpkg` em **EPSG:31982**, com uma camada por tipo:

| Camada | Tags OSM | Curitiba | Nas 16 folhas de ortofoto |
| :--- | :--- | :--- | :--- |
| `travessias` | `highway=crossing` (nós) | 2.653 | 289 |
| `travessias_vias` | `footway=crossing` (linhas) | 2.416 | 118 |
| `pare` | `highway=stop`, `give_way` | 2.117 | 54 |
| `semaforos` | `highway=traffic_signals` | 1.863 | 301 |
| `redutores` | `traffic_calming=*` | 643 | 39 |
| `ciclovias` | `highway=cycleway`, `cycleway*=lane/track` | 2.261 | 147 |
| `estacionamentos` | `amenity=parking/parking_space` | 1.177 | 154 |

O GeoPackage fica em `data/processed/osm/` e o JSON bruto de cada camada em `data/raw/osm/`.

## Relatório de qualidade do OSM

Gerado por `scripts/osm/qualidade_osm.py` (`qualidade_osm.json`).

### Como a verdade foi obtida

As anotações manuais do DAN058 são a referência, mas os tiles não guardam a posição na
cidade, e o nome do arquivo nem sempre a indica. `scripts/osm/localizar_tiles.py` acha cada
tile nas ortofotos por *template matching*, com correlação com média subtraída só nos pixels
não mascarados:

* 380 tiles do DAN058 caem nas 16 folhas; **335 foram localizados com confiança**
  (319 de 357 positivos e 16 de 23 negativos);
* nos positivos, o nome guarda o **centro** do tile: a posição achada é o nome − 128 px, com
  erro de até 2 px, em 304 de 357 casos. Os 38 que não batem nem de perto aparentam vir de
  outro mosaico;
* os tiles do DAN058 têm cor ajustada, então não batem pixel a pixel com a ortofoto.

As taxas abaixo só valem **dentro da área dos tiles anotados**, onde as anotações são
completas.

### Cobertura

* **Travessias:** 2.653 na cidade, contra 5.576 faixas validadas pelo DAN058. Cobertura de
  no máximo 48%, antes de descontar as travessias sem pintura.
* **Tags de tipo:** 56% das travessias não têm `crossing=*`. Entre as que têm: `marked` 405,
  `uncontrolled` 330, `traffic_signals` 266, `zebra` 85, `unmarked` 81.
* **Geometria da travessia:** só 31% das travessias têm uma via `footway=crossing` associada,
  que dá a direção e o comprimento da faixa; o resto é só um ponto.

### Alinhamento

| Medida | p50 | p90 |
| :--- | :--- | :--- |
| Travessia OSM → `EIXO_RUA` | 1,8 m | 9,1 m |
| Travessia OSM → faixa anotada mais próxima | 0,0 m | 3,9 m |

Deslocamento médio entre a faixa anotada e a travessia do OSM: **(−0,5 m; +1,8 m)**. Não há
desvio sistemático: um erro de datum (SAD69 × SIRGAS) apareceria como cerca de 66 m. O OSM
está alinhado com as ortofotos e com o `EIXO_RUA`.

### Taxa de erro do rótulo automático

| Medida | Valor |
| :--- | :--- |
| Travessias pintadas do OSM na área anotada | 106 |
| **Precisão** (travessia com faixa anotada a até 5 m) | **96,2%**, ou seja, **3,8% de erro** |
| Faixas anotadas na área | 330 |
| **Recall** (faixa anotada com travessia do OSM a até 5 m) | **32,1%** |
| IoU da caixa gerada pelo OSM × caixa anotada (mediana) | 0,21 (pelo eixo) e 0,37 (pela via) |
| Caixas com IoU ≥ 0,5 | 9% (pelo eixo) e 25% (pela via) |

* **Onde o OSM diz que há faixa, quase sempre há.** O erro de 3,8% é praticamente o mesmo
  que Berriel et al. mediram (4,6%).
* **Mas o OSM tem só 1 de cada 3 faixas.** Um tile centrado numa travessia costuma ter outras
  faixas do mesmo cruzamento que não estão no OSM e que, sem tratamento, viram fundo no
  treino.
* **A caixa gerada só pela geometria do OSM é ruim.** O ponto está certo, mas tamanho e
  ângulo não. O IoU é baixo mesmo com a faixa no lugar certo.

## Dataset de faixas via OSM

`scripts/osm/dataset_osm.py`, só nas folhas **H10 e H11**. O bloco F14–F15 ficou de fora
para continuar como área não vista pelo modelo.

* **Positivos:** tile de 256 px centrado em cada travessia pintada (exclui `unmarked`, `no`,
  `informal`), com deslocamento aleatório de até ±64 px, como nos positivos do DAN058.
* **Negativos:** meio de trechos do `EIXO_RUA` com mais de 60 m, a mais de 30 m de qualquer
  travessia; 1 negativo para cada 2 positivos.
* **Máscara:** quadras e calçadões em preto, como no DAN058.
* **Caixas OBB pré-anotadas:** pela via `footway=crossing` quando existe (comprimento e
  direção da via); senão, perpendiculares ao `EIXO_RUA` com o tamanho mediano das faixas do
  DAN058 (8 × 4,4 m).
* **Sem vazamento:** nenhum tile toca a validação do DAN058, considerando tanto a posição
  achada na imagem quanto a indicada pelo nome.

Resultado: **224 positivos e 113 negativos**, com 239 caixas (208 pelo eixo, 31 pela via).

### Caixas refinadas pelo modelo (pré-anotação assistida)

Como as caixas geométricas são ruins e faltam faixas, `scripts/osm/refinar_caixas.py` usa o
modelo recomendado (`ab_y26_enriq_adamw`) para refinar:

* o OSM indica onde procurar; a detecção do modelo (confiança ≥ 0,5) dá a caixa;
* faixas extras detectadas no tile também viram rótulo;
* travessias do OSM sem detecção mantêm a caixa geométrica.

| | Quantidade |
| :--- | :--- |
| Caixas do OSM nos tiles | 354 |
| Confirmadas por uma detecção (geometria trocada pela do modelo) | 246 (69%) |
| Não confirmadas (caixa do OSM mantida) | 108 |
| Faixas extras encontradas pelo modelo | 92 |

### Amostra revisada

Grades com 12 positivos sorteados, antes e depois do refinamento (`amostra_osm.png` e
`amostra_osm_refinado.png` em `data/reports/`). Revisão visual feita por mim,
**ainda pendente de revisão humana**:

* a máscara de arruamento ficou igual à do DAN058;
* **sem refinamento:** as caixas ficam perto das faixas, mas pequenas, giradas ou
  deslocadas, e em pelo menos 3 dos 12 tiles há faixas visíveis sem rótulo;
* **com refinamento:** as caixas se ajustam às listras e as faixas que faltavam foram
  rotuladas. O ruído que sobra são as caixas do OSM não confirmadas: em 4 dos 12 tiles elas
  caem em faixas muito apagadas, na sombra ou em asfalto sem pintura visível.

## Treino comparativo

Todos os runs usam a configuração recomendada: YOLO26n-obb, AdamW fixo, enriquecimento 6× e
cerca de 10,4 mil iterações. As épocas foram ajustadas ao tamanho de cada dataset, e
paciência, `close_mosaic` e `warmup_epochs` foram escalados na mesma proporção. Os tiles do
OSM entram só no treino e a validação é a mesma do DAN058. Treinos com
`scripts.treino.treinar`. Avaliação: `data/reports/comparacao_osm.json`.

| | Atual (`ab_y26_enriq_adamw`) | + OSM, caixas geométricas | + OSM, caixas refinadas | + só negativos do OSM |
| :--- | :--- | :--- | :--- | :--- |
| Tiles OSM acrescentados | — | 337 (224 pos., 113 neg.) | 337 (224 pos., 113 neg.) | 128 neg. |
| Épocas (melhor) | 100 (87) | 76¹ (53) | 77 (64) | 90 (82) |
| mAP50 | **96,2%** | 94,1% | 96,0% | 96,1% |
| mAP50-95 | **83,7%** | 81,7% | 82,9% | 82,9% |
| Precisão / recall por caixa | 88,4% / 96,2% | 85,5% / 94,4% | 87,1% / 92,6% | 87,2% / **96,3%** |
| F1 por tile @0,25 (P / R) | **94,2%** (89,6% / 99,4%) | 88,9% (81,3% / 98,2%) | 92,4% (86,2% / 99,4%) | 92,4% (86,2% / 99,4%) |
| F1 por tile @0,50 | **95,0%** | 92,8% | 94,2% | 93,6% |

¹ Parada antecipada pela paciência.

### Negativos do OSM

`scripts/osm/negativos_osm.py` segue a ideia do Berriel para os negativos:
- **Candidatos:** em cada trecho do `EIXO_RUA` com travessia, o ponto médio entre duas
  travessias seguidas e os pontos a 30 m de cada travessia ao longo da rua.
- **Distância mínima:** o candidato só fica se estiver a pelo menos 30 m de qualquer faixa
  conhecida (todas as travessias e vias do OSM e as faixas do DAN058).
- **Filtro do modelo:** como o OSM tem só 1/3 das faixas, o modelo atual descarta os tiles
  onde detecta faixa com confiança ≥ 0,25. Esses tiles vão para `discarded/`.
- **Mesmas regras do dataset de positivos:** folhas H10 e H11, máscara de arruamento, sem
  tocar a validação.

O resultado foi de 129 tiles, com 1 descartado pelo modelo. Com raio de 20 m seriam 145, com 4
descartados. O volume é limitado pelas cerca de 240 travessias dessas folhas. Na amostra
revisada (`data/reports/amostra_osm_negativos.png`), os negativos mantidos são ruas, carros, árvores e
telhados, alguns difíceis (marcações de faixa de rolamento, letreiros no asfalto). Dos 5
descartados, 4 têm de fato uma faixa que não está no OSM, então o filtro pega falsos
negativos reais.

### Leitura dos resultados

* **Nenhum dos três runs com OSM superou o modelo atual.** O pior é o de caixas geométricas:
  −2 pontos de mAP50-95 e −5 de F1 por tile. O refinado e o de só negativos ficam iguais
  entre si e cerca de 1 ponto abaixo do atual.
* **A perda vem da precisão por tile.** O modelo passa a ver faixa em mais tiles negativos da
  validação: 26 em vez de 19, de 229, no limiar 0,25. No run geométrico o motivo é claro:
  faixas sem rótulo e caixas mal ajustadas. Mas o run só com negativos, que não tem nenhum
  rótulo ruidoso, cai exatamente o mesmo que o refinado. Por isso a diferença de cerca de
  1 ponto entre esses dois e o atual provavelmente é variação entre runs (o atual pode ter
  sido uma seed favorável), e não efeito do OSM.
* **Os negativos não trouxeram ganho.** O treino já tem 266 negativos e mais 6× de
  enriquecimento. A hipótese, ainda não verificada tile a tile, é que os falsos positivos da
  validação fiquem perto de cruzamentos (marcações parecidas, faixas apagadas), e que
  negativos no meio da quadra ensinem pouco sobre esses casos.
* Ressalva: é um run por configuração (seed 0). Para afirmar diferenças de 1 ponto seria
  preciso repetir o atual e o melhor candidato com 2 ou 3 seeds.

**Conclusão:** com o dataset atual (1.106 tiles, já enriquecido 6×), acrescentar tiles do
OSM, positivos ou só negativos, não melhora o detector de faixas. Usado como rótulo direto,
o OSM atrapalha. Ele serve como **pré-anotação**: indica onde estão as travessias e o
modelo propõe as caixas, mas uma revisão humana precisa descartar as caixas não confirmadas
antes do treino. Esse é o fluxo sugerido para a anotação manual das próximas classes. O
gerador de negativos fica disponível para quando entrarem mais folhas ou classes em que
faltem negativos.

## Revisão humana no X-AnyLabeling

`scripts/osm/revisao_xanylabeling.py` monta o pacote para revisão. Ele pega os tiles do OSM
(`crossings/`: positivos e negativos do `dataset_osm`; `negatives/`: os do `negativos_osm`,
inclusive os descartados) e grava um JSON do X-AnyLabeling por imagem, com as caixas já
desenhadas. O rótulo de cada caixa diz de onde ela veio:

| Rótulo | Origem | O que conferir |
| :--- | :--- | :--- |
| `osm_modelo` | Travessia do OSM confirmada pelo modelo; a caixa é a do modelo | Quase sempre certa; ajustar se precisar |
| `modelo` | Faixa detectada pelo modelo que o OSM não tem (conf ≥ 0,25, no campo de descrição) | Se é mesmo faixa |
| `osm` | Travessia do OSM sem detecção; caixa geométrica | A mais duvidosa: ajustar ou apagar |

Pacote atual: 466 tiles, com 238 caixas `osm_modelo`, 116 `modelo` e 106 `osm`, gerado em
`data/processed/revisao_osm/`. Para enviar ao revisor, basta compactar essa pasta.

### Fluxo

1. Baixe e descompacte o `revisao_osm.zip`. Instale e abra o X-AnyLabeling como em
   [yolo_obb.md](yolo_obb.md#anotação): `pip install "x-anylabeling-cvhub[cpu]"`, depois
   `xanylabeling`.
2. Abra a pasta com `File -> Open Dir -> revisao_osm/crossings` (depois `negatives`). Cada
   rótulo aparece com uma cor.
3. Em cada imagem:
   * apague as caixas erradas (selecionar e `Delete`);
   * ajuste as certas, arrastando os vértices ou girando com `z`/`x`/`c`/`v`;
   * desenhe as faixas que faltam com `Edit -> Create Rotation` (`O`) e o rótulo
     `crosswalk`;
   * marque a flag **`revisado`** no painel *Flags*, inclusive nos tiles sem faixa, para
     confirmar o negativo. Tile duvidoso fica sem a flag e é ignorado.

   Não é preciso renomear as caixas mantidas: na importação, todos os rótulos viram
   `crosswalk`. Salve com `Ctrl+S` (ou ative o salvamento automático). Navegue com `D`
   (próxima) e `A` (anterior).
4. Devolva a pasta revisada para `data/processed/revisao_osm/` e rode:

   ```bash
   python -m scripts.osm.revisao_xanylabeling recortar
   python -m scripts.osm.revisao_xanylabeling importar --entrada data/processed/revisao_osm_recortada
   python -m scripts.transformacao.enriquecer_dataset --nome crosswalk_atual_rec \
       --origens dataset_ready data/processed/crosswalk_osm_revisado
   ```

   O `recortar` deixa as caixas dentro do tile, como no DAN058 (ver
   [Recorte às bordas](#recorte-às-bordas)). O `importar` só usa os tiles com `revisado` e
   mostra, por origem, quantas caixas o revisor manteve. Esse número é a taxa de acerto real
   do rótulo automático. O dataset sai no mesmo formato do DAN058 (`positive/` e `negative/`, JSON do
   X-AnyLabeling ao lado da imagem e `.txt` YOLO-OBB em `labels/`; ver [dataset.md](dataset.md)).
   Depois é só treinar como nos outros runs.

O export nativo do X-AnyLabeling (`Export -> YOLO OBB`) também funciona com o `classes.txt`
do pacote, mas gera uma classe por origem. O `importar` junta tudo em `crosswalk` e mede a
taxa de acerto.

### Resultado da revisão

Revisão feita no X-AnyLabeling: 458 dos 466 tiles marcados como
`revisado` (8 duvidosos ficaram de fora). Para medir o que mudou em cada caixa, o pacote
original foi comparado com o revisado.

| Origem | Antes | Mantidas | Sem alteração | Ajustadas | IoU original × revisada (p50 / ≥ 0,9) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `osm_modelo` | 238 | **238 (100%)** | 115 | 123 | 0,97 / 66% |
| `modelo` | 116 | **112 (97%)** | 27 | 85 | 0,73 / 33% |
| `osm` (só geometria) | 99 | **0** | — | — | 90 apagadas, 9 redesenhadas |

* **Travessia do OSM confirmada pelo modelo é faixa em 100% dos casos,** e a caixa do
  modelo já sai boa: mediana de IoU de 0,97 com a versão revisada.
* **Faixas que só o modelo achou também são reais (97%),** mas as caixas são piores
  (mediana 0,73) e quase todas precisaram de ajuste.
* **Travessia do OSM que o modelo não detecta raramente é faixa:** em 90 de 99 não havia
  pintura visível, e só 9 eram faixas reais, com a caixa redesenhada. Por isso 34 dos 223
  tiles "positivos" do OSM viraram negativos depois da revisão.
* **Faixas que ninguém marcou:** o revisor desenhou 29 faixas que nem o OSM nem o modelo
  tinham.
* **Negativos:** os 128 negativos mantidos pelo filtro foram confirmados sem nenhuma faixa. O
  único tile que o modelo descartou tinha mesmo uma faixa.

Na prática, a pré-anotação deixa pouco para o revisor fazer. Ele confirma as caixas
`osm_modelo`, ajusta as `modelo`, apaga quase todas as `osm` e procura o que ficou faltando.
Com isso, o dataset do OSM passa a ter 458 tiles revisados (190 com faixa, 268 sem), num
total de 387 caixas.

### Recorte às bordas

No DAN058, as caixas ficam dentro do tile. Quando a faixa é cortada pela borda, a caixa
vira o retângulo alinhado aos eixos da parte que fica dentro (546 das 575 caixas que tocam a
borda); as 28 inclinadas só encostam na borda com um canto, e uma passa 1 px dela. Na
revisão, as caixas do modelo e as desenhadas à mão podiam passar da borda, e o `.txt` gravado
só truncava cada vértice em [0, 1], o que deforma a caixa.

O `recortar` aplica a regra do DAN058: caixa inteira dentro do tile fica como está; caixa
que sai vira o retângulo da parte de dentro. Junto com o recorte, o revisor fez uma segunda
passada: os 466 tiles ficaram com `revisado`, e o pacote final tem 357 caixas, 206 delas
recortadas. Nessa versão, o revisor manteve 97 das 116 caixas `modelo` (84%) e desenhou 22
faixas novas; `osm_modelo` (100%) e `osm` (0%) não mudam.

### Treino com a revisão

Mesma configuração do [treino comparativo](#treino-comparativo), com duas seeds por dataset.
"Revisado" é a primeira versão da revisão (458 tiles, caixas truncadas na borda); "recortado"
é a versão final (466 tiles, caixas recortadas como no DAN058).

| Métrica | Atual s0 | Atual s1 | + revisado s0 | + revisado s1 | + recortado s0 | + recortado s1 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Imagens de treino | 6 636 | 6 636 | 9 384 | 9 384 | 9 432 | 9 432 |
| Épocas (melhor) | 100 (87) | 93 (63) | 71 (60) | 71 (64) | 64 (43) | 70 (70) |
| mAP50 | **0,962** | 0,958 | 0,954 | 0,958 | 0,952 | 0,953 |
| mAP50-95 | **0,837** | 0,827 | 0,813 | 0,831 | 0,830 | 0,825 |
| Tile P@0,25 | **0,896** | 0,853 | 0,863 | 0,849 | 0,876 | 0,841 |
| Tile R@0,25 | 0,994 | 0,994 | **1,000** | 0,994 | 0,994 | **1,000** |
| Tile F1@0,25 | **0,942** | 0,918 | 0,927 | 0,916 | 0,931 | 0,914 |
| Tile F1@0,5 | **0,950** | 0,939 | 0,933 | 0,937 | 0,947 | 0,933 |

Média das duas seeds:

| Treino | mAP50 | mAP50-95 | Tile F1@0,25 | Tile F1@0,5 |
| :--- | :--- | :--- | :--- | :--- |
| Atual | **0,960** | **0,832** | **0,930** | **0,944** |
| Atual + revisado | 0,956 | 0,822 | 0,921 | 0,935 |
| Atual + recortado | 0,953 | 0,828 | 0,923 | 0,940 |

* **O recorte recupera parte da perda.** Com as caixas recortadas, o mAP50-95 sobe de 0,822
  para 0,828 e o F1@0,5 de 0,935 para 0,940, perto do atual. Truncar vértice por vértice
  deformava as caixas, e o recorte desfaz isso.
* **Os tiles do OSM não melhoram o detector nessa validação.** Mesmo recortado, o atual +
  OSM fica de 0,004 a 0,008 abaixo do atual em todas as médias. A diferença é menor que a
  variação entre seeds do mesmo dataset: só a troca de seed muda 0,011 no mAP50-95 e 0,024
  no F1@0,25 do atual.
* **A validação limita a leitura.** Ela é toda de outras regiões (os tiles do OSM são das
  folhas H10–H11) e já está perto do teto, com recall por tile de 0,99 a 1,00. Ganhos da
  revisão em áreas novas ou em mais folhas não aparecem aqui.

Resultados em `data/reports/comparacao_rev41.json` e `data/reports/comparacao_rec41.json`.

## Outros usos do OSM

| Uso | Dado do OSM | Nas 16 folhas | Avaliação | Vira card? |
| :--- | :--- | :--- | :--- | :--- |
| **Validação cruzada das detecções** | `travessias` | 289 | Com 96% de precisão, uma travessia do OSM sem detecção próxima é forte candidata a faixa apagada, ocluída ou perdida; uma detecção perto de uma travessia do OSM fica pré-confirmada. Reduz a validação manual, que no DAN058 descartou cerca de 29% das detecções. | **Sim**, prioridade alta |
| **Linhas de retenção (nova classe)** | `semaforos`, `pare` | 301 e 54 | Semáforos e placas de pare indicam onde procurar linhas de retenção. O ponto marca a placa ou o semáforo, não a linha, então serve para propor recortes e acelerar a anotação manual, não como rótulo direto. | **Sim**, quando a classe entrar |
| Pré-anotação de novas classes no geral | todas | — | Mesmo esquema deste card: o OSM diz onde, o modelo ou um anotador dá a caixa. Só funciona com recall razoável na camada. | Parte dos cards de cada classe |
| Cicloviárias | `ciclovias` | 147 | A camada oficial do IPPUC (`CICLOVIA_OFICIAL`, com o tipo de cada trecho) é melhor fonte; o OSM fica como conferência. | Não |
| Redutores / travessias elevadas | `redutores` | 39 | Poucos exemplos nas folhas disponíveis, e a classe é de prioridade média. | Não, por ora |
| Vagas | `estacionamentos` | 154 | Quase tudo são estacionamentos fora da via (polígonos de lote); `parking_space` tem só 130 na cidade. Não ajuda a achar vagas na rua. | Não |
| Subtipos de faixa | `crossing=*` | — | 56% sem tag; `zebra` e `marked` não distinguem bem os padrões de pintura. | Não |
| Máscara de arruamento | vias `highway=*` | — | O `EIXO_RUA` oficial é melhor. Os polígonos de estacionamento poderiam mascarar pátios que geram falsos positivos, mas o ganho é incerto. | Não |

## Limitações

* **Escala:** só 289 travessias caem nas 16 folhas disponíveis (239 no bloco H10–H11). A
  técnica do Berriel depende de volume; com mais folhas do IPPUC, o mesmo código gera mais
  dados sem esforço adicional.
* **Referência parcial:** os 45 tiles do DAN058 que não foram localizados com confiança
  ficaram fora das métricas. Os negativos foram localizados só pela correlação.
* **Validação:** 15 dos 78 tiles de validação nessas folhas não foram localizados com
  confiança; todos são positivos, e por isso também foram excluídos pela posição do nome.
* **Refinamento depende do modelo atual:** o dataset refinado herda os acertos e os erros
  dele. É uma pré-anotação para revisão humana, não um rótulo final.
* Uma seed por treino, exceto na comparação com a revisão (duas seeds).

## Como reproduzir

Com `$ORTOFOTOS` (folhas `*_ORTO.tif` + `.tfw`) e `$ARRUAMENTO` (camadas do IPPUC):

```bash
python -m scripts.osm.extrair_osm
python -m scripts.osm.localizar_tiles --ortofotos $ORTOFOTOS
python -m scripts.osm.dataset_osm --ortofotos $ORTOFOTOS --arruamento $ARRUAMENTO --folhas H10 H11
python -m scripts.osm.refinar_caixas --pesos runs/obb/ab_y26_enriq_adamw/weights/best.pt
python -m scripts.osm.negativos_osm --ortofotos $ORTOFOTOS --arruamento $ARRUAMENTO \
    --pesos runs/obb/ab_y26_enriq_adamw/weights/best.pt
python -m scripts.osm.revisao_xanylabeling exportar --pesos runs/obb/ab_y26_enriq_adamw/weights/best.pt
# após a revisão humana:
python -m scripts.osm.revisao_xanylabeling recortar
python -m scripts.osm.revisao_xanylabeling importar --entrada data/processed/revisao_osm_recortada
python -m scripts.osm.qualidade_osm --ortofotos $ORTOFOTOS --arruamento $ARRUAMENTO
python -m scripts.transformacao.enriquecer_dataset --nome crosswalk_atual_osm_ref \
    --origens dataset_ready data/processed/crosswalk_osm_refinado
```

Avaliação:

```bash
python -m scripts.treino.avaliar runs/obb/{ab_y26_enriq_adamw,osm_y26_atual_osm,osm_y26_atual_osm_ref,osm_y26_atual_neg}/weights/best.pt \
    --saida data/reports/comparacao_osm.json
```

## Referências

* BERRIEL, R. F. et al. Deep Learning-Based Large-Scale Automatic Satellite Crosswalk
  Classification. *IEEE Geoscience and Remote Sensing Letters*, 2017. Disponível em:
  https://ieeexplore.ieee.org/document/7979607.
* [Levantamento de Estudos e Projetos Existentes](levantamento_projetos.md), Estudo 3.
* [Análise: detector de faixas de pedestres](analise_deteccao_faixas.md), configuração
  recomendada.
* OpenStreetMap Wiki: `Tag:highway=crossing`, `Key:crossing`, `Tag:footway=crossing`.
  Disponível em: https://wiki.openstreetmap.org/.
* Overpass API. Disponível em: https://overpass-api.de/.
