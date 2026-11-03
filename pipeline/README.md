# Pipeline de inferência

## Classes

- mcc: Marcação de cruzamento rodocicloviário
- pare
- ftp-1: Faixa de travessia de pedestres - Tipo Zebrada
- pem: Setas indicativas de posicionamento na pista para a execução de movimentos

## Camadas para a máscara

### Shapefile

- [ARRUAMENTO_QUADRAS](https://ippuc.org.br/geodownloads/SHAPES_SIRGAS/ARRUAMENTO_QUADRAS_SIRGAS.zip)
- [CALCADAO](https://ippuc.org.br/geodownloads/SHAPES_SIRGAS/CALCADAO_SIRGAS.zip)

### GeoPackage

- passeio
- canteiro_central

## Estrutura de pastas

```
./
├── data/
│   ├── dataset/
│   │   ├── annotation/
│   │   │   ├── *_ORTO_<ln>_<col>.tif
│   │   │   └── *_ORTO_<ln>_<col>.json
│   │   ├── train/
│   │   │   ├── images/
│   │   │   │   └── *_ORTO_<r>_<c>.tif
│   │   │   └── labels/
│   │   │       └── *_ORTO_<r>_<c>.txt
│   │   ├── val/
│   │   │   ├── images/
│   │   │   │   └── *_ORTO_<r>_<c>.tif
│   │   │   └── labels/
│   │   │       └── *_ORTO_<r>_<c>.txt
│   │   ├── test/
│   │   │   └── images/
│   │   │       └── *_ORTO_<r>_<c>.tif
│   │   └── classes.txt
│   ├── imgs/
│   │   ├── in/
│   │   │   ├── *_ORTO.tif
│   │   │   └── *_ORTO.tfw
│   │   ├── mask/
│   │   │   ├── *_ORTO.tif
│   │   │   └── *_ORTO.tfw
│   │   ├── tiles/
│   │   │   └── *_ORTO/
│   │   │       └── *_ORTO_<pixel_ln>_<pixel_col>.tif
│   │   └── tiles_filtered/
│   │       └── *_ORTO/
│   │           └── *_ORTO_<pixel_ln>_<pixel_col>.tif
│   ├── layers/
│   │   ├── <layer1>/
│   │   │   ├── <layer1>.shp
│   │   │   └── ...
│   │   └── <layer2>/
│   │       └── <layer2>.gpkg
│   └── detections.csv
├── src/
│   └── *.py
├── conf.py
└── dataset.yaml
```
