#!/usr/bin/env python3
"""
Tenta detectar sinalização horizontal (hoje: só a classe "crosswalk" /
faixa de pedestre) numa ortofoto grande, usando um modelo YOLO (OBB ou
detecção comum) já treinado - ver data/amostra_orto/runs/.

A ortofoto é maior que o modelo aceita de uma vez, então o script corta
em tiles do tamanho de treino (padrão 256px, com sobreposição) e roda o
modelo tile a tile - "sliding window". Detecções repetidas na área de
sobreposição de tiles vizinhos são fundidas por NMS (non-max suppression)
pelo POLÍGONO real (não a caixa envolvente - ver fundir_deteccoes_sobrepostas).
Depois, se a imagem for georreferenciada, um filtro descarta detecções
com tamanho físico implausível pra faixa de pedestre (ver filtrar_por_tamanho_real).

Uso:
    python detectar_faixas.py <entrada.tif> <pasta_saida> [opções]

IMPORTANTE (setembro/2026): testado no dataset amostra_orto/G21-SO_ORTO.tif,
o modelo treinado (data/amostra_orto/runs/obb/train7) deu bastante FALSO
POSITIVO nessa amostra (confundiu telhado, carro e vaga de estacionamento
com faixa de pedestre) - provável mudança de domínio entre o dataset de
treino original e esta amostra nova. Trate a saída como candidatos para
revisão humana, não como detecção confiável ainda.
"""

import argparse
import csv
import sys
from pathlib import Path

import cv2
import numpy as np

try:
    import rasterio
    RASTERIO_DISPONIVEL = True
except ImportError:
    RASTERIO_DISPONIVEL = False

try:
    import geopandas as gpd
    GEOPANDAS_DISPONIVEL = True
except ImportError:
    GEOPANDAS_DISPONIVEL = False

from ultralytics import YOLO

# ==========================================================================
# PARÂMETROS
# ==========================================================================
MODELO_PADRAO = str(
    Path(__file__).resolve().parents[2]
    / "data/amostra_orto/runs/obb/train7/weights/best.pt"
)
TILE_PADRAO = 256      # tem que bater com o imgsz usado no treino (ver args.yaml do run)
SOBREPOSICAO_PADRAO = 32  # px de overlap entre tiles vizinhos, pra não cortar faixa na borda
CONF_PADRAO = 0.25
IOU_NMS_PADRAO = 0.3   # limiar de IoU (caixa envolvente) pra considerar duas detecções "a mesma"
LOTE_PADRAO = 64       # quantos tiles mandar de uma vez pro modelo (GPU/MPS aproveita melhor em lote)
COBERTURA_VIARIA_MINIMA_PADRAO = 200.0  # metros de via (EIXO_RUA) dentro do tile, abaixo disso pula o tile
LARGURA_MIN_PADRAO = 3.0   # metros - lado curto do polígono abaixo disso é fragmento/blob, não faixa
LARGURA_MAX_PADRAO = 10.0  # metros - acima disso é provavelmente fusão errada de detecções


def carregar_imagem(caminho):
    """Carrega a ortofoto. Usa rasterio se for .tif (preserva CRS/transform,
    quando existirem - várias ortofotos deste projeto não têm nenhum)."""
    eh_tiff = caminho.lower().endswith((".tif", ".tiff"))
    if eh_tiff and RASTERIO_DISPONIVEL:
        with rasterio.open(caminho) as src:
            dados = src.read()
            meta_geo = {"crs": src.crs, "transform": src.transform}
        imagem = np.transpose(dados[:3], (1, 2, 0))
        bgr = cv2.cvtColor(imagem, cv2.COLOR_RGB2BGR) if imagem.dtype == np.uint8 else \
            cv2.cvtColor(cv2.normalize(imagem, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8), cv2.COLOR_RGB2BGR)
        return bgr, meta_geo

    bgr = cv2.imread(caminho, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"Não foi possível abrir a imagem: {caminho}")
    return bgr, None


