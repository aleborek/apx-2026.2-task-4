#!/usr/bin/env python3


import argparse
import sys

import cv2
import numpy as np

# rasterio é opcional: só é necessário para ler/escrever GeoTIFF com georreferenciamento
try:
    import rasterio
    RASTERIO_DISPONIVEL = True
except ImportError:
    RASTERIO_DISPONIVEL = False

# geopandas é opcional: só é necessário para a máscara de rua vinda da base viária (--vias)
try:
    import geopandas as gpd
    from rasterio.features import rasterize
    GEOPANDAS_DISPONIVEL = True
except ImportError:
    GEOPANDAS_DISPONIVEL = False


# ==========================================================================
# PARÂMETROS - ajuste aqui se quiser mudar o comportamento padrão
# ==========================================================================
# --- detecção e reacendimento de sombra ---
SOMBRA_LIMIAR_BRILHO = 0.45   # abaixo deste brilho (L normalizado 0-1) começa a contar como sombra
SOMBRA_LIMIAR_SATURACAO = 0.55  # sombra costuma ter baixa saturação; acima disto não é sombra
SOMBRA_GANHO_MAX = 3.0        # teto do quanto a sombra pode ser clareada (evita estourar/ruído)
SOMBRA_SUAVIZACAO = 40        # quanto maior, mais suave a transição da borda da sombra (fração do lado menor)
# --- realce local após reacender ---
CLAHE_CLIP_LIMIT = 1.5        # CLAHE suave no canal L (a v1 usava 2.0 + alongamento; aqui é só um passo leve)
CLAHE_TILE_GRID = (8, 8)
# --- ruído e nitidez ---
BILATERAL_D = 9
BILATERAL_SIGMA_COLOR = 60
BILATERAL_SIGMA_SPACE = 60
UNSHARP_SIGMA = 1.2
UNSHARP_FORCA = 0.6          # nitidez mais branda que a v1 (era 1.5), para não "ringar" bordas de sombra
# --- realce por cor da sinalização (--cores) ---
LARGURA_VIA_M = 16.0         # largura-padrão do buffer (metros), usada quando a via não bate
                              # com nenhuma classe de LARGURA_POR_TIPO abaixo (ou com --largura-via)
# O EIXO_RUA do IPPUC tem uma coluna SVIARIO com a classe funcional de cada
# trecho (rodovia, via estrutural, coletora, rua local...). Uma largura
# fixa pra tudo sobra em rua estreita e falta em avenida - aqui cada classe
# tem sua própria largura de buffer. São ESTIMATIVAS (não é medição de
# meio-fio) - ajuste os números se notar sobra/falta sistemática numa
# classe específica.
LARGURA_POR_TIPO = {
    "RODOVIA FEDERAL DUPLICADA": 30.0,
    "RODOVIA ESTADUAL DUPLICADA": 30.0,
    "RODOVIA FEDERAL SIMPLES": 20.0,
    "RODOVIA ESTADUAL SIMPLES": 20.0,
    "CENTRAL": 14.0,           # pista central do sistema trinário
    "PRIORITÁRIA": 12.0,       # canaleta/via prioritária do trinário
    "SETORIAL 1": 20.0,
    "SETORIAL 2": 16.0,
    "COLETORA 1": 16.0,
    "COLETORA 2": 14.0,
    "EXTERNA": 14.0,
    "OUTRAS VIAS": 12.0,
    "NORMAL": 10.0,            # rua local
}
COLUNA_TIPO_VIA = "SVIARIO"  # nome da coluna de classe funcional no EIXO_RUA
BRANCO_TETO = 235           # teto de brilho do branco realçado (nunca vai a 255 -> não estoura)
# --- CRS ---
# Muitos .tif de ortofoto (ex.: exportações antigas do ERDAS Imagine) vêm só
# com um .tfw (world file) ao lado, sem CRS embutido no próprio arquivo. O
# rasterio lê o .tfw automaticamente e recupera o transform (escala/origem),
# mas o CRS (qual projeção esse transform usa) continua None - precisa vir
# de fora, com --crs.
CRS_SUGERIDO_IPPUC = "EPSG:31982"   # SIRGAS 2000 / UTM 22S - padrão atual, testar primeiro
CRS_SAD69_ANTIGO = "EPSG:29192"     # SAD69 / UTM 22S - testar se o SIRGAS não alinhar


