"""Compara modelos na mesma validação.

Reporta as métricas de detecção do Ultralytics (P, R, mAP50, mAP50-95) e a
métrica por tile em vários limiares de confiança,
como no Estudo 1 do levantamento.

Executar:
  python -m scripts.treino.avaliar runs/obb/baseline/weights/best.pt runs/obb/enriquecido/weights/best.pt
"""
import argparse
import json
from pathlib import Path

import pandas as pd
import torch
from ultralytics import YOLO

from scripts.treino.config import HIPERPARAMETROS
from scripts.utils.dataset import PROCESSADO, RELATORIOS, caminho_label, ler_label, listar_imagens


def metricas_por_tile(model, imagens, confs, device):
    gt = [ler_label(caminho_label(p))[0].size > 0 for p in imagens]
    max_conf = []
    for r in model.predict([str(p) for p in imagens], conf=min(confs), imgsz=HIPERPARAMETROS["imgsz"],
                           device=device, stream=True, verbose=False):
        max_conf.append(float(r.obb.conf.max()) if len(r.obb) else 0.0)

    linhas = {}
    for c in confs:
        pred = [m >= c for m in max_conf]
        tp = sum(p and g for p, g in zip(pred, gt))
        fp = sum(p and not g for p, g in zip(pred, gt))
        fn = sum(g and not p for p, g in zip(pred, gt))
        precisao = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precisao * recall / (precisao + recall) if precisao + recall else 0.0
        linhas[f"tile_P@{c}"], linhas[f"tile_R@{c}"], linhas[f"tile_F1@{c}"] = precisao, recall, f1
    return linhas


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pesos", nargs="+")
    parser.add_argument("--data", default=str(PROCESSADO / "crosswalk_original" / "data.yaml"))
    parser.add_argument("--confs", nargs="+", type=float, default=[0.10, 0.25, 0.50])
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--saida", default=str(RELATORIOS / "comparacao.json"))
    args = parser.parse_args()

    imagens = listar_imagens(Path(args.data).parent / "images" / "val")
    resultados = {}
    for peso in args.pesos:
        nome = Path(peso).parents[1].name
        model = YOLO(peso)
        r = model.val(data=args.data, imgsz=HIPERPARAMETROS["imgsz"], device=args.device,
                      plots=False, verbose=False, project=str(RELATORIOS / "val"), name=nome, exist_ok=True)
        resultados[nome] = {
            "P": r.box.mp, "R": r.box.mr, "mAP50": r.box.map50, "mAP50-95": r.box.map,
            **metricas_por_tile(model, imagens, args.confs, args.device),
        }

    tabela = pd.DataFrame(resultados)
    print(tabela.round(4).to_string())
    Path(args.saida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.saida).write_text(json.dumps(resultados, indent=2))
    print(f"\nSalvo em {args.saida}")


if __name__ == "__main__":
    main()
