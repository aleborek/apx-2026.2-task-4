# Pipeline de inferência

Pipeline com etapas customizáveis, incluindo aplicação de máscaras a partir de
camadas, corte em tiles e inferência. Atualmente, os resultados são escritos em
um arquivo CSV e os recortes das caixas de detecção podem ser salvos.

## Configuração

Toda a configuração da pipeline se encontra no arquivo `conf.py`.

## Execução

```py
$ python3 src/main.py
```

## Camadas para a máscara

### Shapefile

- [ARRUAMENTO_QUADRAS](https://ippuc.org.br/geodownloads/SHAPES_SIRGAS/ARRUAMENTO_QUADRAS_SIRGAS.zip)
- [CALCADAO](https://ippuc.org.br/geodownloads/SHAPES_SIRGAS/CALCADAO_SIRGAS.zip)

### GeoPackage

- passeio
- canteiro_central

## Sugestão de estrutura de pastas

```
./
├── data/
│   ├── imgs/
│   │   ├── in/
│   │   │   ├── *_ORTO.tif
│   │   │   └── *_ORTO.tfw
│   │   ├── mask/
│   │   │   ├── *_ORTO.tif
│   │   │   └── *_ORTO.tfw
│   │   ├── tiles/
│   │   │   └── *_ORTO/
│   │   │       └── *_ORTO_<px_ln>_<px_col>.tif
│   │   └── tiles_filtered/
│   │       └── *_ORTO/
│   │           └── *_ORTO_<px_ln>_<px_col>.tif
│   ├── layers/
│   │   ├── <layer1>/
│   │   │   ├── <layer1>.shp
│   │   │   └── ...
│   │   └── <layer2>/
│   │       └── <layer2>.gpkg
│   └── detections.csv
├── src/
│   └── *.py
└── conf.py
```
