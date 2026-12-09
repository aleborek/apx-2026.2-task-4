"""
Carrega os exemplos de referência (recortes reais de detecções já
revisadas, não diagramas de manual - ver data/reference/orthophoto_examples/README.md)
para montar o prompt few-shot de `classificar_deteccoes_qwen.py`.

Importante: isto é carregado UMA VEZ no load do modelo, não a cada
detecção. Os exemplos viram parte do prompt fixo que é reenviado do
zero em cada chamada ao VLM - nunca um histórico de chat que cresce a
cada recorte classificado (ver docs/language_models/few_shot_normas_contran.md
pro histórico da tentativa anterior, com diagramas do manual CONTRAN,
que foi abandonada).
"""

import json
from pathlib import Path

REFERENCE_DIR = Path(__file__).parent.parent.parent / "data" / "reference" / "orthophoto_examples"
MANIFEST_PATH = REFERENCE_DIR / "manifest.json"


def load_reference_examples(manifest_path=MANIFEST_PATH, limite=None):
    """Devolve uma lista ordenada de (caminho_imagem, classe, legenda_em_ingles).

    `limite`: usa só os N primeiros exemplos do manifest - pra validar
    incremental (1-2 imagens extra) antes de escalar pro conjunto
    inteiro, em vez de ir direto pras 5 imagens de uma vez.
    """
    with open(manifest_path) as f:
        entries = json.load(f)

    if limite is not None:
        entries = entries[:limite]

    examples = []
    for entry in entries:
        image_path = REFERENCE_DIR / "images" / entry["file"]
        if not image_path.exists():
            raise FileNotFoundError(f"Imagem de referência não encontrada: {image_path}")
        examples.append((str(image_path), entry["class"], entry["caption"]))
    return examples