def comprimento_via_no_tile(meta_geo, shape, caminho_vias):
    """
    Soma o comprimento (metros) de trechos do EIXO_RUA que caem dentro do
    tile. Serve pra decidir se vale a pena detectar: um tile pode ter
    91% da área classificada como "quadra" e mesmo assim não ter
    NENHUMA rua mapeada de verdade (visto em I24-SE - área de várzea/
    rural). "% de quadra" não discrimina isso; comprimento de via sim.
    Exige que a imagem esteja georreferenciada (meta_geo com CRS).
    """
    if not GEOPANDAS_DISPONIVEL:
        raise RuntimeError("Para usar --vias/--cobertura-minima instale: pip install geopandas")
    if meta_geo is None or meta_geo["crs"] is None:
        raise ValueError(
            "--vias exige imagem georreferenciada (CRS definido) - use "
            "georreferenciar_amostra.py primeiro se for um tile de data/amostra_orto."
        )

    altura, largura = shape
    transform = meta_geo["transform"]
    x0, y0 = transform * (0, 0)
    x1, y1 = transform * (largura, altura)
    minx, maxx = min(x0, x1), max(x0, x1)
    miny, maxy = min(y0, y1), max(y0, y1)

    try:
        vias = gpd.read_file(caminho_vias)
    except UnicodeDecodeError:
        vias = gpd.read_file(caminho_vias, encoding="latin1")
    vias = vias.to_crs(meta_geo["crs"])

    from shapely.geometry import box
    bbox = box(minx, miny, maxx, maxy)
    vias_local = vias[vias.intersects(bbox)]
    return sum(g.intersection(bbox).length for g in vias_local.geometry)


def gerar_grade_tiles(altura, largura, tile, sobreposicao):
    """Posições (y, x) de canto superior-esquerdo de cada tile, cobrindo a
    imagem toda (o último tile de cada linha/coluna é empurrado pra dentro
    da imagem em vez de estourar a borda)."""
    passo = tile - sobreposicao
    ys = sorted(set(list(range(0, max(altura - tile, 0) + 1, passo)) + [max(altura - tile, 0)]))
    xs = sorted(set(list(range(0, max(largura - tile, 0) + 1, passo)) + [max(largura - tile, 0)]))
    return [(y, x) for y in ys for x in xs]


def detectar_por_tiles(bgr, modelo, tile, sobreposicao, conf, lote, device):
    """Roda o modelo em toda a imagem via sliding window. Retorna lista de
    detecções em coordenadas GLOBAIS (da imagem inteira): cada item é
    (poligono_4_pontos_xy, confianca). Para modelo de detecção comum (não
    OBB), o polígono é só o retângulo do box."""
    altura, largura = bgr.shape[:2]
    posicoes = gerar_grade_tiles(altura, largura, tile, sobreposicao)

    deteccoes = []
    lote_imgs, lote_pos = [], []

    def processar_lote():
        if not lote_imgs:
            return
        resultados = modelo.predict(lote_imgs, imgsz=tile, conf=conf, verbose=False, device=device)
        for (y, x), r in zip(lote_pos, resultados):
            if getattr(r, "obb", None) is not None and len(r.obb):
                poligonos = r.obb.xyxyxyxy.cpu().numpy()
                confs = r.obb.conf.cpu().numpy()
                for poli, c in zip(poligonos, confs):
                    poli_global = poli + np.array([x, y])
                    deteccoes.append((poli_global, float(c)))
            elif getattr(r, "boxes", None) is not None and len(r.boxes):
                caixas = r.boxes.xyxy.cpu().numpy()
                confs = r.boxes.conf.cpu().numpy()
                for (x1, y1, x2, y2), c in zip(caixas, confs):
                    poli = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]]) + np.array([x, y])
                    deteccoes.append((poli, float(c)))
        lote_imgs.clear()
        lote_pos.clear()

    for (y, x) in posicoes:
        lote_imgs.append(bgr[y:y + tile, x:x + tile])
        lote_pos.append((y, x))
        if len(lote_imgs) >= lote:
            processar_lote()
    processar_lote()

    return deteccoes


