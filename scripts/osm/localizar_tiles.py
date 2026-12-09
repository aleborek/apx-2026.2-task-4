"""Localiza os tiles do DAN058 nas ortofotos por template matching e grava a posição
georreferenciada (EPSG:31982) de cada tile e de cada faixa anotada.

O nome dos tiles não é confiável para isso: nos positivos ele costuma guardar o centro,
nos negativos não bate, e a cor foi ajustada. Por isso a busca é feita na imagem, usando o
nome só como palpite inicial. Um tile é `confiavel` se a posição achada concorda com o nome
(positivos, até 300 px) ou se a correlação é >= 0,65 (negativos). A camada `tiles_pelo_nome`
guarda a posição indicada pelo nome, usada para excluir a validação de forma conservadora.

Executar: python -m scripts.osm.localizar_tiles --ortofotos /caminho/Ortofotos
"""
import argparse
import re
from pathlib import Path

import cv2
import geopandas as gpd
import numpy as np
from shapely.geometry import Polygon, box

from scripts.utils.dataset import DATASET_ORIGINAL, PROCESSADO, caminho_label, ler_label, listar_imagens

GSD, ESC = 0.08, 4


def ler_tfw(tif: Path) -> tuple[float, float]:
    v = [float(x) for x in tif.with_suffix(".tfw").read_text().split()]
    return v[4], v[5]


def refinar(folha, tile, m, c, l, raio):
    h, w = tile.shape[:2]
    c0 = int(np.clip(c - raio, 0, folha.shape[1] - w - 2 * raio))
    l0 = int(np.clip(l - raio, 0, folha.shape[0] - h - 2 * raio))
    r = cv2.matchTemplate(folha[l0:l0 + h + 2 * raio, c0:c0 + w + 2 * raio], tile, cv2.TM_CCOEFF_NORMED, mask=m)
    _, v, _, (dc, dl) = cv2.minMaxLoc(np.nan_to_num(r, nan=-1))
    return c0 + dc, l0 + dl, v


def casar(folha, reduzida, tile, palpite=None) -> tuple[int, int, float]:
    """Correlação com média subtraída, só nos pixels não mascarados. Tenta primeiro o palpite
    vindo do nome do tile; se falhar, busca na folha inteira reduzida e refina."""
    m = (tile.max(axis=2) > 0).astype(np.uint8)
    candidatos = [refinar(folha, tile, m, *palpite, 160)] if palpite else []
    if candidatos and candidatos[0][2] >= 0.8:
        return candidatos[0]
    peq = cv2.resize(tile, None, fx=1 / ESC, fy=1 / ESC, interpolation=cv2.INTER_AREA)
    mp = cv2.resize(m, (peq.shape[1], peq.shape[0]), interpolation=cv2.INTER_NEAREST)
    r = cv2.matchTemplate(reduzida, peq, cv2.TM_CCOEFF_NORMED, mask=mp)
    _, _, _, (c, l) = cv2.minMaxLoc(np.nan_to_num(r, nan=-1))
    candidatos.append(refinar(folha, tile, m, c * ESC, l * ESC, 16))
    return max(candidatos, key=lambda x: x[2])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ortofotos", type=Path, required=True)
    args = parser.parse_args()

    tifs = {t.stem.replace("_ORTO", ""): t for t in args.ortofotos.glob("*_ORTO.tif")}
    tiles, faixas, pelo_nome = [], [], []
    for nome_folha, tif in sorted(tifs.items()):
        imgs = [p for p in listar_imagens(DATASET_ORIGINAL / "images") if nome_folha + "_ORTO" in p.stem]
        if not imgs:
            continue
        folha = cv2.imread(str(tif))
        reduzida = cv2.resize(folha, None, fx=1 / ESC, fy=1 / ESC, interpolation=cv2.INTER_AREA)
        x0, y0 = ler_tfw(tif)
        for p in imgs:
            tile = cv2.imread(str(p))
            m = re.match(r"[\d.]+_(\d+)_(\d+)_", p.stem)
            palpite = m and (int(m[1]) - 128, int(m[2]) - 128)
            c, l, corr = casar(folha, reduzida, tile, palpite)
            h, w = tile.shape[:2]
            split = "val" if "/val/" in str(p) else "train"
            erro = np.hypot(c - palpite[0], l - palpite[1]) if palpite else None
            tiles.append({"tile": p.stem, "split": split, "folha": nome_folha, "col": c, "lin": l, "corr": corr,
                          "erro_nome_px": erro, "confiavel": erro <= 300 if palpite else corr >= 0.65,
                          "geometry": box(x0 + c * GSD, y0 - (l + h) * GSD, x0 + (c + w) * GSD, y0 - l * GSD)})
            if palpite:
                cn, ln = palpite
                pelo_nome.append({"tile": p.stem, "split": split,
                                  "geometry": box(x0 + cn * GSD, y0 - (ln + h) * GSD, x0 + (cn + w) * GSD, y0 - ln * GSD)})
            for pts in ler_label(caminho_label(p))[1]:
                xy = [(x0 + (c + u * w) * GSD, y0 - (l + v * h) * GSD) for u, v in pts]
                faixas.append({"tile": p.stem, "split": split, "folha": nome_folha, "geometry": Polygon(xy)})
        print(f"{nome_folha}: {len(imgs)} tiles")

    destino = PROCESSADO / "osm" / "tiles_dan058.gpkg"
    gt = gpd.GeoDataFrame(tiles, crs="EPSG:31982")
    gt.to_file(destino, layer="tiles", driver="GPKG")
    gpd.GeoDataFrame(faixas, crs="EPSG:31982").to_file(destino, layer="faixas", driver="GPKG")
    gpd.GeoDataFrame(pelo_nome, crs="EPSG:31982").to_file(destino, layer="tiles_pelo_nome", driver="GPKG")
    print(f"{len(gt)} tiles ({gt.confiavel.sum()} confiáveis), {len(faixas)} faixas -> {destino}")


if __name__ == "__main__":
    main()
