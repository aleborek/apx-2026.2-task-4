#!/usr/bin/env python3
"""
Mesma etapa de classificar_deteccoes.py (VLM depois do YOLO, pra
interpretar o recorte já achado), mas com o Qwen3-VL-Instruct em vez do
InternVL3.5-1B - candidato testado em docs/language_models/teste_qwen3vl.md.

Usa a versão MLX quantizada em 4-bit (mlx-community/Qwen3-VL-2B-Instruct-4bit,
2B parâmetros - a variante mais leve testada até agora), porque em
precisão normal o modelo não cabe em máquina com ~8GB de RAM sem GPU
dedicada - MLX é o formato nativo da Apple Silicon pra isso, roda leve
mesmo sem GPU dedicada.

Few-shot com casos reais (opcional, --referencias): mostra ao modelo,
antes do recorte, recortes de detecções reais já revisadas
manualmente, de `data/reference/orthophoto_examples/` - faixa com
carro/sombra em cima, telhado listrado, pátio de terra (ver o README
dessa pasta pro porquê não usar diagramas de manual). Esse bloco é
montado uma vez em `carregar_modelo()` e reenviado do zero em toda
chamada a `generate()` - nunca um histórico de chat que cresce a cada
detecção (ver reference_prompt.py).

CUIDADO DE RECURSOS: duas tentativas anteriores travaram uma máquina de
8GB sem GPU dedicada (ver docs/language_models/few_shot_normas_contran.md
e docs/language_models/prevencao_vazamento_memoria_mlx.md). A causa não
é só "mais imagens por chamada" - é o cache interno do MLX
(`mx.clear_cache()`/`mx.get_cache_memory()`) crescendo sem limite ao
longo de MUITAS chamadas sequenciais a `generate()`, mesmo com o mesmo
nº de imagens por chamada. Duas defesas ficam ativas por padrão:

1. `mx.set_cache_limit()` logo depois de carregar o modelo, limitando
   quanto o MLX pode reter em cache (não some, mas não cresce à toa).
2. `mx.clear_cache()` depois de CADA detecção, mais uma checagem de
   memória ativa+cache (`--teto-memoria-gb`) que aborta o script com
   erro limpo em vez de deixar o sistema trocar memória até travar.

Ao usar `--referencias`, ainda assim comece baixo (1-2) numa amostra
pequena (`--limite`) antes de escalar pro lote inteiro - essas defesas
reduzem o risco, não eliminam a necessidade de validar incremental.

Uso:
    python classificar_deteccoes_qwen.py <deteccoes.csv> <imagem_original.tif> <saida.csv>
    python classificar_deteccoes_qwen.py <deteccoes.csv> <imagem_original.tif> <saida.csv> \\
        --referencias 1 --limite 3
"""

import argparse
import csv
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).parent))
from reference_prompt import load_reference_examples

MODELO_PADRAO = "mlx-community/Qwen3-VL-2B-Instruct-4bit"
MARGEM_PADRAO = 40
CLASSES = ["CROSSWALK", "INSCRICAO", "LINHA", "OUTRO", "FALSO"]

# Prevenção de vazamento de memória do MLX (ver docstring do módulo e
# docs/language_models/prevencao_vazamento_memoria_mlx.md). Testado nesta
# máquina de 8GB: sem essas defesas, o cache do MLX cresce a cada
# chamada de generate() e trava o sistema depois de dezenas de
# detecções, mesmo com o mesmo nº de imagens por chamada.
LIMITE_CACHE_MLX_PADRAO = 512 * 1024 * 1024  # 512MB
TETO_MEMORIA_GB_PADRAO = 3.0  # ativa + cache do MLX; acima disso, aborta

PERGUNTA_BASE = (
    "This image is an aerial crop from an automatic detector, showing a "
    "candidate horizontal road marking. Answer with ONLY ONE word, in "
    "uppercase, choosing exactly one of these options:\n"
    "CROSSWALK - classic pedestrian crosswalk (white/yellow stripes crossing the road)\n"
    "INSCRICAO - text/letters/words painted on the pavement (e.g. PARE, a street name)\n"
    "LINHA - stop line, lane line, or a simple (non-striped) line marking\n"
    "OUTRO - other visible horizontal road marking that doesn't fit above\n"
    "FALSO - no road marking paint is visible (just vegetation, dirt, roof, car, shadow, etc.)"
)


def montar_mensagens(referencias):
    """Monta a conversa como histórico MULTI-TURNO de verdade (role
    user/assistant), um exemplo de referência por turno + uma resposta
    curta simulada, terminando no recorte real. Alternativa ao prompt
    original (um bloco de texto único com todas as legendas juntas),
    que piorou o resultado em vez de melhorar - ver
    docs/language_models/few_shot_normas_contran.md.

    Chamado uma vez no load do modelo - os exemplos nunca mudam entre
    detecções. Esse histórico é reconstruído do zero a cada
    `carregar_modelo()`, nunca estendido com a resposta real de uma
    detecção anterior - é só uma forma diferente de apresentar o MESMO
    few-shot fixo, não um histórico que cresce entre recortes."""
    mensagens = []
    for classe, legenda in [(c, l) for _, c, l in referencias]:
        mensagens.append({
            "role": "user",
            "content": [
                {"type": "image"},
                {"type": "text", "text": f"Reference example. {legenda}"},
            ],
        })
        mensagens.append({
            "role": "assistant",
            "content": [{"type": "text", "text": f"Understood: {classe}."}],
        })
    mensagens.append({
        "role": "user",
        "content": [{"type": "image"}, {"type": "text", "text": PERGUNTA_BASE}],
    })
    return mensagens


