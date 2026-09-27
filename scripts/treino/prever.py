"""Gera uma grade com o ground truth e as previsões de cada modelo lado a lado.

Executar:
  python -m scripts.treino.prever runs/obb/baseline/weights/best.pt runs/obb/enriquecido/weights/best.pt --n 12
"""
import argparse
import random
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from scripts.treino.config import HIPERPARAMETROS
from scripts.utils.dataset import PROCESSADO, RELATORIOS, caminho_label, desenhar_poligonos, ler_label, listar_imagens


def rotular(img, texto):
    img = cv2.copyMakeBorder(cv2.resize(img, (256, 256)), 20, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(img, texto, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
    return img


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pesos", nargs="+")
    parser.add_argument("--fonte", default=str(PROCESSADO / "crosswalk_original" / "images" / "val"))
    parser.add_argument("--n", type=int, default=12)
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--saida", default=str(RELATORIOS / "previsoes.png"))
    args = parser.parse_args()

    imagens = random.Random(args.seed).sample(listar_imagens(Path(args.fonte)), args.n)
    modelos = {Path(p).parents[1].name: YOLO(p) for p in args.pesos}

    linhas = []
    for img_path in imagens:
        img = cv2.imread(str(img_path))
        celulas = [rotular(desenhar_poligonos(img, ler_label(caminho_label(img_path))[1]), "ground truth")]
        for nome, model in modelos.items():
            r = model.predict(str(img_path), conf=args.conf, imgsz=HIPERPARAMETROS["imgsz"],
                              device=args.device, verbose=False)[0]
            celulas.append(rotular(r.plot(line_width=1), nome))
        linhas.append(np.hstack(celulas))

    Path(args.saida).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(args.saida, np.vstack(linhas))
    print(f"Salvo em {args.saida}")


if __name__ == "__main__":
    main()
