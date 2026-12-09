"""Refina as caixas do dataset OSM com um modelo já treinado (pré-anotação assistida).

O OSM indica onde há travessia; o modelo dá a geometria. Detecções com confiança >= --conf
viram rótulo (inclusive faixas que o OSM não tem); caixas do OSM sem detecção correspondente
são mantidas. As imagens são as mesmas do `crosswalk_osm`.

Executar: python -m scripts.osm.refinar_caixas --pesos runs/obb/ab_y26_enriq_adamw/weights/best.pt
"""
import argparse
import json
import shutil

import numpy as np
from shapely.geometry import Polygon
from ultralytics import YOLO

from scripts.osm.dataset_osm import OSM
from scripts.transformacao.enriquecer_dataset import espelhar
from scripts.utils.dataset import PROCESSADO, caminho_label, escrever_label, escrever_yaml, ler_label, listar_imagens


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pesos", required=True)
    parser.add_argument("--conf", type=float, default=0.5)
    args = parser.parse_args()

    origem, raiz = PROCESSADO / "crosswalk_osm", PROCESSADO / "crosswalk_osm_refinado"
    shutil.rmtree(raiz, ignore_errors=True)
    espelhar(origem / "images" / "train", raiz / "images" / "train")
    espelhar(origem / "images" / "val", raiz / "images" / "val")
    modelo = YOLO(args.pesos)
    n = {"osm": 0, "osm_confirmadas": 0, "extras_do_modelo": 0}

    for img in listar_imagens(raiz / "images" / "train"):
        osm = ler_label(caminho_label(img))[1]
        r = modelo.predict(str(img), conf=args.conf, imgsz=256, verbose=False)[0]
        det = r.obb.xyxyxyxyn.cpu().numpy().reshape(-1, 4, 2)
        poli = [Polygon(d) for d in det]
        sem_par = [o for o in osm if not any(Polygon(o).intersects(p) for p in poli)]
        n["osm"] += len(osm)
        n["osm_confirmadas"] += len(osm) - len(sem_par)
        n["extras_do_modelo"] += sum(not any(Polygon(o).intersects(p) for o in osm) for p in poli)
        pts = np.concatenate([det, np.array(sem_par).reshape(-1, 4, 2)])
        escrever_label(caminho_label(img), np.zeros(len(pts), int), pts)

    escrever_yaml(raiz)
    (OSM / "refinamento.json").write_text(json.dumps(n, indent=2))
    print(n)


if __name__ == "__main__":
    main()
