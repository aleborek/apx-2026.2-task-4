#!/usr/bin/env python3
"""
Classifica as detecções de detectar_faixas.py com um VLM pequeno
(InternVL3.5-1B), como segunda etapa depois do YOLO - exatamente o
padrão que docs/language_models/README.md recomenda: LLM/VLM entra
DEPOIS do detector, pra interpretar o recorte já achado, não pra
localizar sinalização na ortofoto (isso o VLM faz mal).

Por quê InternVL3.5 e não Qwen3-VL/GeoChat/EarthDial: é o único com uma
variante pequena (1,1B parâmetros) que roda em ~8GB de RAM, via
`transformers` puro (sem repo/conda customizado), licença MIT. Qwen3-VL
recomendado precisa de 16GB+; GeoChat exige stack LLaVA + conda, sem
variante pequena; EarthDial é repo de pesquisa mais pesado (backbone
Phi-3-mini) e focado em multi-sensor, não RGB comum.

Testado (3 casos manuais): faixa de pedestre real -> CROSSWALK (certo);
inscrição "PARE" -> CROSSWALK (errado - é sinalização real, mas confundiu
o tipo); falso positivo em vegetação -> FALSO (certo). Ou seja: bom pra
filtrar lixo do YOLO, ainda não confiável pra distinguir toda subclasse.

Uso:
    python classificar_deteccoes.py <deteccoes.csv> <imagem_original.tif> <saida.csv>
"""

import argparse
import csv
import sys
from pathlib import Path

import cv2
import torch
import torchvision.transforms as T
from PIL import Image
from torchvision.transforms.functional import InterpolationMode
from transformers import AutoModel, AutoTokenizer

MODELO_PADRAO = "OpenGVLab/InternVL3_5-1B"
MARGEM_PADRAO = 40
CLASSES = ["CROSSWALK", "INSCRICAO", "LINHA", "OUTRO", "FALSO"]

PERGUNTA = (
    "<image>\nEsta imagem e um recorte aereo de uma deteccao automatica de "
    "sinalizacao horizontal de transito. Responda SO com uma palavra, em "
    "maiusculas, escolhendo exatamente uma destas opcoes:\n"
    "CROSSWALK - faixa de pedestre classica (listras brancas/amarelas cruzando a via)\n"
    "INSCRICAO - texto/letras/palavras pintadas no asfalto (ex: PARE, nome de rua)\n"
    "LINHA - linha de retencao, linha de faixa, ou marcacao simples (nao listrada)\n"
    "OUTRO - outra sinalizacao horizontal visivel que nao se encaixa acima\n"
    "FALSO - nao ha nenhuma pintura de sinalizacao visivel (so vegetacao, terra, "
    "telhado, carro, sombra etc.)"
)


def carregar_modelo(modelo_id):
    model = AutoModel.from_pretrained(modelo_id, torch_dtype=torch.float32, trust_remote_code=True).eval()
    tokenizer = AutoTokenizer.from_pretrained(modelo_id, trust_remote_code=True, use_fast=False)
    return model, tokenizer


def preparar_imagem(recorte_bgr):
    transform = T.Compose([
        T.Resize((448, 448), interpolation=InterpolationMode.BICUBIC),
        T.ToTensor(),
        T.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
    ])
    rgb = cv2.cvtColor(recorte_bgr, cv2.COLOR_BGR2RGB)
    return transform(Image.fromarray(rgb)).unsqueeze(0)


def classificar_recorte(model, tokenizer, recorte_bgr):
    pixel_values = preparar_imagem(recorte_bgr)
    resposta = model.chat(tokenizer, pixel_values, PERGUNTA, dict(max_new_tokens=10, do_sample=False))
    resposta = resposta.strip().upper()
    for classe in CLASSES:
        if classe in resposta:
            return classe
    return "INDEFINIDO"


def main():
    parser = argparse.ArgumentParser(
        description="Classifica detecções do detectar_faixas.py com um VLM pequeno (InternVL3.5-1B)."
    )
    parser.add_argument("csv_entrada", help="CSV gerado por detectar_faixas.py")
    parser.add_argument("imagem", help="Ortofoto original (mesma usada na detecção)")
    parser.add_argument("csv_saida", help="CSV de saída, com coluna 'classificacao_llm' adicionada")
    parser.add_argument("--modelo", default=MODELO_PADRAO, help=f"Modelo HuggingFace (padrão: {MODELO_PADRAO})")
    parser.add_argument("--margem", type=int, default=MARGEM_PADRAO, help=f"Margem em px ao recortar (padrão: {MARGEM_PADRAO})")
    parser.add_argument("--descartar-falso", action="store_true",
                        help="Remove do CSV de saída as linhas classificadas como FALSO")

    args = parser.parse_args()
    try:
        bgr = cv2.imread(args.imagem, cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f"Não foi possível abrir a imagem: {args.imagem}")
        altura, largura = bgr.shape[:2]

        with open(args.csv_entrada) as f:
            linhas = list(csv.DictReader(f))
        print(f"{len(linhas)} detecções pra classificar")

        print(f"Carregando modelo {args.modelo}...")
        model, tokenizer = carregar_modelo(args.modelo)

        resultado = []
        for i, linha in enumerate(linhas):
            xs = [float(linha[f"x{k}"]) for k in range(1, 5)]
            ys = [float(linha[f"y{k}"]) for k in range(1, 5)]
            x1 = max(0, int(min(xs)) - args.margem)
            y1 = max(0, int(min(ys)) - args.margem)
            x2 = min(largura, int(max(xs)) + args.margem)
            y2 = min(altura, int(max(ys)) + args.margem)
            recorte = bgr[y1:y2, x1:x2]

            classe = classificar_recorte(model, tokenizer, recorte) if recorte.size else "INDEFINIDO"
            linha["classificacao_llm"] = classe
            resultado.append(linha)
            print(f"  [{i+1}/{len(linhas)}] conf={linha['confianca']} -> {classe}")

        if args.descartar_falso:
            antes = len(resultado)
            resultado = [r for r in resultado if r["classificacao_llm"] != "FALSO"]
            print(f"Descartadas {antes - len(resultado)} classificadas como FALSO")

        with open(args.csv_saida, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()) + ["classificacao_llm"] if linhas else [])
            w.writeheader()
            w.writerows(resultado)
        print(f"Salvo em: {args.csv_saida}")

    except Exception as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