def carregar_imagem(caminho_entrada):
    """Carrega a ortofoto preservando georreferenciamento quando aplicável."""
    eh_tiff = caminho_entrada.lower().endswith((".tif", ".tiff"))

    if eh_tiff and RASTERIO_DISPONIVEL:
        with rasterio.open(caminho_entrada) as src:
            dados = src.read()  # (bandas, H, W)
            crs = src.crs
            transform = src.transform

        imagem = np.transpose(dados, (1, 2, 0))  # -> (H, W, bandas)
        if imagem.shape[2] >= 3:
            imagem = imagem[:, :, :3]
        else:
            # cv2.cvtColor(..., COLOR_GRAY2RGB) exige exatamente 1 canal -
            # com 2 bandas (ex.: pancromático + alfa) usa só a 1a e descarta
            # o resto, em vez de estourar um erro do OpenCV.
            imagem = cv2.cvtColor(imagem[:, :, 0], cv2.COLOR_GRAY2RGB)

        if imagem.dtype != np.uint8:
            imagem = cv2.normalize(imagem, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

        imagem_bgr = cv2.cvtColor(imagem, cv2.COLOR_RGB2BGR)
        return imagem_bgr, {"crs": crs, "transform": transform}

    if eh_tiff and not RASTERIO_DISPONIVEL:
        print(
            "Aviso: rasterio não está instalado. Lendo o GeoTIFF como imagem "
            "comum (georreferenciamento NÃO será preservado na saída).",
            file=sys.stderr,
        )

    imagem_bgr = cv2.imread(caminho_entrada, cv2.IMREAD_COLOR)
    if imagem_bgr is None:
        raise ValueError(f"Não foi possível abrir a imagem: {caminho_entrada}")
    return imagem_bgr, None


def mascara_sombra(bgr, limiar_brilho, limiar_saturacao, suavizacao):
    """
    Detecta sombra de forma suave: regiões escuras (baixo L) E de baixa
    saturação (sombra "cinza", não uma superfície colorida escura). Retorna
    uma máscara float 0-1 com bordas suavizadas, para o reacendimento ser
    gradual e não criar degraus visíveis no limite da sombra.
    """
    L = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)[:, :, 0].astype(np.float32) / 255.0
    S = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)[:, :, 1].astype(np.float32) / 255.0

    baixo_brilho = np.clip((limiar_brilho - L) / limiar_brilho, 0, 1)
    baixa_saturacao = np.clip((limiar_saturacao - S) / limiar_saturacao, 0, 1)
    mask = baixo_brilho * baixa_saturacao

    sigma = max(7.0, min(bgr.shape[:2]) / suavizacao / 3.0)
    mask = cv2.GaussianBlur(mask, (0, 0), sigma)
    m = mask.max()
    if m > 1e-6:
        mask = np.clip(mask / m, 0, 1)
    return mask


