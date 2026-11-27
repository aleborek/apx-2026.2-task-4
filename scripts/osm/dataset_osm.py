"""Gera tiles de faixas de pedestres a partir das travessias do OSM (Berriel et al., Estudo 3).

Positivos centrados nas travessias, negativos no meio das quadras, máscara de arruamento
como no DAN058 (quadras e calçadões em preto) e caixas OBB pré-anotadas pela geometria do
OSM. Tiles que tocam a validação do DAN058 são descartados.

Executar: python -m scripts.osm.dataset_osm --ortofotos ... --arruamento ... --folhas H10 H11
"""
import argparse
import random
import shutil
from pathlib import Path

import cv2
import geopandas as gpd
import numpy as np
import pyogrio
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box

from scripts.osm.localizar_tiles import GSD, ler_tfw
from scripts.transformacao.enriquecer_dataset import espelhar
from scripts.utils.dataset import DATASET_ORIGINAL, PROCESSADO, caminho_label, escrever_label, escrever_yaml

T = 256
COMPRIMENTO, PROFUNDIDADE = 8.0, 4.4  # m; mediana das faixas anotadas no DAN058 (7,3 × 4,4)
SEM_PINTURA = {"unmarked", "no", "informal"}
OSM = PROCESSADO / "osm"
# O .cpg das camadas do IPPUC diz UTF-8, mas o texto é Latin-1.
pyogrio.set_gdal_config_options({"SHAPE_ENCODING": "ISO-8859-1"})


def direcao(linha, p):
    s = linha.project(p)
    a, b = linha.interpolate(max(s - 1, 0)), linha.interpolate(min(s + 1, linha.length))
    return np.array([b.x - a.x, b.y - a.y])


def caixa(centro, d, comprimento):
    u = d / np.linalg.norm(d)
    a, b = u * comprimento / 2, np.array([-u[1], u[0]]) * PROFUNDIDADE / 2
    c = np.array(centro)
    return Polygon([c - a - b, c + a - b, c + a + b, c - a + b])


def caixas_osm(travessias, vias, eixo):
    linhas = []
    for osm_id, p in zip(travessias.osm_id, travessias.geometry):
        perto = vias[vias.distance(p) < 1.5]
        if len(perto) and perto.geometry.iloc[0].length <= 25:
            g = perto.geometry.iloc[0]
            m = g.interpolate(0.5, normalized=True)
            linhas.append((osm_id, "via", caixa((m.x, m.y), direcao(g, p), g.length)))
        else:
            rua = eixo.geometry.iloc[eixo.sindex.nearest(p)[1][0]]
            d = direcao(rua, p)
            linhas.append((osm_id, "eixo", caixa((p.x, p.y), np.array([-d[1], d[0]]), COMPRIMENTO)))
    return gpd.GeoDataFrame(linhas, columns=["osm_id", "fonte", "geometry"], crs=travessias.crs)