def fundir_deteccoes_sobrepostas(deteccoes, limiar_iou):
    """
    NMS pelo POLÍGONO real de cada detecção (via shapely), não pela caixa
    envolvente axis-aligned. A versão antiga (caixa envolvente) tinha um
    bug prático: uma faixa rotacionada tem caixa envolvente bem maior que
    a forma real, então duas detecções da MESMA faixa em tiles vizinhos
    (que se sobrepõem por --sobreposicao) ficavam com IoU baixo *mesmo
    sendo o mesmo objeto* e não eram fundidas - resultado: várias
    anotações empilhadas na mesma faixa. Testado: um cluster de 7 caixas
    quase idênticas em cima da mesma faixa em H20-SE virou 1 depois dessa
    correção.
    """
    if not deteccoes:
        return []

    from shapely.geometry import Polygon
    from shapely.validation import make_valid

    def para_poligono(pts):
        poly = Polygon(pts)
        return poly if poly.is_valid else make_valid(poly)

    poligonos = [para_poligono(poli) for poli, _ in deteccoes]
    confs = np.array([conf for _, conf in deteccoes])

    ordem = list(confs.argsort()[::-1])
    mantidos = []
    while ordem:
        i = ordem.pop(0)
        mantidos.append(i)
        restantes = []
        for j in ordem:
            inter = poligonos[i].intersection(poligonos[j]).area
            uniao = poligonos[i].union(poligonos[j]).area
            iou = inter / uniao if uniao > 0 else 0.0
            if iou <= limiar_iou:
                restantes.append(j)
        ordem = restantes

    return [deteccoes[i] for i in mantidos]


def filtrar_por_tamanho_real(deteccoes, meta_geo, largura_min_m, largura_max_m):
    """
    Descarta detecções cujo lado mais curto do polígono (a "largura" da
    faixa cruzando a via), convertido pra metros usando o pixel real da
    imagem, está fora de uma faixa plausível. Investigando os tiles de
    amostra: faixas de pedestre confirmadas manualmente sempre tinham
    lado curto entre ~4,1 e 5,3m; fragmentos e blobs falsos (a "gravata"
    tracejada, manchas brancas genéricas) ficavam abaixo de ~3,2m. Só
    funciona com imagem georreferenciada (senão não sabemos o pixel em
    metros) - sem isso, não filtra nada.
    """
    if meta_geo is None or meta_geo["crs"] is None:
        return deteccoes

    transform = meta_geo["transform"]
    px_m = (abs(transform.a) + abs(transform.e)) / 2.0  # tamanho médio do pixel em metros

    mantidos = []
    for poli, conf in deteccoes:
        lados = [np.linalg.norm(poli[k] - poli[(k + 1) % 4]) for k in range(4)]
        lado_curto_m = min(lados) * px_m
        if largura_min_m <= lado_curto_m <= largura_max_m:
            mantidos.append((poli, conf))
    return mantidos