def referencia_asfalto_ao_sol(L, mask_sombra, road_mask, sigma):
    """
    Estima, PARA CADA PIXEL, o brilho esperado do asfalto ao sol na
    vizinhança (não um único número pra imagem toda). Faz isso só com
    pixels de rua ao sol (road_mask, quando disponível) - amostrar telhado/
    vegetação junto contaminaria a referência, porque essas superfícies
    não têm a mesma relação de brilho sol/sombra que o asfalto.
    Técnica: "normalized convolution" - borra os valores dos pixels de
    referência e a MÁSCARA de onde eles existem, e divide um pelo outro;
    isso interpola a referência através dos buracos (trechos sem rua ao
    sol por perto) sem precisar de heurística extra.
    """
    ao_sol = mask_sombra < 0.15
    if road_mask is not None:
        ao_sol_rua = ao_sol & (road_mask > 0.5)
        # só usa a versão restrita à rua se sobrar pixel suficiente pra
        # estimar algo; senão cai pro asfalto/superfície ao sol genérico
        if ao_sol_rua.sum() > 500:
            ao_sol = ao_sol_rua

    valor_fallback = float(np.median(L[ao_sol])) if ao_sol.any() else float(np.median(L))

    valores = np.where(ao_sol, L.astype(np.float32), 0.0)
    pesos = ao_sol.astype(np.float32)

    # sigma grande (proporcional ao tamanho da imagem) em resolução cheia é
    # caríssimo (kernel ~6*sigma). Desfoca numa versão reduzida - o
    # resultado é uma referência "suave por trecho" mesmo assim, já que o
    # objetivo aqui é a tendência regional, não detalhe de pixel - e depois
    # volta pro tamanho original.
    fator = max(1, int(sigma / 25))
    if fator > 1:
        h, w = L.shape
        tam_pequeno = (max(1, w // fator), max(1, h // fator))
        valores_p = cv2.resize(valores, tam_pequeno, interpolation=cv2.INTER_AREA)
        pesos_p = cv2.resize(pesos, tam_pequeno, interpolation=cv2.INTER_AREA)
        v_borrado_p = cv2.GaussianBlur(valores_p, (0, 0), sigma / fator)
        p_borrado_p = cv2.GaussianBlur(pesos_p, (0, 0), sigma / fator)
        v_borrado = cv2.resize(v_borrado_p, (w, h), interpolation=cv2.INTER_LINEAR)
        p_borrado = cv2.resize(p_borrado_p, (w, h), interpolation=cv2.INTER_LINEAR)
    else:
        v_borrado = cv2.GaussianBlur(valores, (0, 0), sigma)
        p_borrado = cv2.GaussianBlur(pesos, (0, 0), sigma)

    return np.where(p_borrado > 0.02, v_borrado / np.maximum(p_borrado, 1e-6), valor_fallback)


def reacender_sombra(bgr, mask, ganho_max, clip_limit, tile_grid, road_mask=None):
    """
    Reacende APENAS as regiões sombreadas, por trecho: estima quão claro é
    o asfalto ao sol perto de cada pixel (referencia_asfalto_ao_sol,
    restrita à rua quando há road_mask) e multiplica os pixels escuros até
    igualar essa referência local - a pintura, mais clara que o asfalto ao
    redor, sobe junto e volta a aparecer mesmo dentro da sombra (desde que
    tenha sido capturada; sombra muito profunda vira ruído, não detalhe).
    Depois, um CLAHE leve recupera textura local. Áreas ao sol quase não
    são tocadas (ganho ~1 onde a máscara de sombra já é baixa).
    """
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    L, a, b = cv2.split(lab)

    sigma_ref = max(50.0, min(bgr.shape[:2]) / 8.0)
    referencia = referencia_asfalto_ao_sol(L, mask, road_mask, sigma_ref)

    ganho_mapa = np.clip(referencia / np.maximum(L.astype(np.float32), 1.0), 1.0, ganho_max)
    ganho_medio = float(np.mean(ganho_mapa[mask > 0.3])) if (mask > 0.3).any() else 1.0

    L_reacendido = L.astype(np.float32) * (1.0 + mask * (ganho_mapa - 1.0))
    L_reacendido = np.clip(L_reacendido, 0, 255).astype(np.uint8)

    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid)
    L_reacendido = clahe.apply(L_reacendido)

    return cv2.cvtColor(cv2.merge((L_reacendido, a, b)), cv2.COLOR_LAB2BGR), ganho_medio


def reduzir_ruido(bgr, d, sigma_color, sigma_space):
    """Filtro bilateral: reduz ruído preservando as bordas da pintura."""
    return cv2.bilateralFilter(bgr, d, sigma_color, sigma_space)


def aplicar_nitidez(bgr, sigma, forca):
    """Unsharp mask brando, para definir bordas sem exagerar contornos de sombra."""
    borrada = cv2.GaussianBlur(bgr, (0, 0), sigma)
    return cv2.addWeighted(bgr, 1.0 + forca, borrada, -forca, 0)


def _exigir_geo(meta_geo, flag):
    if not GEOPANDAS_DISPONIVEL:
        raise RuntimeError(f"Para usar {flag} instale: pip install geopandas rasterio")
    if meta_geo is None or meta_geo["crs"] is None:
        raise ValueError(
            f"{flag} exige entrada GeoTIFF com CRS definido. Se o .tif só tem "
            "um .tfw (world file) ao lado, o transform é lido mas o CRS não - "
            f"informe-o com --crs (teste {CRS_SUGERIDO_IPPUC} - padrão atual - "
            f"e {CRS_SAD69_ANTIGO} - comum em ortofoto antiga - e veja qual alinha)."
        )


def _ler_shapefile(caminho):
    # Shapefiles brasileiros costumam vir com .cpg dizendo UTF-8 mas os
    # campos de texto na verdade em Latin-1 (ou sem .cpg nenhum) - ler com
    # o encoding errado derruba o carregamento inteiro. Tenta o padrão e
    # cai para Latin-1 se falhar.
    try:
        return gpd.read_file(caminho)
    except UnicodeDecodeError:
        return gpd.read_file(caminho, encoding="latin1")


def _rasterizar_e_suavizar(geoms, meta_geo, shape, inverter=False):
    """Rasteriza geometrias no grid da imagem e suaviza a borda da máscara
    resultante (usado por --vias e --quadras, que só diferem em COMO chegam
    às geometrias de rua)."""
    mask = rasterize(
        ((g, 1) for g in geoms),
        out_shape=shape,
        transform=meta_geo["transform"],
        fill=0,
        dtype="uint8",
    )
    if inverter:
        mask = 1 - mask
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 3)


