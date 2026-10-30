# Pipeline de inferência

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
│   │   │       └── *_ORTO_<r>_<c>.tif
│   │   └── tiles_filter/
│   │       └── *_ORTO/
│   │           └── *_ORTO_<r>_<c>.tif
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

## Classes

- mcc: Marcação de cruzamento rodocicloviário
- pare
- ftp-1: Faixa de travessia de pedestres - Tipo Zebrada
- pem: Setas indicativas de posicionamento na pista para a execução de movimentos

## Camadas para a máscara

[ARRUAMENTO_QUADRAS](https://ippuc.org.br/geodownloads/SHAPES_SIRGAS/ARRUAMENTO_QUADRAS_SIRGAS.zip) \
[CALCADAO](https://ippuc.org.br/geodownloads/SHAPES_SIRGAS/CALCADAO_SIRGAS.zip) \
passeio \
canteiro_central
