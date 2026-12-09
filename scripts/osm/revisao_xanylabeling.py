"""Pré-anotação para revisão humana no X-AnyLabeling (OSM indica onde, o modelo dá a caixa).

exportar: monta `revisao_osm/` com os tiles do OSM (`crossings/`: dataset_osm; `negatives/`:
negativos_osm, inclusive os descartados) e um JSON por imagem. O rótulo diz a origem da caixa:
  osm_modelo  travessia do OSM confirmada pelo modelo (caixa do modelo)
  modelo      faixa detectada pelo modelo que o OSM não tem
  osm         travessia do OSM sem detecção (caixa geométrica, a mais duvidosa)

recortar: copia a revisão recortando às bordas do tile as caixas que saem dele (como no DAN058).

importar: lê os JSON marcados com a flag `revisado` e grava um dataset no formato do DAN058
(`images/train/{positive,negative}` com JSON + `labels/` YOLO-OBB; toda caixa vira `crosswalk` e a
origem fica em `attributes`). Mede quantas caixas de cada origem o revisor manteve.

Executar: python -m scripts.osm.revisao_xanylabeling exportar --pesos best.pt
          python -m scripts.osm.revisao_xanylabeling recortar --entrada revisao_osm --saida revisao_osm_recortada
          python -m scripts.osm.revisao_xanylabeling importar --entrada revisao_osm_recortada
"""
import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from shapely.geometry import Polygon, box

from scripts.transformacao.enriquecer_dataset import espelhar
from scripts.utils.dataset import (CLASSES, DATASET_ORIGINAL, PROCESSADO, caminho_label, escrever_label,
                                   escrever_yaml, ler_label, listar_imagens)
from scripts.utils.xanylabeling import escrever_json, forma

ORIGENS = ["osm_modelo", "modelo", "osm"]


def exportar(args):
    from ultralytics import YOLO
    modelo = YOLO(args.pesos)
    shutil.rmtree(args.saida, ignore_errors=True)
    fontes = {"crossings": [PROCESSADO / "crosswalk_osm" / "images" / "train"],
              "negatives": [PROCESSADO / "crosswalk_osm_neg" / "images" / "train",
                            PROCESSADO / "crosswalk_osm_neg" / "discarded"]}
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
            escrever_json(args.saida / pasta / img.name, formas, h, w, {"revisado": False})
            manifesto[img.stem] = Counter(f["label"] for f in formas)
    (args.saida / "classes.txt").write_text("\n".join(ORIGENS + CLASSES) + "\n")
    (args.saida / "manifesto.json").write_text(json.dumps(manifesto, indent=2))
    print(f"{len(manifesto)} tiles -> {args.saida} |", dict(sum(manifesto.values(), Counter())))


def recortar(args):
    """Como no DAN058: caixa que sai do tile vira o retângulo alinhado da parte de dentro."""
    shutil.rmtree(args.saida, ignore_errors=True)
    shutil.copytree(args.entrada, args.saida)
    n = Counter()
    for js in sorted(args.saida.glob("*/*.json")):
        d = json.loads(js.read_text())
        tile, formas = box(0, 0, d["imageWidth"], d["imageHeight"]), []
        for s in d["shapes"]:
            p = Polygon(s["points"])
            if tile.contains(p):
                formas.append(s)
                continue
            dentro = p.intersection(tile)
            if dentro.area == 0:
                n["removidas"] += 1
                continue
            x0, y0, x1, y1 = dentro.bounds
            pts = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
            formas.append(forma(s["label"], pts, s["score"]) | {"description": s["description"]})
            n["recortadas"] += 1
            n["< 12 px"] += min(x1 - x0, y1 - y0) < 12
        js.write_text(json.dumps(d | {"shapes": formas}, indent=2))
    print(f"-> {args.saida} |", dict(n))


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
        h, w = d["imageHeight"], d["imageWidth"]
        formas = [forma(CLASSES[0], s["points"], origem=s["label"]) for s in d["shapes"] if len(s["points"]) == 4]
        img = raiz / "images" / "train" / ("positive" if formas else "negative") / d["imagePath"]
        img.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(js.with_name(d["imagePath"]), img)
        escrever_json(img, formas, h, w, d["flags"])
        pts = np.array([f["points"] for f in formas]).reshape(-1, 4, 2)
        escrever_label(caminho_label(img), np.zeros(len(pts), int), pts / [w, h])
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
    r = sub.add_parser("recortar")
    r.add_argument("--entrada", type=Path, default=PROCESSADO / "revisao_osm")
    r.add_argument("--saida", type=Path, default=PROCESSADO / "revisao_osm_recortada")
    args = parser.parse_args()
    {"exportar": exportar, "recortar": recortar, "importar": importar}[args.cmd](args)


if __name__ == "__main__":
    main()
