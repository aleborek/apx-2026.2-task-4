#!/usr/bin/env python3
"""
Georreferencia os tiles de ortofoto de data/amostra_orto/ (e qualquer
outro no mesmo padrão de nome) usando a grade-índice ARTICULACAO do
IPPUC (data/raw/articulacao_grade/ARTICULACAO.shp).

Por que isso existe: os arquivos `{CELULA}_ORTO.tif` (ex.: G21-SO_ORTO.tif)
não têm CRS nem .tfw - nenhum georreferenciamento. Mas o NOME do arquivo
já é a chave: a coluna CD_ARTIC da grade ARTICULACAO usa exatamente esse
mesmo código (`G21-SO`, `H20-SE`, ...) e dá os limites reais (SIRGAS 2000)
de cada célula. Bastou casar o nome do arquivo com a grade pra recuperar
o georreferenciamento perdido - não precisou de nenhuma pista externa.

Confirmado visualmente: sobrepondo EIXO_RUA nos tiles com o transform
calculado aqui, as ruas do vetor caem exatamente em cima do asfalto da
foto (ver scripts/detect/README.md).

Uso:
    python georreferenciar_amostra.py <entrada.tif> <saida.tif>
    python georreferenciar_amostra.py --tudo data/amostra_orto data/amostra_orto/georreferenciado
"""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.transform import from_origin

GRADE_PADRAO = str(
    Path(__file__).resolve().parents[2] / "data/raw/articulacao_grade/ARTICULACAO.shp"
)
CRS_GRADE = "EPSG:31982"  # SIRGAS 2000 / UTM 22S - CRS da ARTICULACAO e do base_arruamento


def extrair_codigo_celula(caminho):
    """'G21-SO_ORTO.tif' -> 'G21-SO'. Ajuste aqui se algum dia o padrão de nome mudar."""
    nome = Path(caminho).stem
    return nome[:-5] if nome.upper().endswith("_ORTO") else nome


def georreferenciar(caminho_entrada, caminho_saida, grade):
    codigo = extrair_codigo_celula(caminho_entrada)
    linha = grade[grade["CD_ARTIC"] == codigo]
    if linha.empty:
        raise ValueError(
            f"Célula '{codigo}' (extraída de '{Path(caminho_entrada).name}') não encontrada "
            f"na grade ARTICULACAO. Códigos existem no formato LETRA+NÚMERO-QUADRANTE (ex.: G21-SO)."
        )

    minx, miny, maxx, maxy = linha.iloc[0].geometry.bounds

    bgr = cv2.imread(caminho_entrada, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"Não foi possível abrir a imagem: {caminho_entrada}")
    altura, largura = bgr.shape[:2]

    # pixel size a partir dos limites reais da célula / tamanho real da
    # imagem, em vez de assumir um GSD fixo - cobre qualquer variação de
    # resolução entre tiles
    px_x = (maxx - minx) / largura
    px_y = (maxy - miny) / altura
    transform = from_origin(minx, maxy, px_x, px_y)

    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    dados = np.transpose(rgb, (2, 0, 1))
    perfil = {
        "driver": "GTiff",
        "height": altura,
        "width": largura,
        "count": 3,
        "dtype": dados.dtype,
        "crs": CRS_GRADE,
        "transform": transform,
    }
    with rasterio.open(caminho_saida, "w", **perfil) as dst:
        dst.write(dados)

    return codigo, (minx, miny, maxx, maxy), (px_x, px_y)


def main():
    parser = argparse.ArgumentParser(
        description="Georreferencia tiles de ortofoto usando a grade ARTICULACAO do IPPUC."
    )
    parser.add_argument("entrada", help="Ortofoto de entrada (.tif sem CRS) OU, com --tudo, uma pasta")
    parser.add_argument("saida", help="Caminho de saída (.tif) OU, com --tudo, uma pasta")
    parser.add_argument("--tudo", action="store_true",
                        help="Trata entrada/saida como pastas e georreferencia todos os *_ORTO.tif da entrada")
    parser.add_argument("--grade", default=GRADE_PADRAO,
                        help=f"Shapefile da grade-índice (padrão: {GRADE_PADRAO})")

    args = parser.parse_args()
    try:
        grade = gpd.read_file(args.grade)

        if args.tudo:
            pasta_saida = Path(args.saida)
            pasta_saida.mkdir(parents=True, exist_ok=True)
            tifs = sorted(Path(args.entrada).glob("*_ORTO.tif"))
            if not tifs:
                raise ValueError(f"Nenhum *_ORTO.tif encontrado em {args.entrada}")
            for tif in tifs:
                destino = pasta_saida / tif.name
                codigo, bounds, px = georreferenciar(str(tif), str(destino), grade)
                print(f"{tif.name}: célula {codigo}, bounds={bounds}, pixel={px[0]:.4f}x{px[1]:.4f}m -> {destino}")
        else:
            codigo, bounds, px = georreferenciar(args.entrada, args.saida, grade)
            print(f"Célula: {codigo}")
            print(f"Bounds (SIRGAS 2000): {bounds}")
            print(f"Pixel: {px[0]:.4f} x {px[1]:.4f} m")
            print(f"Salvo em: {args.saida}")

    except Exception as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
