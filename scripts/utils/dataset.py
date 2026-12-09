from pathlib import Path

import cv2
import numpy as np
import yaml

RAIZ = Path(__file__).resolve().parents[2]
DATASET_ORIGINAL = RAIZ / "dataset_ready"
PROCESSADO = RAIZ / "data" / "processed"
RELATORIOS = RAIZ / "data" / "reports"
CLASSES = ["crosswalk"]


def listar_imagens(pasta: Path) -> list[Path]:
    return sorted(p for p in pasta.rglob("*") if p.suffix in {".tif", ".png"})


def caminho_label(imagem: Path) -> Path:
    partes = list(imagem.parts)
    i = len(partes) - 1 - partes[::-1].index("images")
    partes[i] = "labels"
    return Path(*partes).with_suffix(".txt")


def ler_label(caminho: Path) -> tuple[np.ndarray, np.ndarray]:
    """Retorna (classes, pontos) com pontos normalizados no formato (n, 4, 2)."""
    linhas = [l.split() for l in caminho.read_text().splitlines() if l.strip()] if caminho.exists() else []
    if not linhas:
        return np.zeros(0, dtype=int), np.zeros((0, 4, 2))
    dados = np.array(linhas, dtype=float)
    return dados[:, 0].astype(int), dados[:, 1:9].reshape(-1, 4, 2)


def escrever_label(caminho: Path, classes: np.ndarray, pontos: np.ndarray) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    linhas = [
        f"{c} " + " ".join(f"{v:.6f}" for v in np.clip(p, 0, 1).ravel())
        for c, p in zip(classes, pontos)
    ]
    caminho.write_text("\n".join(linhas) + ("\n" if linhas else ""))


def escrever_yaml(raiz_dataset: Path) -> Path:
    destino = raiz_dataset / "data.yaml"
    conteudo = {
        "path": str(raiz_dataset),
        "train": "images/train",
        "val": "images/val",
        "names": dict(enumerate(CLASSES)),
    }
    destino.write_text(yaml.safe_dump(conteudo, sort_keys=False))
    (raiz_dataset / "classes.txt").write_text("\n".join(CLASSES) + "\n")
    return destino


def desenhar_poligonos(img: np.ndarray, pontos: np.ndarray, cor=(0, 255, 0)) -> np.ndarray:
    h, w = img.shape[:2]
    saida = img.copy()
    for p in pontos:
        px = (p * [w, h]).round().astype(np.int32)
        cv2.polylines(saida, [px], True, cor, 2)
    return saida
