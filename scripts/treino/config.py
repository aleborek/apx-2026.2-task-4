from scripts.utils.dataset import RAIZ

PROJETO_RUNS = RAIZ / "runs" / "obb"

# Tabela 1 do Relatório do IPPUC (augmentação online, igual em todos os experimentos).
HIPERPARAMETROS = {
    "imgsz": 256,
    "hsv_h": 0.03,
    "hsv_s": 1.0,
    "hsv_v": 0.5,
    "degrees": 10,
    "translate": 0.2,
    "scale": 0.2,
    "shear": 5,
    "flipud": 0.1,
    "fliplr": 0.7,
    "mosaic": 1.0,
    "mixup": 0.2,
    "copy_paste": 0.1,
    "dfl": 12,
    "box": 7,
    "patience": 30,
}
