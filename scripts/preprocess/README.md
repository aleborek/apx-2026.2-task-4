# Pré-processamento de ortofotos (`preprocessa.py`)

Script único que recebe uma ortofoto e devolve uma versão melhorada isolando
elementos urbanos para leitura de sinalização horizontal (faixas de pedestre, setas,
linhas de retenção, áreas zebradas, inscrições, cicloviárias, vagas, linhas longitudinais).
Não detecta, não classifica e não treina nada, só pré-processamento de imagem.

## Instalação

```bash
pip install opencv-python numpy rasterio geopandas
```

- `rasterio` é opcional: só é necessário para ler/escrever `.tif`/`.tiff`
  mantendo o georreferenciamento (CRS e transform). Sem ele, o script
  ainda funciona com `.png`/`.jpg`, e GeoTIFFs são lidos como imagem
  comum (aviso no terminal, sem preservar georreferenciamento).
- `geopandas` é opcional: só é necessário para `--vias`/`--quadras`
  (máscara de rua a partir de camadas do SIG).

## Uso básico

```bash
python preprocessa.py <entrada> <saida>
```

```bash
python preprocessa.py data/img/H10/h10.tif data/img/H10/h10_melhorada.tif
```

## Uso recomendado (com máscara de rua e CRS)

```bash
python preprocessa.py data/img/H10/h10.tif data/img/H10/h10_isolada.tif \
    --crs EPSG:29192 --cores --isolar-ruido \
    --vias data/raw/eixo_rua_sad69/EIXO_RUA.shp
```

---

## Conceitos — Datum, CRS, EPSG, UTM

Isso tudo serve pra uma coisa só: dizer onde um ponto está na Terra usando
números. O problema é que existe mais de uma "regra" pra gerar esses
números, e misturar duas regras diferentes é o que desalinha o mapa.

- **Datum**: o "ponto de partida" pra medir esses números. A Terra não é
  uma bola perfeita, então pra medir posições alguém tem que fixar um
  modelo de referência e um zero. É como duas pessoas medindo a mesma
  sala com trena, cada uma começando de um canto diferente: as duas
  estão "certas", mas os números de uma ficam deslocados em relação aos
  da outra.

- **SAD69 e SIRGAS 2000** são dois datums usados no Brasil. SAD69 é o
  antigo (anos 60/70); SIRGAS 2000 é o novo (feito pra bater com GPS),
  oficial no Brasil desde 2015. **Em Curitiba os dois ficam ~65m
  deslocados entre si** — o suficiente pra uma máscara de rua cair em
  cima do telhado do vizinho se você usar o datum errado. Um `--crs`
  errado não dá erro nenhum, só desalinha tudo silenciosamente.

- **Projeção / UTM**: a Terra é redonda, o mapa é plano — projeção é o
  jeito de "achatar" a esfera no papel. UTM é uma dessas formas: corta o
  mundo em fatias (zonas); Curitiba fica na zona 22 Sul. É o que faz as
  coordenadas saírem em metros "bonitinhos" (não em graus).

- **CRS** (Sistema de Referência de Coordenadas) é o pacote completo:
  datum + projeção + unidade. É o "manual de regras" que diz o que os
  números significam. Sem saber o CRS, `673200` sozinho não quer dizer
  nada — `673200` em SAD69 e `673200` em SIRGAS são lugares diferentes.

- **EPSG**: como descrever o CRS por extenso é chato, existe um catálogo
  com um número pra cada um. `EPSG:31982` = SIRGAS 2000 / UTM 22S.
  `EPSG:29192` = SAD69 / UTM 22S. São atalhos pro manual de regras.

- **`.tfw` e `.prj`**: um `.tfw` (world file, acompanha `.tif`) diz só "a
  imagem começa em tal coordenada e cada pixel vale tantos metros" — ele
  NÃO diz o datum. Já um `.prj` (acompanha shapefile) diz o CRS completo.
  Por isso os shapefiles deste projeto "sabem" seu CRS e a ortofoto
  crua (só `.tif` + `.tfw`) fica "muda" — é por isso que o script tem a
  flag `--crs`, pra você informar manualmente o que falta.

**Como descobrir o datum certo de uma ortofoto muda**: não dá pra
adivinhar só olhando o arquivo. Teste as duas hipóteses com
`--isolar-ruido` + `--vias` e veja qual deixa a máscara de rua em cima do
asfalto (e não invadindo quarteirão):

