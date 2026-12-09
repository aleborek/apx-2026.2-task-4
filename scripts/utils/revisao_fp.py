"""Separa para revisão os tiles em que o modelo vê marcas que não estão anotadas.

Casos:
  negativo: tile sem anotação com alguma detecção;
  extra:    tile anotado com detecção (conf >= --conf-extra) que não cruza nenhuma caixa anotada.

Cada tile vai para `<saida>/<folha>/` com um JSON do X-AnyLabeling que contém as anotações
existentes e as detecções novas (description "modelo <conf>"). Também gera lista.csv e folhas de contato.

Executar:
  python -m scripts.utils.revisao_fp --pesos best.pt --dataset dataset_sinalizacao --saida revisao_fp
"""
import argparse
import json
import math
import shutil
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch
from shapely.geometry import Polygon
from ultralytics import YOLO

CORES = {"ftp-1": (222, 134, 46), "mac": (18, 156, 243), "pare": (60, 76, 231), "mae": (96, 174, 39), "mcc": (173, 68, 142)}


def forma(label, pts, descricao=""):
    (x0, y0), (x1, y1) = pts[0], pts[1]
    return {"label": label, "points": [[float(x), float(y)] for x, y in pts], "group_id": None,
            "description": descricao, "difficult": False, "shape_type": "rotation", "flags": {},
            "attributes": {}, "kie_linking": [], "direction": math.atan2(y1 - y0, x1 - x0) % math.pi}


def folha_contato(itens, destino: Path, lado=250, cols=6):
    if not itens:
        return
    celulas = []
    for img, formas, titulo in itens:
        img = img.copy()
        for f in formas:
            cor = (255, 255, 255) if not f["description"] else CORES.get(f["label"], (0, 255, 255))
            cv2.polylines(img, [np.array(f["points"], np.int32)], True, cor, 2 if f["description"] else 1, cv2.LINE_AA)
        img = cv2.resize(img, (lado, lado), interpolation=cv2.INTER_AREA)
        img = cv2.copyMakeBorder(img, 18, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        cv2.putText(img, titulo, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 0), 1, cv2.LINE_AA)
        celulas.append(img)
    celulas += [np.full_like(celulas[0], 255)] * (-len(celulas) % cols)
    linhas = [np.hstack(celulas[i:i + cols]) for i in range(0, len(celulas), cols)]
    cv2.imwrite(str(destino), np.vstack(linhas), [cv2.IMWRITE_JPEG_QUALITY, 88])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pesos", required=True)
    parser.add_argument("--dataset", type=Path, required=True, help="dataset com os JSON completos (todas as classes)")
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--conf-extra", type=float, default=0.5)
    parser.add_argument("--imgsz", type=int, default=512)
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()

    shutil.rmtree(args.saida, ignore_errors=True)
    model = YOLO(args.pesos)
    imgs = sorted((args.dataset / "images").rglob("*.tif"))
    linhas, contato = [], {}
    resultados = (r for i in range(0, len(imgs), 32) for r in model.predict(
        [str(p) for p in imgs[i:i + 32]], imgsz=args.imgsz, conf=args.conf, device=args.device, verbose=False))
    for r, tif in zip(resultados, imgs):
        if not len(r.obb):
            continue
        split = tif.relative_to(args.dataset / "images").parts[0]
        js = tif.with_suffix(".json")
        d = json.loads(js.read_text()) if js.exists() else {
            "version": "3.0.0", "flags": {}, "shapes": [], "imagePath": tif.name, "imageData": None,
            "imageHeight": r.orig_shape[0], "imageWidth": r.orig_shape[1]}
        anotadas = [Polygon(f["points"]).buffer(0) for f in d["shapes"] if len(f["points"]) >= 3]
        novas = []
        for pts, c, cf in zip(r.obb.xyxyxyxy.cpu().numpy(), r.obb.cls.cpu().numpy(), r.obb.conf.cpu().numpy()):
            if anotadas and (cf < args.conf_extra or any(Polygon(pts).buffer(0).intersects(a) for a in anotadas)):
                continue
            novas.append(forma(model.names[int(c)], pts, f"modelo {cf:.2f}"))
        if not novas:
            continue
        tipo = "extra" if anotadas else "negativo"
        folha = tif.stem.split("_ORTO")[0]
        destino = args.saida / folha / tif.name
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(tif, destino)
        d = d | {"shapes": d["shapes"] + novas, "imagePath": tif.name}
        destino.with_suffix(".json").write_text(json.dumps(d, indent=2, ensure_ascii=False))
        confs = [float(f["description"].split()[1]) for f in novas]
        linhas.append({"nome": tif.stem, "folha": folha, "split": split, "tipo": tipo, "deteccoes": len(novas),
                       "classes": " ".join(f["label"] for f in novas), "conf_max": max(confs)})
        contato.setdefault(tipo, []).append((r.orig_img, d["shapes"], f"{tif.stem} {split} {max(confs):.2f}"))
    df = pd.DataFrame(linhas).sort_values(["tipo", "conf_max"], ascending=[False, False])
    df.to_csv(args.saida / "lista.csv", index=False)
    for tipo, itens in contato.items():
        itens.sort(key=lambda t: -float(t[2].split()[-1]))
        for i in range(0, len(itens), 60):
            folha_contato(itens[i:i + 60], args.saida / f"contato_{tipo}_{i // 60 + 1}.jpg")
    print(df.groupby(["tipo", "split"]).size().to_string())


if __name__ == "__main__":
    main()
