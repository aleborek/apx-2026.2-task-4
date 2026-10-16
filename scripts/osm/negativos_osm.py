"""Gera só tiles negativos a partir das travessias do OSM (estratégia do Berriel et al., Estudo 3).

Sobre cada trecho do EIXO_RUA com travessia conhecida, os candidatos são o ponto médio entre
duas travessias consecutivas e os pontos a --raio metros de cada travessia. Um candidato fica
se estiver a pelo menos --raio de qualquer faixa conhecida (todas as travessias e vias do OSM
e as faixas anotadas no DAN058). Como o OSM tem só parte das faixas, com --pesos o modelo
descarta os tiles onde detecta faixa (possíveis falsos negativos), que vão para `descartados/`.

Executar: python -m scripts.osm.negativos_osm --ortofotos ... --arruamento ... --pesos best.pt
"""
import argparse
import random
import shutil
from pathlib import Path

import cv2
import geopandas as gpd
import numpy as np
from shapely.geometry import box

from scripts.osm.dataset_osm import OSM, SEM_PINTURA, T, mascarar
from scripts.osm.localizar_tiles import GSD, ler_tfw
from scripts.transformacao.enriquecer_dataset import espelhar
from scripts.utils.dataset import DATASET_ORIGINAL, PROCESSADO, caminho_label, escrever_label, escrever_yaml


def candidatos(trav, eixo, raio):
    """Pontos médios entre travessias consecutivas do mesmo trecho e pontos a `raio` de cada uma."""
    if trav.empty:
        return []
    i_trav, i_eixo = eixo.sindex.nearest(trav.geometry, return_all=False)
    pontos = []
    for i, grupo in gpd.pd.Series(trav.geometry.values[i_trav]).groupby(i_eixo):
        linha = eixo.geometry.iloc[i]
        s = sorted(linha.project(p) for p in grupo)
        dist = [(a + b) / 2 for a, b in zip(s, s[1:]) if b - a >= 2 * raio]
        dist += [x for v in s for x in (v - raio, v + raio) if 0 <= x <= linha.length]
        pontos += [linha.interpolate(x) for x in dist]
    return pontos


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ortofotos", type=Path, required=True)
    parser.add_argument("--arruamento", type=Path, required=True)
    parser.add_argument("--folhas", nargs="+", default=["H10", "H11"])
    parser.add_argument("--raio", type=float, default=30.0, help="m até a faixa conhecida mais próxima")
    parser.add_argument("--pesos", help="modelo que descarta tiles com faixa detectada")
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--nome", default="crosswalk_osm_neg")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    modelo = None
    if args.pesos:
        from ultralytics import YOLO
        modelo = YOLO(args.pesos)

    gpkg = OSM / "osm_curitiba.gpkg"
    trav = gpd.read_file(gpkg, layer="travessias")
    dan = gpd.read_file(OSM / "tiles_dan058.gpkg", layer="faixas")
    conhecidas = gpd.pd.concat([trav.geometry, gpd.read_file(gpkg, layer="travessias_vias").geometry, dan.geometry])
    trav = trav[~trav.get("crossing").isin(SEM_PINTURA)]
    eixo = gpd.read_file(args.arruamento / "EIXO_RUA.shp")
    eixo = eixo[~eixo.STATUS.str.contains("IMPLANTADA", na=False)].reset_index(drop=True)
    bloqueio = gpd.read_file(args.arruamento / "ARRUAMENTO_QUADRAS.shp")
    bloqueio = gpd.pd.concat([bloqueio, gpd.read_file(args.arruamento / "CALCADAO.shp")])
    val = gpd.pd.concat([gpd.read_file(OSM / "tiles_dan058.gpkg", layer=c).query("split == 'val'")
                         for c in ("tiles", "tiles_pelo_nome")]).union_all()

    raiz = PROCESSADO / args.nome
    shutil.rmtree(raiz, ignore_errors=True)
    destino, descartados = raiz / "images" / "train", raiz / "descartados"
    destino.mkdir(parents=True)
    descartados.mkdir()
    espelhar(DATASET_ORIGINAL / "images" / "val", raiz / "images" / "val")
    registros = []

    for tif in sorted(args.ortofotos.glob("*_ORTO.tif")):
        folha_nome = tif.stem.replace("_ORTO", "")
        if not folha_nome.startswith(tuple(args.folhas)):
            continue
        folha = cv2.imread(str(tif))
        x0, y0 = ler_tfw(tif)
        H, W = folha.shape[:2]
        area = box(x0, y0 - H * GSD, x0 + W * GSD, y0)
        perto = conhecidas[conhecidas.intersects(area.buffer(2 * args.raio))]
        pts = [p for p in candidatos(trav[trav.within(area)], eixo, args.raio)
               if p.within(area) and perto.distance(p).min() >= 0.95 * args.raio]
        rng.shuffle(pts)
        mantidos = []
        for p in pts:
            if all(p.distance(q) > 15 for q in mantidos):
                mantidos.append(p)

        for p in mantidos:
            c = int(np.clip((p.x - x0) / GSD + rng.uniform(-64, 64) - T / 2, 0, W - T))
            l = int(np.clip((y0 - p.y) / GSD + rng.uniform(-64, 64) - T / 2, 0, H - T))
            tx0, ty1 = x0 + c * GSD, y0 - l * GSD
            pegada = box(tx0, ty1 - T * GSD, tx0 + T * GSD, ty1)
            if pegada.intersects(val) or perto.distance(pegada).min() < 3:
                continue
            img = mascarar(folha[l:l + T, c:c + T], tx0, ty1, bloqueio[bloqueio.intersects(pegada)])
            conf = 0.0
            if modelo:
                r = modelo.predict(img, conf=args.conf, imgsz=T, verbose=False)[0]
                conf = float(r.obb.conf.max()) if len(r.obb) else 0.0
            nome = f"osmneg_{folha_nome}_{c:05d}_{l:05d}.png"
            pasta = descartados if conf else destino
            cv2.imwrite(str(pasta / nome), img)
            if pasta is destino:
                escrever_label(caminho_label(destino / nome), np.zeros(0, int), np.zeros((0, 4, 2)))
            registros.append({"tile": nome, "folha": folha_nome, "conf": conf, "descartado": bool(conf),
                              "geometry": pegada})
        print(f"{folha_nome}: {len(mantidos)} candidatos")

    reg = gpd.GeoDataFrame(registros, crs="EPSG:31982")
    reg.to_file(OSM / f"{args.nome}.gpkg", layer="tiles", driver="GPKG")
    escrever_yaml(raiz)
    print(f"{len(reg)} tiles, {int(reg.descartado.sum())} descartados pelo modelo")


if __name__ == "__main__":
    main()