def mascara_vias_gis(caminho_vias, meta_geo, shape, largura_m):
    """
    Constrói a máscara de rua a partir do EIXO (linha central) da via.
    Aplica um buffer nos eixos e rasteriza. A largura do buffer varia por
    classe funcional da via (coluna SVIARIO, ex.: RODOVIA/CENTRAL/COLETORA/
    NORMAL) via LARGURA_POR_TIPO - uma largura fixa pra tudo sobra em rua
    estreita e falta em avenida. Trechos sem SVIARIO reconhecido caem no
    largura_m (--largura-via).
    """
    _exigir_geo(meta_geo, "--vias")

    vias = _ler_shapefile(caminho_vias).to_crs(meta_geo["crs"])

    # Via "NÃO IMPLANTADA" é planejada mas não construída - não existe de
    # verdade na ortofoto, então incluir no buffer só faz a máscara cair
    # em cima do que quer que esteja lá de fato (terreno vago, prédio etc.)
    if "STATUS" in vias.columns:
        antes = len(vias)
        vias = vias[~vias["STATUS"].astype(str).str.contains("NÃO IMPLANTADA", na=False)]
        removidas = antes - len(vias)
        if removidas:
            print(f"  ({removidas} trechos NÃO IMPLANTADA excluídos da máscara de via)")

    if COLUNA_TIPO_VIA in vias.columns:
        larguras = vias[COLUNA_TIPO_VIA].map(LARGURA_POR_TIPO).fillna(largura_m)
    else:
        larguras = [largura_m] * len(vias)

    geoms = [
        g.buffer(l / 2.0)
        for g, l in zip(vias.geometry, larguras)
        if g is not None and not g.is_empty
    ]
    if not geoms:
        raise ValueError("Nenhuma geometria válida encontrada na base viária.")

    return _rasterizar_e_suavizar(geoms, meta_geo, shape)


def mascara_quadras_gis(caminho_quadras, meta_geo, shape):
    """
    Constrói a máscara de rua a partir do polígono das QUADRAS (quarteirões):
    rasteriza as quadras e INVERTE - rua é tudo que sobra fora delas.
    NA PRÁTICA fica pior que --vias (mascara_vias_gis): o polígono de
    quadra do IPPUC para na linha de lote, não no meio-fio, então "fora da
    quadra" inclui a calçada inteira e um pedaço de telhado de borda -
    testamos (ver data/raw/quadras_sad69/README.md) e o eixo com largura
    por classe funcional bate mais telhado fora/mais asfalto dentro.
    Mantida por completude; prefira --vias.
    """
    _exigir_geo(meta_geo, "--quadras")

    quadras = _ler_shapefile(caminho_quadras).to_crs(meta_geo["crs"])
    geoms = [g for g in quadras.geometry if g is not None and not g.is_empty]
    if not geoms:
        raise ValueError("Nenhuma geometria válida encontrada nas quadras.")

    return _rasterizar_e_suavizar(geoms, meta_geo, shape, inverter=True)