def carregar_modelo(modelo_id, n_referencias=0, limite_cache=LIMITE_CACHE_MLX_PADRAO):
    import mlx.core as mx
    from mlx_vlm import load
    from mlx_vlm.prompt_utils import apply_chat_template
    from mlx_vlm.utils import load_config

    if limite_cache:
        mx.set_cache_limit(limite_cache)

    referencias = load_reference_examples(limite=n_referencias) if n_referencias else []
    model, processor = load(modelo_id)
    config = load_config(modelo_id)
    mensagens = montar_mensagens(referencias)
    prompt = apply_chat_template(processor, config, mensagens, num_images=len(referencias) + 1)
    caminhos_referencia = [caminho for caminho, _, _ in referencias]
    return model, processor, prompt, caminhos_referencia


def memoria_mlx_gb():
    """Memória ativa + cache do MLX, em GB. Ver checagem no loop principal -
    é o que cresceu sem limite nas tentativas anteriores e travou a máquina."""
    import mlx.core as mx

    return (mx.get_active_memory() + mx.get_cache_memory()) / 1024**3


def classificar_recorte(model, processor, prompt, caminhos_referencia, recorte_bgr, crop_tmp_path):
    import mlx.core as mx
    from mlx_vlm import generate

    cv2.imwrite(crop_tmp_path, recorte_bgr)
    imagens = [*caminhos_referencia, crop_tmp_path]
    resultado = generate(model, processor, prompt, image=imagens, verbose=False, max_tokens=10)
    resposta = resultado.text.strip().upper()

    # Libera de volta pro sistema o que o MLX reteve em cache nesta
    # chamada - sem isso, o cache cresce a cada detecção e, depois de
    # dezenas delas, derruba a máquina (ver docstring do módulo).
    mx.clear_cache()

    for classe in CLASSES:
        if classe in resposta:
            return classe
    return "INDEFINIDO"


def main():
    parser = argparse.ArgumentParser(
        description="Classifica detecções do detectar_faixas.py com o Qwen3-VL-Instruct (MLX, 4-bit)."
    )
    parser.add_argument("csv_entrada", help="CSV gerado por detectar_faixas.py")
    parser.add_argument("imagem", help="Ortofoto original (mesma usada na detecção)")
    parser.add_argument("csv_saida", help="CSV de saída, com coluna 'classificacao_llm' adicionada")
    parser.add_argument("--modelo", default=MODELO_PADRAO, help=f"Modelo MLX no Hugging Face (padrão: {MODELO_PADRAO})")
    parser.add_argument("--margem", type=int, default=MARGEM_PADRAO, help=f"Margem em px ao recortar (padrão: {MARGEM_PADRAO})")
    parser.add_argument("--descartar-falso", action="store_true",
                        help="Remove do CSV de saída as linhas classificadas como FALSO")
    parser.add_argument("--referencias", type=int, default=0,
                        help="Nº de recortes reais de referência (data/reference/orthophoto_examples/) "
                             "a incluir no prompt (0 = desativado, o padrão; cada um soma 1 imagem "
                             "codificada por chamada - comece baixo, ver "
                             "docs/language_models/prevencao_vazamento_memoria_mlx.md)")
    parser.add_argument("--limite", type=int, default=None,
                        help="Processa só as N primeiras detecções do CSV (pra testar sem rodar o lote inteiro)")
    parser.add_argument("--teto-memoria-gb", type=float, default=TETO_MEMORIA_GB_PADRAO,
                        help=f"Aborta com erro limpo se memória ativa+cache do MLX passar disso em GB, "
                             f"mesmo depois de limpar o cache (padrão: {TETO_MEMORIA_GB_PADRAO}GB; "
                             "0 desativa a checagem)")

    args = parser.parse_args()
    try:
        bgr = cv2.imread(args.imagem, cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f"Não foi possível abrir a imagem: {args.imagem}")
        altura, largura = bgr.shape[:2]

        with open(args.csv_entrada) as f:
            linhas = list(csv.DictReader(f))
        if args.limite:
            linhas = linhas[: args.limite]
        print(f"{len(linhas)} detecções pra classificar")

        print(f"Carregando modelo {args.modelo} (referências: {args.referencias})...")
        model, processor, prompt, caminhos_referencia = carregar_modelo(args.modelo, args.referencias)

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

            classe = (
                classificar_recorte(model, processor, prompt, caminhos_referencia, recorte, crop_tmp_path)
                if recorte.size else "INDEFINIDO"
            )
            linha["classificacao_llm"] = classe
            resultado.append(linha)

            uso_gb = memoria_mlx_gb()
            print(f"  [{i+1}/{len(linhas)}] conf={linha['confianca']} -> {classe}  (mlx: {uso_gb:.2f}GB)")
            if args.teto_memoria_gb and uso_gb > args.teto_memoria_gb:
                print(
                    f"AVISO: memória do MLX ({uso_gb:.2f}GB) passou do teto de "
                    f"{args.teto_memoria_gb}GB mesmo depois de mx.clear_cache() - parando aqui "
                    f"({i+1}/{len(linhas)} detecções) antes de travar a máquina. CSV parcial salvo "
                    "normalmente abaixo. Ver docs/language_models/prevencao_vazamento_memoria_mlx.md.",
                    file=sys.stderr,
                )
                break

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
