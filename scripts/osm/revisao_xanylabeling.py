"""Pré-anotação para revisão humana no X-AnyLabeling (OSM indica onde, o modelo dá a caixa).

exportar: monta `revisao_osm/` com os tiles do OSM (`faixas/`: dataset_osm; `negativos/`:
negativos_osm, inclusive os descartados) e um JSON por imagem. O rótulo diz a origem da caixa:
  osm_modelo  travessia do OSM confirmada pelo modelo (caixa do modelo)
  modelo      faixa detectada pelo modelo que o OSM não tem
  osm         travessia do OSM sem detecção (caixa geométrica, a mais duvidosa)

importar: lê os JSON marcados com a flag `revisado`, grava um dataset YOLO-OBB (toda caixa vira
`crosswalk`) e mede quantas caixas de cada origem o revisor manteve.

Executar: python -m scripts.osm.revisao_xanylabeling exportar --pesos best.pt
          python -m scripts.osm.revisao_xanylabeling importar --entrada revisao_osm
"""
import argparse
import json
import math
import shutil
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from shapely.geometry import Polygon

from scripts.transformacao.enriquecer_dataset import espelhar
from scripts.utils.dataset import (CLASSES, DATASET_ORIGINAL, PROCESSADO, caminho_label, escrever_label,
                                   escrever_yaml, ler_label, listar_imagens)

ORIGENS = ["osm_modelo", "modelo", "osm"]


def forma(rotulo, pts, score=None):
    (x0, y0), (x1, y1) = pts[0], pts[1]
    return {"label": rotulo, "score": score, "points": pts.tolist(), "group_id": None,
            "description": f"conf {score:.2f}" if score else "", "difficult": False,
            "shape_type": "rotation", "flags": {}, "attributes": {}, "kie_linking": [],
            "direction": math.atan2(y1 - y0, x1 - x0) % (2 * math.pi)}


def exportar(args):
    from ultralytics import YOLO
    modelo = YOLO(args.pesos)
    shutil.rmtree(args.saida, ignore_errors=True)
    fontes = {"faixas": [PROCESSADO / "crosswalk_osm" / "images" / "train"],
              "negativos": [PROCESSADO / "crosswalk_osm_neg" / "images" / "train",
                            PROCESSADO / "crosswalk_osm_neg" / "descartados"]}
    manifesto = {}
    for pasta, origens in fontes.items():
        (args.saida / pasta).mkdir(parents=True)
        for img in [p for o in origens for p in listar_imagens(o)]:
            h, w = cv2.imread(str(img)).shape[:2]
            osm = ler_label(caminho_label(img))[1] * [w, h] if "images" in img.parts else np.zeros((0, 4, 2))
            r = modelo.predict(str(img), conf=args.conf, imgsz=256, verbose=False)[0]
            det, conf = r.obb.xyxyxyxy.cpu().numpy(), r.obb.conf.cpu().numpy()
            casa = [any(Polygon(o).intersects(Polygon(d)) for o in osm) for d in det]
            formas = [forma("osm_modelo" if c else "modelo", d, float(s)) for d, s, c in zip(det, conf, casa)]
            formas += [forma("osm", o) for o in osm if not any(Polygon(o).intersects(Polygon(d)) for d in det)]
            shutil.copy(img, args.saida / pasta / img.name)
            (args.saida / pasta / img.with_suffix(".json").name).write_text(json.dumps({
                "version": "4.1.0", "flags": {"revisado": False}, "shapes": formas, "imagePath": img.name,
                "imageData": None, "imageHeight": h, "imageWidth": w}, indent=2))
            manifesto[img.stem] = Counter(f["label"] for f in formas)
    (args.saida / "classes.txt").write_text("\n".join(ORIGENS + CLASSES) + "\n")
    (args.saida / "manifesto.json").write_text(json.dumps(manifesto, indent=2))
    print(f"{len(manifesto)} tiles -> {args.saida} |", dict(sum(manifesto.values(), Counter())))


def importar(args):
    manifesto = json.loads((args.entrada / "manifesto.json").read_text())
    raiz = PROCESSADO / args.nome
    shutil.rmtree(raiz, ignore_errors=True)
    espelhar(DATASET_ORIGINAL / "images" / "val", raiz / "images" / "val")
    antes, depois = Counter(), Counter()
    for js in sorted(args.entrada.glob("*/*.json")):
        d = json.loads(js.read_text())
        if not d["flags"].get("revisado"):
            continue
        img = raiz / "images" / "train" / d["imagePath"]
        img.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(js.with_name(d["imagePath"]), img)
        pts = np.array([s["points"] for s in d["shapes"] if len(s["points"]) == 4]).reshape(-1, 4, 2)
        escrever_label(caminho_label(img), np.zeros(len(pts), int), pts / [d["imageWidth"], d["imageHeight"]])
        antes.update(manifesto[js.stem])
        depois.update(s["label"] for s in d["shapes"])
    escrever_yaml(raiz)
    n = len(listar_imagens(raiz / "images" / "train"))
    print(f"{n} tiles revisados -> {raiz}")
    for o in ORIGENS:
        print(f"{o:11s} mantidas {depois[o]}/{antes[o]}" + (f" ({depois[o] / antes[o]:.0%})" if antes[o] else ""))
    print("novas (rótulo", CLASSES[0] + "):", depois[CLASSES[0]])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("exportar")
    e.add_argument("--pesos", required=True)
    e.add_argument("--conf", type=float, default=0.25)
    e.add_argument("--saida", type=Path, default=PROCESSADO / "revisao_osm")
    i = sub.add_parser("importar")
    i.add_argument("--entrada", type=Path, default=PROCESSADO / "revisao_osm")
    i.add_argument("--nome", default="crosswalk_osm_revisado")
    args = parser.parse_args()
    exportar(args) if args.cmd == "exportar" else importar(args)


if __name__ == "__main__":
    main()