def realce_cores(bgr, road_mask=None):
    """
    Realça a COR da sinalização (branco, amarelo, vermelho) mexendo só nos
    pixels que casam com cada assinatura de cor - por isso não estoura a
    imagem: o branco tem TETO de brilho e o resto é aumento de saturação.

    Se road_mask (float 0-1) for fornecida, todo o realce é restrito à área
    de rua - é isso que impede telhados vermelhos/brancos de serem acesos.
    Sem road_mask, o realce roda na imagem toda (rápido, mas pode afetar
    telhados de cor parecida) - use --vias para o resultado limpo.
    """
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]

    def soft(x, c, w):
        return np.exp(-((x - c) ** 2) / (2 * w * w))

    branco = np.clip((V - 140) / 115, 0, 1) * np.clip((90 - S) / 90, 0, 1)
    amarelo = soft(H, 27, 9) * np.clip((S - 55) / 120, 0, 1) * np.clip((V - 70) / 120, 0, 1)
    hue_red = np.minimum(np.abs(H - 0), np.abs(H - 179))
    vermelho = soft(hue_red, 0, 11) * np.clip((S - 60) / 120, 0, 1) * np.clip((V - 50) / 120, 0, 1)

    if road_mask is not None:
        branco *= road_mask
        amarelo *= road_mask
        vermelho *= road_mask

    S2, V2 = S.copy(), V.copy()
    # amarelo/vermelho: cor mais vibrante (sobe saturação), sem mexer no brilho
    S2 = S2 + amarelo * 130 + vermelho * 130
    # branco: sobe brilho só até o TETO (não estoura) e limpa a saturação
    V2 = V2 + branco * np.clip(BRANCO_TETO - V2, 0, 60)
    S2 = S2 - branco * 40
    # asfalto (dentro da rua): leve escurecimento/neutralização p/ a pintura saltar
    if road_mask is not None:
        V2 = V2 - road_mask * 12
        S2 = S2 - road_mask * 18

    S2 = np.clip(S2, 0, 255)
    V2 = np.clip(V2, 0, 255)
    return cv2.cvtColor(cv2.merge((H, S2, V2)).astype(np.uint8), cv2.COLOR_HSV2BGR)


def isolar_vias(bgr, road_mask, fundo=0):
    """
    Isola a área de rua: fora do buffer da base viária, a imagem vira
    fundo (preto por padrão). Isso é o "reduzir ruído visual" da página 3
    do briefing - telhados, quintais e vegetação somem, sobra só o
    arruamento (onde a sinalização horizontal pode estar).
    road_mask é float 0-1 com borda suave, então a transição rua/fora não
    fica com um degrau serrilhado.
    """
    m = road_mask[..., None]
    return (bgr.astype(np.float32) * m + fundo * (1 - m)).astype(np.uint8)


def realcar_pintura(bgr):
    """
    Saída EXTRA opcional (--pintura): white top-hat morfológico no canal L.
    Extrai estruturas claras e finas (a pintura) independentemente de a
    região estar clara ou escura - por isso ele NÃO reacende sombra, mas é
    ótimo para destacar a marcação sem ser afetado pela iluminação de fundo.
    """
    L = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)[:, :, 0]
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    tophat = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, kernel)
    return cv2.normalize(tophat, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)


def binarizar_adaptativo(bgr):
    """Saída EXTRA opcional (--binariza): binarização adaptativa da pintura."""
    cinza = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return cv2.adaptiveThreshold(
        cinza, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 25, -5
    )


def salvar_imagem(bgr, caminho_saida, meta_geo):
    """Salva a imagem, regravando CRS/transform se a entrada era GeoTIFF."""
    if meta_geo is not None and RASTERIO_DISPONIVEL:
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        dados = np.transpose(rgb, (2, 0, 1))
        perfil = {
            "driver": "GTiff",
            "height": dados.shape[1],
            "width": dados.shape[2],
            "count": dados.shape[0],
            "dtype": dados.dtype,
            "crs": meta_geo["crs"],
            "transform": meta_geo["transform"],
        }
        with rasterio.open(caminho_saida, "w", **perfil) as dst:
            dst.write(dados)
    else:
        cv2.imwrite(caminho_saida, bgr)


