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

O GeoPackage e o JSON bruto de cada camada estão em `Meu Drive/apx-task4/osm/`.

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
`amostra_osm_refinado.png` em `Meu Drive/apx-task4/reports/`). Revisão visual feita por mim,
**ainda pendente de revisão humana**:

* a máscara de arruamento ficou igual à do DAN058;
* **sem refinamento:** as caixas ficam perto das faixas, mas pequenas, giradas ou
  deslocadas, e em pelo menos 3 dos 12 tiles há faixas visíveis sem rótulo;
* **com refinamento:** as caixas se ajustam às listras e as faixas que faltavam foram
  rotuladas. O ruído que sobra são as caixas do OSM não confirmadas: em 4 dos 12 tiles elas
  caem em faixas muito apagadas, na sombra ou em asfalto sem pintura visível.

## Treino comparativo

Todos os runs usam a configuração recomendada: YOLO26n-obb, AdamW fixo e enriquecimento 6×. O
orçamento é de cerca de 10,4 mil iterações, por isso os runs com OSM têm 77 épocas, já que o
dataset tem 8.658 imagens contra 6.636. Paciência, `close_mosaic` e `warmup_epochs` foram
escalados na mesma proporção. Os 337 tiles do OSM entram só no treino e a validação é a mesma
do DAN058. Fila: `osm_treinos.sh`; avaliação: `data/reports/comparacao_osm.json`.

| | Atual (`ab_y26_enriq_adamw`) | + OSM, caixas geométricas | + OSM, caixas refinadas |
| :--- | :--- | :--- | :--- |
| Épocas (melhor) | 100 (87) | 76¹ (53) | 77 (64) |
| mAP50 | **96,2%** | 94,1% | 96,0% |
| mAP50-95 | **83,7%** | 81,7% | 82,9% |
| Precisão / recall por caixa | 88,4% / 96,2% | 85,5% / 94,4% | 87,1% / 92,6% |
| F1 por tile @0,25 (P / R) | **94,2%** (89,6% / 99,4%) | 88,9% (81,3% / 98,2%) | 92,4% (86,2% / 99,4%) |
| F1 por tile @0,50 | **95,0%** | 92,8% | 94,2% |

¹ Parada antecipada pela paciência.

* **Nenhum dos dois runs com OSM superou o modelo atual.** As caixas geométricas pioram
  tudo: −2 pontos de mAP50-95 e −5 de F1 por tile. As refinadas quase empatam no mAP50
  (−0,2), mas ficam abaixo nas demais métricas.
* **A perda vem da precisão por tile,** que cai de 89,6% para 81,3% e 86,2%: o modelo passa a
  ver faixa em mais tiles negativos. Isso bate com o ruído medido acima. As caixas do OSM sem
  faixa visível (108 no refinado) ensinam o modelo a disparar em asfalto sem pintura ou em
  faixa apagada, e no geométrico ainda há faixas sem rótulo e caixas mal ajustadas.
* **O refinamento pelo modelo recupera boa parte da perda,** o que confirma que o gargalo é a
  qualidade da caixa e não a quantidade de dados.
* Ressalva: é um run por configuração (seed 0). Diferenças de 1 ponto ou menos estão dentro
  da variação esperada entre seeds, mas a queda do run geométrico não está.

**Conclusão:** com o dataset atual (1.106 tiles, já enriquecido 6×), acrescentar 337 tiles
rotulados automaticamente pelo OSM não ajuda. Usado como rótulo direto, o OSM atrapalha. Ele
serve como **pré-anotação**: indica onde estão as travessias e o modelo propõe as caixas,
mas uma revisão humana precisa descartar as caixas não confirmadas antes do treino. Esse é
o fluxo sugerido para a anotação manual das próximas classes.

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
* Uma seed por treino.

## Como reproduzir

No Colab (ortofotos e arruamento no Drive):

```bash
python -m scripts.osm.extrair_osm
python -m scripts.osm.localizar_tiles --ortofotos $DRIVE/Ortofotos
python -m scripts.osm.dataset_osm --ortofotos $DRIVE/Ortofotos --arruamento $DRIVE/base_arruamento --folhas H10 H11
python -m scripts.osm.refinar_caixas --pesos runs/obb/ab_y26_enriq_adamw/weights/best.pt
python -m scripts.osm.qualidade_osm --ortofotos $DRIVE/Ortofotos --arruamento $DRIVE/base_arruamento
python -m scripts.transformacao.enriquecer_dataset --nome crosswalk_atual_osm_ref \
    --origens dataset_ready data/processed/crosswalk_osm_refinado
```

A fila de treinos (`osm_treinos.sh`, no Drive) refaz os datasets se o runtime reiniciar e
retoma os treinos interrompidos. Avaliação:

```bash
python -m scripts.treino.avaliar runs/obb/{ab_y26_enriq_adamw,osm_y26_atual_osm,osm_y26_atual_osm_ref}/weights/best.pt \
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