```bash
python preprocessa.py entrada.tif saida_sirgas.tif --crs EPSG:31982 --isolar-ruido --vias EIXO_RUA.shp
python preprocessa.py entrada.tif saida_sad69.tif  --crs EPSG:29192 --isolar-ruido --vias EIXO_RUA.shp
```

O `data/img/H10/h10.tif` deste projeto é **SAD69** — confirmamos isso testando
pixel a pixel: rasterizamos a máscara de rua nas duas hipóteses de CRS e
medimos quanto da máscara caía em cima de telhado (alta saturação) vs.
asfalto (baixa saturação). SAD69 bateu muito melhor (telhado 10,9%→6,4%,
asfalto 21,2%→27,2%).

---

## Datasets em `data/raw/`

Todos os datasets abaixo vieram da base cartográfica presumida do IPPUC
(confirmar com a diretoria antes de usar em entregas oficiais) e estão em
**SAD69** (`EPSG:29192`), coerente com ortofotos antigas tipo `h10.tif`.

**Fonte das ortofotos**: [Geodownloads / Ortofoto — IPPUC](https://ippuc.org.br/geodownloads/ortofoto/ortofotos.html)
— portal oficial de download de ortofotos de Curitiba (1999, 2003, 2007
disponíveis ali). A página não documenta datum/CRS dos arquivos ("caráter
meramente informativo"), então a confirmação de SAD69 vs. SIRGAS 2000
continua sendo o teste pixel a pixel descrito acima, não algo que dá pra
ler na fonte. Dúvida técnica: geoprocessamento@ippuc.org.br.

Um deles (`LOTES_202110`) foi testado mas não ficou no repositório por
tamanho e por não ser usado no pipeline — ver o motivo na seção dele.

### `eixo_rua_sad69/EIXO_RUA.shp` — eixo viário (recomendado para `--vias`)

Linha central de cada logradouro de Curitiba (~40 mil trechos). Colunas
relevantes: `NMVIA` (nome), `SVIARIO` (classe funcional: `NORMAL`,
`COLETORA 1/2`, `SETORIAL 1/2`, `CENTRAL`, `PRIORITÁRIA`, `EXTERNA`,
`OUTRAS VIAS`, `RODOVIA ...`), `STATUS` (`OFICIAL`, `NÃO OFICIAL`,
`OFICIAL - NÃO IMPLANTADA`, `NÃO IMPLANTADA`).

- É a base do `--vias`: o script usa `SVIARIO` pra variar a largura do
  buffer por classe (`LARGURA_POR_TIPO` no topo do `preprocessa.py` —
  rua local 10m, coletora 14-16m, setorial 16-20m, rodovia 20-30m; são
  estimativas, ajustáveis).
- O script filtra sozinho trechos `NÃO IMPLANTADA` (via planejada, nunca
  construída — 775 trechos neste arquivo) porque eles não existem de
  verdade na ortofoto.
- Encoding: o `.cpg` (quando existe) costuma dizer UTF-8 mas o texto às
  vezes está em Latin-1; `preprocessa.py` já tenta os dois
  automaticamente.
- Existiu uma versão em SIRGAS 2000 (`eixo_rua_sirgas`), removida do
  repo por estar desalinhada com as ortofotos deste projeto.

### `quadras_sad69/ARRUAMENTO_QUADRAS.shp` — quarteirões (alternativa pior a `--vias`)

Polígono `TIPO='QUADRA'` por quarteirão. Testado como método de máscara
de rua via inversão (`rua = tudo fora da quadra`, flag `--quadras`) e
**é pior que `--vias`**: o polígono de quadra do IPPUC para na linha de
lote, não no meio-fio, então "fora da quadra" sempre inclui a calçada
inteira e um pedaço de telhado de borda. Medido pixel a pixel: telhado
6,5% / asfalto 25,6%, contra 4,9% / 30,2% do eixo com largura por classe.
Mantido só por completude — use `--vias`.

### `LOTES_202110.shp` — lotes cadastrais (testado, não está neste repo)

**Não incluído no repositório** (o `.shp`+`.dbf` somam ~114MB, e o
dataset não é usado no pipeline — ver por quê abaixo). Se precisar dele
de novo, é a mesma fonte dos outros datasets (base cartográfica
presumida do IPPUC).

Polígono de cada lote/parcela cadastral (308.293 feições, extração de
outubro/2021). Colunas: `CDLOTE`, `INSCIMOB` (inscrição imobiliária),
`CDVIA`/`NMVIA` (via de testada), `NUM_PRED` (numeração predial).

Testamos a hipótese de que lote (mais fino que quadra) chegaria mais
perto do meio-fio de verdade como base de inversão — não chega: deu
praticamente o mesmo resultado de `quadras_sad69` (telhado 6,4% / asfalto
26,2%). O motivo é geométrico: a linha de frente do lote é a divisa com o
logradouro público, não o meio-fio — a calçada fica *depois* dessa linha,
antes do meio-fio de fato. Tanto lote quanto quadra param no mesmo lugar.
Não é usado no pipeline; poderia servir pra associar uma detecção de
sinalização a um endereço/lote específico em relatórios (etapa de SIG,
não de pré-processamento) — mas isso é hipotético, sem o arquivo aqui.

### `sist_viario_classificado_sad69/SIST_VIARIO_CLASSIFICADO.shp` — não usado

Linhas do sistema viário oficialmente classificado por lei (1.240
trechos, sem rua local). Coluna `SIST_VIARI` tem as **mesmas classes**
que `SVIARIO` do `EIXO_RUA` (o que `LARGURA_POR_TIPO` já usa), só que
cobrindo menos trechos — não tem nenhuma largura em metros, e não
destrava nada que o eixo completo já não tenha. O único diferencial
(`STATUS`/lei de oficialização) também existe no `EIXO_RUA`
(`STATUS`/`STATUS_DEM`), que é onde achamos os trechos `NÃO IMPLANTADA`
a filtrar. Serve só de conferência cruzada se a classificação de algum
trecho do eixo parecer errada; não é usado no pipeline hoje.

### `ciclovias_sad69/CICLOVIA_OFICIAL.shp` — gabarito para a classe "cicloviárias"

Malha cicloviária oficial (658 trechos). Coluna `TIPO` distingue o que
tem pintura viária de verdade do que não tem:

| `TIPO` | Tem pintura horizontal na pista? |
|---|---|
| `CICLOFAIXA` (93) | Sim — faixa pintada na via |
| `CICLOFAIXA SOBRE A CALÇADA` (79) | Sim — pintada, mas sobre a calçada |
| `CICLOFAIXA (VIA CALMA)` (60) | Parcial — sinalização mais leve |
| `CICLOVIA` (80) | Não necessariamente — pista física segregada |
| `PASSEIO COMPARTILHADO` (342) | Não — é calçada, sem pintura de trânsito |
| `DESCARACTERIZADA` (4) | Não — deixou de existir |

**Não melhora a precisão da máscara de rua** (isso é função de CRS +
largura do buffer, e essa camada tem o mesmo alinhamento de qualquer
outra em SAD69). Serve como **gabarito**: filtrando
`TIPO in ('CICLOFAIXA', 'CICLOFAIXA SOBRE A CALÇADA')` você sabe onde
esperar a pintura vermelha da classe "cicloviárias" do briefing, útil
pra validar/treinar a detecção depois — não no pré-processamento em si.

### `ciclorrota_sad69/CICLORROTA.shp` — sem pintura contínua esperada

Rotas cicláveis sinalizadas só por placa/tacha, sem pista segregada nem
faixa pintada contínua (139 trechos). Serve como referência de onde
*não* esperar muita pintura cicloviária, pra não confundir "rota sem
pintura" com falha de detecção depois.

### `paraciclo_sad69/PARACICLO.shp` — não relacionado a sinalização horizontal

Pontos de bicicletário (199 unidades) — mobiliário urbano na calçada, não
pintura de via. Não tem relação com nenhuma das classes do briefing
(faixas, setas, linhas de retenção, áreas zebradas, inscrições,
cicloviárias, vagas, linhas longitudinais). Mantido por ter vindo no
mesmo lote de dados cicloviários; não é insumo do pré-processamento nem
da detecção.

---

## Máscara de rua: use `--vias`, não `--quadras`

- `--vias EIXO_RUA.shp` (recomendado): buffer em volta do eixo da via,
  largura por classe funcional. Filtra sozinho trechos `NÃO IMPLANTADA`.
- `--quadras ARRUAMENTO_QUADRAS.shp`: inverte o polígono de quadra.
  Testado e é pior (ver acima). Mantido só por completude.

Se passar os dois, `--quadras` tem prioridade — normalmente não é o que
você quer.

## Opções

| Flag | Descrição | Padrão |
|---|---|---|
| `--crs EPSG:XXXX` | Atribui CRS na gravação, para `.tif` que só têm `.tfw` (sem efeito — com aviso — se a entrada não for GeoTIFF ou já tiver CRS embutido) | nenhum (mantém sem CRS) |
| `--vias ARQUIVO` | Eixo viário (shp/gpkg) para restringir `--cores`/`--isolar-ruido` à rua, largura por classe | nenhum |
| `--largura-via N` | Largura de buffer (m) só para trechos sem classe reconhecida em `--vias` | `16.0` |
| `--quadras ARQUIVO` | Polígono de quadras — alternativa a `--vias`, pior na prática (ver acima) | nenhum |
| `--cores` | Realça branco/amarelo/vermelho da sinalização sem estourar (usa `--vias`/`--quadras` se houver, senão roda na imagem toda) | desativado |
| `--isolar-ruido` | Escurece tudo fora da área de rua — reduz ruído visual de telhado/vegetação (pág. 3 do briefing). Exige `--vias` ou `--quadras` | desativado |
| `--ganho-sombra N` | Teto do reacendimento de sombra | `3.0` |
| `--suavizacao N` | Suavidade da borda da sombra (maior = mais suave) | `40` |
| `--clahe-clip N` | Limite de contraste do CLAHE aplicado após reacender sombra | `1.5` |
| `--nitidez N` | Força do unsharp mask | `0.6` |
| `--mascara CAMINHO` | Salva a máscara de sombra detectada (diagnóstico) | desativado |
| `--pintura CAMINHO` | Salva realce da pintura por white top-hat (extra, não é saída padrão) | desativado |
| `--binariza CAMINHO` | Salva binarização adaptativa (extra, não é saída padrão) | desativado |

Outras constantes (filtro bilateral, threshold de sombra, teto de branco
etc.) ficam no topo do arquivo, na seção `PARÂMETROS`.

## O que o script faz (nesta ordem)

1. **Carrega** a ortofoto preservando georreferenciamento (GeoTIFF via
   `rasterio`, ou imagem comum via OpenCV). Se faltar CRS e `--crs` for
   passado, atribui na hora de gravar.
2. **Gera a máscara de rua** (opcional, se `--vias`/`--quadras`) — isso
   roda ANTES do nivelamento de sombra de propósito: o passo seguinte
   usa essa máscara pra saber o que é rua de verdade.
3. **Detecta sombra** (`mascara_sombra`): região escura E pouco saturada
   (sombra "cinza", não superfície colorida escura), com borda suavizada.
4. **Reacende a sombra por trecho** (`reacender_sombra`): estima, pixel a
   pixel, o brilho esperado do asfalto ao sol na vizinhança (amostrado só
   em pixel de rua, quando há máscara — telhado/vegetação contaminariam a
   referência) e multiplica os pixels escuros até igualar essa referência
   local. A pintura, mais clara que o asfalto ao redor, sobe junto e
   volta a aparecer mesmo dentro da sombra — desde que tenha sido
   capturada pelo sensor. Sombra muito profunda (quase sem informação)
   ganha mais ruído que detalhe; isso é limite físico da foto, não do
   algoritmo. Depois, um CLAHE leve recupera textura local.
5. **Reduz ruído** com filtro bilateral (preserva bordas da pintura).
6. **Realça cor da sinalização** (opcional, `--cores`): sobe brilho do
   branco até um teto (nunca estoura) e satura amarelo/vermelho, restrito
   à máscara de rua se houver.
7. **Nitidez** (unsharp mask brando).
8. **Isola a rua** (opcional, `--isolar-ruido`): escurece tudo fora da
   máscara de rua — por rodar depois do nivelamento de sombra, o fundo
   preto não se confunde com sombra profunda de asfalto.
9. **Salva**, regravando o mesmo CRS/transform da entrada (ou o `--crs`
   informado) se for GeoTIFF.
10. Saídas extra opcionais: `--mascara` (diagnóstico de sombra),
    `--pintura` (white top-hat), `--binariza` (binarização adaptativa) —
    nenhuma delas é a saída padrão.
