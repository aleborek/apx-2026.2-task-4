# ARTICULACAO — grade-índice de folhas de ortofoto do IPPUC

Shapefile com o **índice de quadrículas** (malha de articulação) das
ortofotos de Curitiba: um polígono retangular por célula, com o código
da célula e os limites reais dela.

- **Colunas**: `CD_ARTIC` (código da célula, ex.: `G21-SO`, `H20-SE` —
  letra+número da célula principal + quadrante SO/SE/NE/NO) e
  `ID_FOLHA`.
- **CRS**: `EPSG:31982` (SIRGAS 2000 / UTM 22S) — mesmo CRS do
  `base_arruamento/` em `data/amostra_orto/`.
- **1.248 células**, cobrindo Curitiba inteira. Cada célula: 800m × 600m.

## Por que isso está aqui

Os tiles `*_ORTO.tif` de `data/amostra_orto/` (`G21-SO`, `H20-SE`,
`I24-SE`, `I5-SO`) não tinham CRS nem `.tfw` - nenhum georreferenciamento.
O nome do arquivo já era a chave: é exatamente o `CD_ARTIC` dessa grade.
Bastou casar `{CD_ARTIC}_ORTO.tif` com essa tabela pra recuperar os
limites reais de cada tile (ver `scripts/detect/georreferenciar_amostra.py`).

**Confirmado visualmente**: sobrepondo o `EIXO_RUA` nos tiles com o
transform calculado a partir dessa grade, as ruas do vetor caem
exatamente em cima do asfalto da foto, em duas células testadas
(`G21-SO`, `H20-SE`) — sem ajuste manual nenhum.

## Origem

Espelho de dados abertos do IPPUC hospedado pela UFPR:
<https://dadosabertos.c3sl.ufpr.br/curitiba-ippuc/GEOCURITIBA/ARTICULACAO/>,
obtido em 2026-09-15. Fonte original: IPPUC (mesma base do resto do
projeto) — confirmar com a diretoria antes de usar em entregas oficiais.