def preprocessar(caminho_entrada, caminho_saida, args):
    bgr, meta_geo = carregar_imagem(caminho_entrada)

    if meta_geo is not None and meta_geo["crs"] is None:
        if args.crs:
            meta_geo["crs"] = rasterio.crs.CRS.from_user_input(args.crs)
            print(
                f"CRS {args.crs} atribuído manualmente (não vinha no .tif/.tfw). "
                "Curitiba tem SIRGAS 2000 e SAD69 em uso, ~65m deslocados entre si - "
                "se usar --vias/--quadras/--isolar-ruido, confira se a máscara cai "
                "em cima do asfalto (não do telhado do vizinho) antes de confiar nisso."
            )
        else:
            print(
                "Aviso: o .tif não tem CRS definido (só affine, provavelmente vindo "
                "de um .tfw). A saída vai manter esse transform mas SEM CRS - para "
                f"gravar um CRS de verdade, use --crs (teste {CRS_SUGERIDO_IPPUC} - "
                f"SIRGAS 2000, padrão atual - ou {CRS_SAD69_ANTIGO} - SAD69, comum em "
                "ortofoto antiga - Curitiba tem os dois em uso e a diferença é ~65m).",
                file=sys.stderr,
            )
    elif args.crs:
        motivo = (
            "a entrada não é GeoTIFF (só .tif/.tiff carregam CRS)"
            if meta_geo is None
            else "o .tif já traz um CRS embutido, que tem prioridade"
        )
        print(
            f"Aviso: --crs {args.crs} foi ignorado porque {motivo}.",
            file=sys.stderr,
        )

    # A máscara de rua precisa existir ANTES do reacendimento de sombra
    # (não depois, como numa v anterior): reacender_sombra usa ela pra
    # amostrar "quão claro é o asfalto ao sol" só em pixel de rua de
    # verdade - sem isso, telhado/vegetação contaminam a referência e,
    # pior, se a sombra for nivelada só depois do --isolar-ruido pintar o
    # fundo de preto, a sombra profunda do asfalto já virou quase-preto
    # igual ao fundo e o nivelamento não consegue separar um do outro.
    road_mask = None
    if args.quadras:
        road_mask = mascara_quadras_gis(args.quadras, meta_geo, bgr.shape[:2])
        print(f"Máscara de rua (por quadra) gerada a partir de: {args.quadras}")
    elif args.vias:
        road_mask = mascara_vias_gis(args.vias, meta_geo, bgr.shape[:2], args.largura_via)
        print(f"Máscara de rua (buffer de eixo) gerada a partir de: {args.vias}")
    elif args.cores or args.isolar_ruido:
        print(
            "Aviso: --cores/--isolar-ruido sem --quadras/--vias. Sem a base "
            "viária não dá para restringir o realce/isolamento à rua.",
            file=sys.stderr,
        )

    mask = mascara_sombra(
        bgr, SOMBRA_LIMIAR_BRILHO, SOMBRA_LIMIAR_SATURACAO, args.suavizacao
    )
    bgr, ganho = reacender_sombra(
        bgr, mask, args.ganho_sombra, args.clahe_clip, CLAHE_TILE_GRID, road_mask=road_mask
    )
    print(f"Ganho médio de reacendimento aplicado nas sombras: {ganho:.2f}x"
          + (" (amostrado só em pixel de rua)" if road_mask is not None else ""))

    bgr = reduzir_ruido(bgr, BILATERAL_D, BILATERAL_SIGMA_COLOR, BILATERAL_SIGMA_SPACE)

    if args.cores:
        bgr = realce_cores(bgr, road_mask)

    bgr = aplicar_nitidez(bgr, UNSHARP_SIGMA, args.nitidez)

    if args.isolar_ruido and road_mask is not None:
        bgr = isolar_vias(bgr, road_mask)

    salvar_imagem(bgr, caminho_saida, meta_geo)
    print(f"Imagem melhorada salva em: {caminho_saida}")

    if args.mascara:
        cv2.imwrite(args.mascara, (mask * 255).astype(np.uint8))
        print(f"Máscara de sombra (diagnóstico) salva em: {args.mascara}")
    if args.pintura:
        cv2.imwrite(args.pintura, realcar_pintura(bgr))
        print(f"Realce de pintura (white top-hat) salvo em: {args.pintura}")
    if args.binariza:
        cv2.imwrite(args.binariza, binarizar_adaptativo(bgr))
        print(f"Binarização extra salva em: {args.binariza}")


