#!/usr/bin/env python3
"""
Mesma etapa de classificar_deteccoes.py (VLM depois do YOLO, pra
interpretar o recorte já achado), mas com o Qwen3-VL-4B-Instruct em vez do
InternVL3.5-1B - candidato testado em docs/language_models/teste_qwen3vl.md.

Usa a versão MLX quantizada em 4-bit (mlx-community/Qwen3-VL-4B-Instruct-4bit),
porque em precisão normal o modelo (4B parâmetros) não cabe em máquina com
~8GB de RAM sem GPU dedicada - MLX é o formato nativo da Apple Silicon pra
isso, roda leve mesmo sem GPU dedicada.

Uso:
    python classificar_deteccoes_qwen.py <deteccoes.csv> <imagem_original.tif> <saida.csv>
"""

import argparse
import csv
import sys

import cv2

MODELO_PADRAO = "mlx-community/Qwen3-VL-4B-Instruct-4bit"
MARGEM_PADRAO = 40
CLASSES = ["CROSSWALK", "INSCRICAO", "LINHA", "OUTRO", "FALSO"]

PERGUNTA = (
    "Esta imagem e um recorte aereo de uma deteccao automatica de "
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
    from mlx_vlm import load
    from mlx_vlm.prompt_utils import apply_chat_template
    from mlx_vlm.utils import load_config

    model, processor = load(modelo_id)
    config = load_config(modelo_id)
    prompt = apply_chat_template(processor, config, PERGUNTA, num_images=1)
    return model, processor, prompt


def classificar_recorte(model, processor, prompt, recorte_bgr, crop_tmp_path):
    from mlx_vlm import generate

    cv2.imwrite(crop_tmp_path, recorte_bgr)
    resultado = generate(model, processor, prompt, image=[crop_tmp_path], verbose=False, max_tokens=10)
    resposta = resultado.text.strip().upper()
    for classe in CLASSES:
        if classe in resposta:
            return classe
    return "INDEFINIDO"


def main():
    parser = argparse.ArgumentParser(
        description="Classifica detecções do detectar_faixas.py com o Qwen3-VL-4B-Instruct (MLX, 4-bit)."
    )
    parser.add_argument("csv_entrada", help="CSV gerado por detectar_faixas.py")
    parser.add_argument("imagem", help="Ortofoto original (mesma usada na detecção)")
    parser.add_argument("csv_saida", help="CSV de saída, com coluna 'classificacao_llm' adicionada")
    parser.add_argument("--modelo", default=MODELO_PADRAO, help=f"Modelo MLX no Hugging Face (padrão: {MODELO_PADRAO})")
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
        model, processor, prompt = carregar_modelo(args.modelo)

        crop_tmp_path = "/tmp/_classificar_qwen_crop.png"
        resultado = []
        for i, linha in enumerate(linhas):
            xs = [float(linha[f"x{k}"]) for k in range(1, 5)]
            ys = [float(linha[f"y{k}"]) for k in range(1, 5)]
            x1 = max(0, int(min(xs)) - args.margem)
            y1 = max(0, int(min(ys)) - args.margem)
            x2 = min(largura, int(max(xs)) + args.margem)
            y2 = min(altura, int(max(ys)) + args.margem)
            recorte = bgr[y1:y2, x1:x2]

            classe = classificar_recorte(model, processor, prompt, recorte, crop_tmp_path) if recorte.size else "INDEFINIDO"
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