def desenhar_deteccoes(bgr, deteccoes):
    anotado = bgr.copy()
    for poli, conf in deteccoes:
        pts = poli.astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(anotado, [pts], isClosed=True, color=(0, 0, 255), thickness=3)
        x, y = poli[:, 0].min(), poli[:, 1].min()
        cv2.putText(anotado, f"{conf:.2f}", (int(x), max(0, int(y) - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    return anotado


def salvar_csv(deteccoes, caminho):
    with open(caminho, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["confianca", "x1", "y1", "x2", "y2", "x3", "y3", "x4", "y4"])
        for poli, conf in deteccoes:
            w.writerow([f"{conf:.4f}"] + [f"{v:.1f}" for v in poli.flatten()])


def main():
    parser = argparse.ArgumentParser(
        description="Tenta detectar sinalização horizontal (hoje: faixa de pedestre) "
                    "numa ortofoto grande via sliding window + YOLO."
    )
    parser.add_argument("entrada", help="Ortofoto de entrada (.tif ou imagem comum)")
    parser.add_argument("saida_dir", help="Pasta onde salvar a imagem anotada e o CSV de detecções")
    parser.add_argument("--modelo", default=MODELO_PADRAO,
                        help=f"Pesos YOLO (.pt), OBB ou detecção comum (padrão: {MODELO_PADRAO})")
    parser.add_argument("--tile", type=int, default=TILE_PADRAO,
                        help=f"Tamanho do tile em pixels, deve bater com o imgsz do treino (padrão: {TILE_PADRAO})")
    parser.add_argument("--sobreposicao", type=int, default=SOBREPOSICAO_PADRAO,
                        help=f"Sobreposição entre tiles vizinhos, em pixels (padrão: {SOBREPOSICAO_PADRAO})")
    parser.add_argument("--conf", type=float, default=CONF_PADRAO,
                        help=f"Confiança mínima por detecção (padrão: {CONF_PADRAO})")
    parser.add_argument("--iou-nms", type=float, default=IOU_NMS_PADRAO,
                        help=f"Limiar de IoU pra fundir detecções repetidas entre tiles (padrão: {IOU_NMS_PADRAO})")
    parser.add_argument("--lote", type=int, default=LOTE_PADRAO,
                        help=f"Quantos tiles processar por vez (padrão: {LOTE_PADRAO})")
    parser.add_argument("--device", default="mps",
                        help="Dispositivo do torch: mps (GPU Apple Silicon), cuda, ou cpu (padrão: mps)")
    parser.add_argument("--vias", metavar="ARQUIVO", default=None,
                        help="EIXO_RUA (shp/gpkg) - se passado, checa o comprimento de via real dentro do "
                             "tile antes de detectar (--cobertura-minima) e pula se não tiver malha viária "
                             "de verdade. Exige imagem georreferenciada (ver georreferenciar_amostra.py).")
    parser.add_argument("--cobertura-minima", type=float, default=COBERTURA_VIARIA_MINIMA_PADRAO,
                        help=f"Metros de via mínimos dentro do tile pra não pular, só com --vias "
                             f"(padrão: {COBERTURA_VIARIA_MINIMA_PADRAO})")
    parser.add_argument("--forcar", action="store_true",
                        help="Detecta mesmo se a checagem de --vias indicar pouca/nenhuma malha viária")
    parser.add_argument("--largura-min", type=float, default=LARGURA_MIN_PADRAO,
                        help=f"Descarta detecção com lado curto menor que isto, em metros - só com imagem "
                             f"georreferenciada (padrão: {LARGURA_MIN_PADRAO})")
    parser.add_argument("--largura-max", type=float, default=LARGURA_MAX_PADRAO,
                        help=f"Descarta detecção com lado curto maior que isto, em metros (padrão: {LARGURA_MAX_PADRAO})")
    parser.add_argument("--sem-filtro-tamanho", action="store_true",
                        help="Desativa o filtro de tamanho físico plausível (--largura-min/--largura-max)")

    args = parser.parse_args()
    try:
        bgr, meta_geo = carregar_imagem(args.entrada)
        print(f"Imagem: {bgr.shape[1]}x{bgr.shape[0]}px" + (" (sem CRS)" if meta_geo and meta_geo["crs"] is None else ""))

        if args.vias:
            via_m = comprimento_via_no_tile(meta_geo, bgr.shape[:2], args.vias)
            print(f"Malha viária (EIXO_RUA) dentro do tile: {via_m:.0f}m")
            if via_m < args.cobertura_minima and not args.forcar:
                print(
                    f"Pulado: {via_m:.0f}m de via é menos que o mínimo de "
                    f"{args.cobertura_minima:.0f}m - provavelmente área rural/sem malha viária "
                    "urbana de verdade (use --forcar pra detectar mesmo assim).",
                    file=sys.stderr,
                )
                return

        modelo = YOLO(args.modelo)
        print(f"Modelo: {args.modelo} (classes: {modelo.names})")

        cru = detectar_por_tiles(bgr, modelo, args.tile, args.sobreposicao, args.conf, args.lote, args.device)
        print(f"Detecções cruas (antes de fundir sobreposição entre tiles): {len(cru)}")

        finais = fundir_deteccoes_sobrepostas(cru, args.iou_nms)
        print(f"Detecções após fundir sobreposição entre tiles: {len(finais)}")

        if not args.sem_filtro_tamanho:
            antes = len(finais)
            finais = filtrar_por_tamanho_real(finais, meta_geo, args.largura_min, args.largura_max)
            descartadas = antes - len(finais)
            if descartadas:
                print(f"  ({descartadas} descartadas por tamanho fora de {args.largura_min:.1f}-{args.largura_max:.1f}m - fragmento/blob provável)")

        finais.sort(key=lambda d: -d[1])
        print(f"Detecções finais: {len(finais)}")

        saida_dir = Path(args.saida_dir)
        saida_dir.mkdir(parents=True, exist_ok=True)
        base = Path(args.entrada).stem

        salvar_csv(finais, saida_dir / f"{base}_deteccoes.csv")
        print(f"CSV salvo em: {saida_dir / f'{base}_deteccoes.csv'}")

        anotado = desenhar_deteccoes(bgr, finais)
        cv2.imwrite(str(saida_dir / f"{base}_anotado.tif"), anotado)
        print(f"Imagem anotada salva em: {saida_dir / f'{base}_anotado.tif'}")

    except Exception as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
