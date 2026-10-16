"""Desenha os labels sobre um tile e suas variantes para conferir as transformações.

Executar: python -m scripts.transformacao.visualizar_labels --n 6
"""
import argparse
import random

import cv2
import numpy as np

from scripts.utils.dataset import PROCESSADO, RELATORIOS, caminho_label, desenhar_poligonos, ler_label

SUFIXOS = ["", "_hflip", "_vflip", "_rot90", "_rot270", "_foto"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", default="crosswalk_enriquecido")
    parser.add_argument("--n", type=int, default=6, help="quantidade de tiles (linhas da grade)")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    pasta = PROCESSADO / args.dataset / "images" / "train"
    positivos = [
        p for p in sorted(pasta.glob("*.tif"))
        if not any(p.stem.endswith(s) for s in SUFIXOS[1:]) and ler_label(caminho_label(p))[0].size
    ]
    linhas = []
    for base in random.Random(args.seed).sample(positivos, args.n):
        celulas = []
        for sufixo in SUFIXOS:
            img_path = base if not sufixo else pasta / f"{base.stem}{sufixo}.png"
            img = cv2.imread(str(img_path))
            img = desenhar_poligonos(img, ler_label(caminho_label(img_path))[1])
            celulas.append(cv2.copyMakeBorder(cv2.resize(img, (256, 256)), 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
        linhas.append(np.hstack(celulas))

    RELATORIOS.mkdir(parents=True, exist_ok=True)
    destino = RELATORIOS / "variantes_labels.png"
    cv2.imwrite(str(destino), np.vstack(linhas))
    print(f"Colunas: original, {', '.join(s[1:] for s in SUFIXOS[1:])} -> {destino}")


if __name__ == "__main__":
    main()