def mascarar(img, x0, y1, bloqueio):
    m = Image.new("L", (img.shape[1], img.shape[0]), 255)
    d = ImageDraw.Draw(m)
    for g in bloqueio.clip(box(x0, y1 - img.shape[0] * GSD, x0 + img.shape[1] * GSD, y1)).geometry:
        for parte in getattr(g, "geoms", [g]):
            if parte.geom_type == "Polygon":
                d.polygon([((x - x0) / GSD, (y1 - y) / GSD) for x, y in parte.exterior.coords], fill=0)
    return img * (np.array(m)[..., None] > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ortofotos", type=Path, required=True)
    parser.add_argument("--arruamento", type=Path, required=True)
    parser.add_argument("--folhas", nargs="+", default=["H10", "H11"], help="prefixos das folhas usadas")
    parser.add_argument("--negativos", type=float, default=0.5, help="negativos por positivo")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    rng = random.Random(args.seed)

    gpkg = OSM / "osm_curitiba.gpkg"
    trav = gpd.read_file(gpkg, layer="travessias")
    trav = trav[~trav.get("crossing").isin(SEM_PINTURA)]
    vias = gpd.read_file(gpkg, layer="travessias_vias")
    eixo = gpd.read_file(args.arruamento / "EIXO_RUA.shp")
    eixo = eixo[~eixo.STATUS.str.contains("IMPLANTADA", na=False)]
    bloqueio = gpd.read_file(args.arruamento / "ARRUAMENTO_QUADRAS.shp")
    bloqueio = gpd.pd.concat([bloqueio, gpd.read_file(args.arruamento / "CALCADAO.shp")])
    val = gpd.pd.concat([gpd.read_file(OSM / "tiles_dan058.gpkg", layer=c).query("split == 'val'")
                         for c in ("tiles", "tiles_pelo_nome")]).union_all()

    raiz = PROCESSADO / "crosswalk_osm"
    shutil.rmtree(raiz, ignore_errors=True)
    destino = raiz / "images" / "train"
    destino.mkdir(parents=True, exist_ok=True)
    espelhar(DATASET_ORIGINAL / "images" / "val", raiz / "images" / "val")
    todas_caixas, registros = [], []

    for tif in sorted(args.ortofotos.glob("*_ORTO.tif")):
        folha_nome = tif.stem.replace("_ORTO", "")
        if not folha_nome.startswith(tuple(args.folhas)):
            continue
        folha = cv2.imread(str(tif))
        x0, y0 = ler_tfw(tif)
        H, W = folha.shape[:2]
        area = box(x0, y0 - H * GSD, x0 + W * GSD, y0)
        cx = caixas_osm(trav[trav.within(area)], vias, eixo)
        bl = bloqueio[bloqueio.intersects(area)]
        todas_caixas.append(cx)

        centros = [("pos", p.centroid) for p in cx.geometry]
        meio = eixo[eixo.within(area) & (eixo.length > 60)].geometry.interpolate(0.5, normalized=True)
        meio = [p for p in meio if trav.distance(p).min() > 30] if len(trav) else list(meio)
        centros += [("neg", p) for p in rng.sample(meio, min(len(meio), round(args.negativos * len(cx))))]

        for tipo, p in centros:
            c = int(np.clip((p.x - x0) / GSD + rng.uniform(-64, 64) - T / 2, 0, W - T))
            l = int(np.clip((y0 - p.y) / GSD + rng.uniform(-64, 64) - T / 2, 0, H - T))
            tx0, ty1 = x0 + c * GSD, y0 - l * GSD
            pegada = box(tx0, ty1 - T * GSD, tx0 + T * GSD, ty1)
            if pegada.intersects(val):
                continue
            dentro = cx[cx.intersection(pegada).area > 0.3 * cx.area]
            if tipo == "neg" and len(dentro):
                continue
            img = mascarar(folha[l:l + T, c:c + T], tx0, ty1, bl)
            nome = f"osm_{folha_nome}_{c:05d}_{l:05d}"
            cv2.imwrite(str(destino / f"{nome}.png"), img)
            pts = np.array([[((x - tx0) / (T * GSD), (ty1 - y) / (T * GSD)) for x, y in g.exterior.coords[:4]]
                            for g in dentro.geometry]).reshape(-1, 4, 2)
            escrever_label(caminho_label(destino / f"{nome}.png"), np.zeros(len(pts), int), pts)
            registros.append({"tile": nome, "tipo": tipo, "folha": folha_nome, "caixas": len(pts),
                              "fontes": ",".join(dentro.fonte), "geometry": pegada})
        print(f"{folha_nome}: {len(cx)} travessias")

    reg = gpd.GeoDataFrame(registros, crs="EPSG:31982")
    reg.to_file(OSM / "dataset_osm.gpkg", layer="tiles", driver="GPKG")
    gpd.pd.concat(todas_caixas).to_file(OSM / "dataset_osm.gpkg", layer="caixas", driver="GPKG")
    escrever_yaml(raiz)
    print(reg.groupby("tipo").size().to_dict(), "| caixas por fonte:",
          gpd.pd.concat(todas_caixas).fonte.value_counts().to_dict())


if __name__ == "__main__":
    main()
