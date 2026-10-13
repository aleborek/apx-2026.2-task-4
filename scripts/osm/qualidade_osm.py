"""Relatório de qualidade do OSM: cobertura das tags, alinhamento com o EIXO_RUA e com as
faixas anotadas no DAN058, e taxa de erro do rótulo automático contra essas anotações.

As anotações do DAN058 só valem como verdade dentro da área dos tiles anotados (e localizados
com confiança, ver localizar_tiles.py), então as taxas de erro são medidas apenas ali.

Executar: python -m scripts.osm.qualidade_osm --ortofotos ... --arruamento ...
"""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import box

from scripts.osm.dataset_osm import OSM, SEM_PINTURA
from scripts.osm.localizar_tiles import GSD, ler_tfw
from scripts.utils.dataset import RELATORIOS

RAIO = 5.0  # m; travessia do OSM a até 5 m de uma faixa anotada conta como a mesma faixa


def pct(v, q=(50, 90)):
    return [round(float(x), 2) for x in np.percentile(v, q)] if len(v) else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ortofotos", type=Path, required=True)
    parser.add_argument("--arruamento", type=Path, required=True)
    args = parser.parse_args()

    gpkg = OSM / "osm_curitiba.gpkg"
    folhas = []
    for tif in args.ortofotos.glob("*_ORTO.tif"):
        x0, y0 = ler_tfw(tif)
        folhas.append(box(x0, y0 - 7500 * GSD, x0 + 10000 * GSD, y0))
    area = gpd.GeoSeries(folhas, crs="EPSG:31982").union_all()

    camadas = gpd.list_layers(gpkg).name
    cobertura = {c: {"curitiba": len(g := gpd.read_file(gpkg, layer=c)), "folhas": int(g.intersects(area).sum())}
                 for c in camadas}
    trav = gpd.read_file(gpkg, layer="travessias")
    vias = gpd.read_file(gpkg, layer="travessias_vias")
    tags = trav.get("crossing").fillna("(sem tag)").value_counts().to_dict()
    com_via = float((trav.geometry.apply(lambda p: vias.distance(p).min()) < 1.5).mean())

    eixo = gpd.read_file(args.arruamento / "EIXO_RUA.shp")
    t_area = trav[trav.within(area)]
    dist_eixo = t_area.geometry.apply(lambda p: eixo.distance(p).min())

    tiles = gpd.read_file(OSM / "tiles_dan058.gpkg", layer="tiles").query("confiavel")
    anotado = tiles.union_all()
    faixas = gpd.read_file(OSM / "tiles_dan058.gpkg", layer="faixas")
    faixas = faixas[faixas.tile.isin(tiles.tile)]
    faixas = gpd.GeoDataFrame(geometry=gpd.GeoSeries([faixas.union_all()]).explode(), crs=faixas.crs)
    todas_pintadas = t_area[~t_area.get("crossing").isin(SEM_PINTURA)]
    pintadas = todas_pintadas[todas_pintadas.within(anotado)]

    d = pintadas.geometry.apply(lambda p: faixas.distance(p).min())
    acertos = pintadas[d <= RAIO]
    faixas_area = faixas[faixas.centroid.within(anotado)]
    achadas = faixas_area.geometry.apply(lambda f: todas_pintadas.distance(f).min() <= RAIO)
    desloc = np.array([(f.centroid.x - p.x, f.centroid.y - p.y) for p in acertos.geometry
                       for f in [faixas.geometry.iloc[faixas.distance(p).argmin()]]])

    caixas = gpd.read_file(OSM / "dataset_osm.gpkg", layer="caixas")
    iou = []
    for fonte, g in caixas.groupby("fonte"):
        par = [(c, faixas.geometry.iloc[faixas.distance(c.centroid).argmin()]) for c in g.geometry]
        valores = [c.intersection(f).area / c.union(f).area for c, f in par if c.intersects(anotado) and f.distance(c) < RAIO]
        iou.append((fonte, valores))

    relatorio = {
        "cobertura_por_camada": cobertura,
        "travessias_por_tag_crossing": tags,
        "travessias_com_via_footway_crossing": round(com_via, 3),
        "alinhamento": {
            "dist_travessia_eixo_rua_m_p50_p90": pct(dist_eixo),
            "dist_travessia_faixa_anotada_m_p50_p90": pct(d),
            "deslocamento_medio_faixa_menos_osm_m": desloc.mean(axis=0).round(2).tolist() if len(desloc) else None,
        },
        "erro_vs_dan058": {
            "travessias_osm_na_area_anotada": len(pintadas),
            "precisao_osm (travessia com faixa a <= 5 m)": round(len(acertos) / max(len(pintadas), 1), 3),
            "faixas_anotadas_na_area": len(faixas_area),
            "recall_osm (faixa com travessia a <= 5 m)": round(float(achadas.mean()), 3) if len(achadas) else None,
            "iou_caixa_osm_x_anotada": {f: {"n": len(v), "p50": pct(v, (50,)), ">=0,5": round(float(np.mean(np.array(v) >= 0.5)), 3)}
                                        for f, v in iou if v},
        },
    }
    RELATORIOS.mkdir(parents=True, exist_ok=True)
    (RELATORIOS / "qualidade_osm.json").write_text(json.dumps(relatorio, indent=2, ensure_ascii=False))
    print(json.dumps(relatorio, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
