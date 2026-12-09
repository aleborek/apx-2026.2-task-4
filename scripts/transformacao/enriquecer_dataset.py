"""Gera os datasets `crosswalk_original` e `crosswalk_enriquecido` em data/processed.

O enriquecido adiciona, para cada tile de treino, variantes offline:
flips, rotações de 90/270 graus (Berriel et al., Estudo 3) e uma variante
fotométrica de brilho/contraste, gamma ou gradiente de iluminação
(síntese do levantamento, item 4). A validação é a mesma nos dois.

Executar: python -m scripts.transformacao.enriquecer_dataset
"""
import argparse
import random
import shutil
from pathlib import Path

import cv2
import numpy as np

from scripts.utils.dataset import (
    DATASET_ORIGINAL,
    PROCESSADO,
    caminho_label,
    escrever_label,
    escrever_yaml,
    ler_label,
    listar_imagens,
)


def hflip(img, pts):
    return img[:, ::-1], np.stack([1 - pts[..., 0], pts[..., 1]], -1)


def vflip(img, pts):
    return img[::-1], np.stack([pts[..., 0], 1 - pts[..., 1]], -1)


def rot90(img, pts):
    return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE), np.stack([1 - pts[..., 1], pts[..., 0]], -1)


def rot270(img, pts):
    return cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE), np.stack([pts[..., 1], 1 - pts[..., 0]], -1)


# As transformações fotométricas são multiplicativas para manter a máscara preta em 0.
def brilho_contraste(img, rng):
    fator = rng.uniform(0.6, 1.4)
    media = img[img > 0].mean() if (img > 0).any() else 0
    saida = (img.astype(np.float32) - media) * rng.uniform(0.7, 1.3) + media
    saida *= fator
    saida[img.max(axis=2) == 0] = 0
    return saida


def gamma(img, rng):
    return 255.0 * (img / 255.0) ** rng.uniform(0.6, 1.6)


def gradiente(img, rng):
    h, w = img.shape[:2]
    ang = rng.uniform(0, 2 * np.pi)
    yy, xx = np.mgrid[0:h, 0:w]
    proj = xx * np.cos(ang) + yy * np.sin(ang)
    t = (proj - proj.min()) / max(np.ptp(proj), 1e-6)
    minimo = rng.uniform(0.35, 0.7)
    return img * (minimo + (1 - minimo) * t)[..., None]


GEOMETRICAS = {"hflip": hflip, "vflip": vflip, "rot90": rot90, "rot270": rot270}
FOTOMETRICAS = {"brilho_contraste": brilho_contraste, "gamma": gamma, "gradiente": gradiente}


def espelhar(origem: Path, destino: Path) -> None:
    """Cria symlinks das imagens (e dos JSON) e copia os labels, achatando positive/negative."""
    for img in listar_imagens(origem):
        alvo = destino / img.name
        alvo.parent.mkdir(parents=True, exist_ok=True)
        if not alvo.exists():
            alvo.symlink_to(img.resolve())
        if img.with_suffix(".json").exists() and not alvo.with_suffix(".json").exists():
            alvo.with_suffix(".json").symlink_to(img.with_suffix(".json").resolve())
        caminho_label(alvo).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(caminho_label(img), caminho_label(alvo))


def preparar(nome: str, geometricas: list[str], fotometricas: list[str], seed: int,
             origens: tuple[Path, ...] = (DATASET_ORIGINAL,)) -> Path:
    raiz = PROCESSADO / nome
    if raiz.exists():
        shutil.rmtree(raiz)
    for origem in origens:
        espelhar(origem / "images" / "train", raiz / "images" / "train")
    espelhar(origens[0] / "images" / "val", raiz / "images" / "val")

    rng = np.random.default_rng(seed)
    escolha = random.Random(seed)
    originais = [p for o in origens for p in listar_imagens(o / "images" / "train")]
    for img_path in originais:
        img = cv2.imread(str(img_path))
        classes, pts = ler_label(caminho_label(img_path))
        variantes = [(n, *GEOMETRICAS[n](img, pts)) for n in geometricas]
        if fotometricas:
            nome_foto = escolha.choice(sorted(fotometricas))
            nova = FOTOMETRICAS[nome_foto](img, rng)
            variantes.append(("foto", np.clip(nova, 0, 255).astype(np.uint8), pts))
        for sufixo, nova, novos_pts in variantes:
            alvo = raiz / "images" / "train" / f"{img_path.stem}_{sufixo}.png"
            cv2.imwrite(str(alvo), np.ascontiguousarray(nova))
            escrever_label(caminho_label(alvo), classes, novos_pts)

    yaml_path = escrever_yaml(raiz)
    total = len(listar_imagens(raiz / "images" / "train"))
    print(f"{nome}: {total} imagens de treino ({len(originais)} originais) -> {yaml_path}")
    return yaml_path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--geometricas", nargs="*", default=list(GEOMETRICAS), choices=list(GEOMETRICAS))
    parser.add_argument("--fotometricas", nargs="*", default=list(FOTOMETRICAS), choices=list(FOTOMETRICAS),
                        help="sorteia uma destas por tile")
    parser.add_argument("--sem-foto", action="store_true", help="não gera a variante fotométrica")
    parser.add_argument("--nome", default="crosswalk_enriquecido")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--origens", nargs="+", type=Path, default=[DATASET_ORIGINAL],
                        help="datasets cujos tiles de treino são juntados; a validação vem do primeiro")
    args = parser.parse_args()

    preparar("crosswalk_original", [], [], args.seed)
    preparar(args.nome, args.geometricas, [] if args.sem_foto else args.fotometricas, args.seed, tuple(args.origens))


if __name__ == "__main__":
    main()