def main():
    parser = argparse.ArgumentParser(
        description="Pré-processa ortofotos para melhorar a leitura de sinalização horizontal (v2)."
    )
    parser.add_argument("entrada", help="Ortofoto de entrada (.tif/.tiff/.png/.jpg)")
    parser.add_argument("saida", help="Caminho da imagem melhorada de saída")
    parser.add_argument("--ganho-sombra", type=float, default=SOMBRA_GANHO_MAX,
                        help=f"Teto do reacendimento de sombra (padrão: {SOMBRA_GANHO_MAX})")
    parser.add_argument("--suavizacao", type=float, default=SOMBRA_SUAVIZACAO,
                        help=f"Suavidade da borda da sombra; maior = mais suave (padrão: {SOMBRA_SUAVIZACAO})")
    parser.add_argument("--clahe-clip", type=float, default=CLAHE_CLIP_LIMIT,
                        help=f"Limite de contraste do CLAHE (padrão: {CLAHE_CLIP_LIMIT})")
    parser.add_argument("--nitidez", type=float, default=UNSHARP_FORCA,
                        help=f"Força da nitidez (padrão: {UNSHARP_FORCA})")
    parser.add_argument("--cores", action="store_true",
                        help="Realça a cor da sinalização (branco/amarelo/vermelho) sem estourar branco")
    parser.add_argument("--vias", metavar="ARQUIVO", default=None,
                        help="Eixo viário (shp/gpkg, ex.: EIXO_RUA) para restringir --cores/--isolar-ruido "
                             "à área de rua, com largura por classe funcional (ver LARGURA_POR_TIPO). "
                             "Método recomendado - use este.")
    parser.add_argument("--quadras", metavar="ARQUIVO", default=None,
                        help="Polígono de quadras (shp/gpkg) - rua = tudo fora das quadras. Tem prioridade "
                             "sobre --vias se os dois forem passados, mas NA PRÁTICA fica pior: o polígono "
                             "de quadra do IPPUC para na linha de lote, não no meio-fio, então sobra calçada "
                             "e telhado de borda na máscara. Mantido por completude, não é o recomendado.")
    parser.add_argument("--largura-via", type=float, default=LARGURA_VIA_M,
                        help=f"Largura do buffer dos eixos viários em metros, só para --vias (padrão: {LARGURA_VIA_M})")
    parser.add_argument("--isolar-ruido", action="store_true",
                        help="Isola a área de rua e escurece o resto - reduz ruído visual de "
                             "telhado/vegetação (pág. 3 do briefing). Exige --vias ou --quadras.")
    parser.add_argument("--mascara", metavar="CAMINHO", default=None,
                        help="Opcional: salva a máscara de sombra detectada (diagnóstico)")
    parser.add_argument("--pintura", metavar="CAMINHO", default=None,
                        help="Opcional: salva realce da pintura por white top-hat")
    parser.add_argument("--binariza", metavar="CAMINHO", default=None,
                        help="Opcional: salva uma binarização adaptativa extra")
    parser.add_argument("--crs", metavar="EPSG:XXXX", default=None,
                        help="Atribui um CRS ao gravar, para .tif que só têm .tfw (sem CRS embutido). "
                             f"Curitiba tem dois em uso, ~65m deslocados: {CRS_SUGERIDO_IPPUC} "
                             f"(SIRGAS 2000, atual) e {CRS_SAD69_ANTIGO} (SAD69, ortofoto antiga) - "
                             "teste os dois com --vias/--isolar-ruido e veja qual alinha com o asfalto.")

    args = parser.parse_args()
    try:
        preprocessar(args.entrada, args.saida, args)
    except Exception as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()