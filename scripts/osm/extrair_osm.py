"""Baixa do OpenStreetMap (Overpass) as tags de interesse em Curitiba e grava um
GeoPackage em EPSG:31982, com uma camada por tipo.

Executar: python -m scripts.osm.extrair_osm
"""
import json
import time

import geopandas as gpd
import requests
from shapely.geometry import LineString, Point, Polygon

from scripts.utils.dataset import PROCESSADO, RAIZ

SERVIDORES = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
AREA = 'area["name"="Curitiba"]["admin_level"="8"]["boundary"="administrative"]->.a;'
CAMADAS = {
    "travessias": 'node["highway"="crossing"](area.a);',
    "travessias_vias": 'way["footway"="crossing"](area.a);',
    "pare": 'node["highway"~"^(stop|give_way)$"](area.a);',
    "semaforos": 'node["highway"="traffic_signals"](area.a);',
    "redutores": 'node["traffic_calming"](area.a);',
    "ciclovias": 'way["highway"="cycleway"](area.a); way["cycleway"~"lane|track"](area.a);'
                 'way["cycleway:left"~"lane|track"](area.a); way["cycleway:right"~"lane|track"](area.a);'
                 'way["cycleway:both"~"lane|track"](area.a);',
    "estacionamentos": 'way["amenity"~"^(parking|parking_space)$"](area.a);',
}
CRS = "EPSG:31982"


def geometria(el):
    if el["type"] == "node":
        return Point(el["lon"], el["lat"])
    pts = [(p["lon"], p["lat"]) for p in el["geometry"]]
    fechado = len(pts) > 3 and pts[0] == pts[-1]
    return Polygon(pts) if fechado and "amenity" in el.get("tags", {}) else LineString(pts)


def baixar(consulta: str) -> list[dict]:
    q = f"[out:json][timeout:300];{AREA}({consulta});out geom;"
    for tentativa in range(6):
        r = requests.post(SERVIDORES[tentativa % 2], data={"data": q},
                          headers={"User-Agent": "apx-task4-ippuc"}, timeout=360)
        if r.ok:
            return r.json()["elements"]
        time.sleep(30)
    r.raise_for_status()


def main():
    bruto = RAIZ / "data" / "raw" / "osm"
    bruto.mkdir(parents=True, exist_ok=True)
    destino = PROCESSADO / "osm" / "osm_curitiba.gpkg"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.unlink(missing_ok=True)

    for nome, consulta in CAMADAS.items():
        elementos = baixar(consulta)
        (bruto / f"{nome}.json").write_text(json.dumps(elementos))
        gdf = gpd.GeoDataFrame(
            [{"osm_id": f'{e["type"][0]}{e["id"]}', **e.get("tags", {})} for e in elementos],
            geometry=[geometria(e) for e in elementos], crs="EPSG:4326",
        ).drop_duplicates("osm_id").to_crs(CRS)
        gdf.to_file(destino, layer=nome, driver="GPKG")
        print(f"{nome:16s} {len(gdf):5d}")
    print(f"-> {destino}")


if __name__ == "__main__":
    main()
