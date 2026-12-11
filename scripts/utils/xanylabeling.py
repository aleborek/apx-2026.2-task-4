"""Labels no formato do X-AnyLabeling (JSON ao lado da imagem) e conversão com o YOLO-OBB.

Todo dataset segue a estrutura do DAN058 (ver docs/dataset.md): `images/<split>/<grupo>/x.tif` +
`x.json` (X-AnyLabeling, para revisar) e `labels/<split>/<grupo>/x.txt` (YOLO-OBB, para treinar).

  json       gera o JSON a partir do .txt (não sobrescreve os existentes sem --forcar)
  yolo       gera o .txt a partir do JSON (depois de editar no X-AnyLabeling)
  verificar  confere se JSON e .txt têm as mesmas caixas

Executar: python -m scripts.utils.xanylabeling verificar dataset_ready
"""
import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np

from scripts.utils.dataset import CLASSES, caminho_label, escrever_label, ler_label, listar_imagens


def forma(rotulo, pts, score=None, **attributes):
    (x0, y0), (x1, y1) = pts[0], pts[1]
    return {"label": rotulo, "score": score, "points": np.asarray(pts).tolist(), "group_id": None,
            "description": f"conf {score:.2f}" if score else "", "difficult": False,
            "shape_type": "rotation", "flags": {}, "attributes": attributes, "kie_linking": [],
            "direction": math.atan2(y1 - y0, x1 - x0) % (2 * math.pi)}


def escrever_json(img: Path, formas: list, h: int, w: int, flags=None) -> None:
    img.with_suffix(".json").write_text(json.dumps({
        "version": "4.1.0", "flags": flags or {}, "shapes": formas, "imagePath": img.name,
        "imageData": None, "imageHeight": h, "imageWidth": w}, indent=2))


def ler_json(js: Path) -> tuple[np.ndarray, np.ndarray]:
    """Retorna (classes, pontos normalizados (n, 4, 2)), como `ler_label`."""
    d = json.loads(js.read_text())
    s = [s for s in d["shapes"] if len(s["points"]) == 4]
    if desconhecidos := {f["label"] for f in s} - set(CLASSES):
        raise ValueError(f"{js}: rótulos fora de CLASSES {desconhecidos}")
    cls = np.array([CLASSES.index(f["label"]) for f in s], dtype=int)
    pts = np.array([f["points"] for f in s], dtype=float).reshape(-1, 4, 2)
    return cls, pts / [d["imageWidth"], d["imageHeight"]]


def para_json(raiz: Path, forcar=False) -> int:
    n = 0
    for img in listar_imagens(raiz / "images"):
        if img.with_suffix(".json").exists() and not forcar:
            continue
        h, w = cv2.imread(str(img), cv2.IMREAD_UNCHANGED).shape[:2]
        cls, pts = ler_label(caminho_label(img))
        escrever_json(img, [forma(CLASSES[c], p * [w, h]) for c, p in zip(cls, pts)], h, w)
        n += 1
    return n


def para_yolo(raiz: Path) -> int:
    imgs = [i for i in listar_imagens(raiz / "images") if i.with_suffix(".json").exists()]
    for img in imgs:
        escrever_label(caminho_label(img), *ler_json(img.with_suffix(".json")))
    return len(imgs)


def verificar(raiz: Path, tol=1e-3) -> list[Path]:
    divergentes = []
    for img in listar_imagens(raiz / "images"):
        js = img.with_suffix(".json")
        if not js.exists():
            divergentes.append(img)
            continue
        (ca, a), (cb, b) = ler_label(caminho_label(img)), ler_json(js)
        if len(a) != len(b) or (cb != ca).any() or np.abs(np.clip(b, 0, 1) - np.clip(a, 0, 1)).max(initial=0) > tol:
            divergentes.append(img)
    return divergentes


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cmd", choices=["json", "yolo", "verificar"])
    parser.add_argument("raiz", type=Path)
    parser.add_argument("--forcar", action="store_true")
    args = parser.parse_args()
    if args.cmd == "json":
        print(f"{para_json(args.raiz, args.forcar)} JSON gerados")
    elif args.cmd == "yolo":
        print(f"{para_yolo(args.raiz)} labels gerados")
    else:
        div = verificar(args.raiz)
        print(f"{len(listar_imagens(args.raiz / 'images'))} imagens, {len(div)} divergentes")
        for img in div[:20]:
            print(" ", img.relative_to(args.raiz))


if __name__ == "__main__":
    main()
