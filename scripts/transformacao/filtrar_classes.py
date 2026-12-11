"""Gera uma cópia do dataset só com algumas classes, mantendo a divisão train/val/test.

As caixas das outras classes saem (a marca passa a ser fundo) e o tile que fica sem caixa vai
para `negative/`. As imagens são links para as do dataset de entrada; JSON e labels são reescritos.

Executar: python -m scripts.transformacao.filtrar_classes --entrada dataset_sinalizacao --saida dataset_3cls --classes ftp-1 mac pare
"""
import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.utils.dataset import caminho_label, escrever_label


def filtrar(entrada: Path, saida: Path, classes: list[str]) -> dict:
    shutil.rmtree(saida, ignore_errors=True)
    saida.mkdir(parents=True)
    contagem = {}
    for tif in sorted((entrada / "images").rglob("*.tif")):
        split = tif.relative_to(entrada / "images").parts[0]
        formas, d = [], None
        if tif.with_suffix(".json").exists():
            d = json.loads(tif.with_suffix(".json").read_text())
            formas = [f for f in d["shapes"] if f["label"] in classes]
        destino = saida / "images" / split / ("positive" if formas else "negative") / tif.name
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.symlink_to(tif.resolve())
        cls, pts = np.zeros(0, int), np.zeros((0, 4, 2))
        if formas:
            destino.with_suffix(".json").write_text(json.dumps(d | {"shapes": formas}, indent=2, ensure_ascii=False))
            cls = np.array([classes.index(f["label"]) for f in formas], int)
            pts = np.array([f["points"] for f in formas], float).reshape(-1, 4, 2) / [d["imageWidth"], d["imageHeight"]]
        escrever_label(caminho_label(destino), cls, pts)
        c = contagem.setdefault(split, Counter())
        c.update(f["label"] for f in formas)
        c["positive" if formas else "negative"] += 1
    (saida / "data.yaml").write_text("train: images/train\nval: images/val\ntest: images/test\nnames:\n"
                                     + "".join(f"  {i}: {c}\n" for i, c in enumerate(classes)))
    (saida / "classes.txt").write_text("\n".join(classes) + "\n")
    if (entrada / "split.json").exists():
        shutil.copy(entrada / "split.json", saida / "split.json")
    return contagem


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--entrada", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--classes", nargs="+", required=True)
    args = parser.parse_args()
    for split, c in filtrar(args.entrada, args.saida, args.classes).items():
        print(f"{split:6s}", dict(c))


if __name__ == "__main__":
    main()
