# Decisão: qual LLM/VLM usar no pipeline de sinalização horizontal

Complementa o levantamento do `README.md` desta pasta. Lá a pergunta era
"quais modelos existem"; aqui é "qual usamos, onde, e por quê" — nas etapas
de revisão e anotação da sinalização que o YOLO já detectou.

## Critérios

Quatro coisas pesam: se roda no hardware que temos (~8GB de RAM, sem GPU
dedicada, sem servidor); a potência geral do modelo; o custo por imagem; e a
especialidade real em imagem — não "ver imagem" de forma genérica, mas ler
texto pintado no chão (OCR) e localizar um objeto pequeno dentro da foto.

## Comparativo

| Modelo | Viabilidade | Potência | Custo | Leitura de imagem |
|---|---|---|---|---|
| InternVL3.5-1B (aberto) | Alta — 1,1B, roda em 8GB sem GPU, Apache-2.0 | Média, nível dos modelos leves | Zero, local | Bom filtro real/falso; subclasse (crosswalk/linha/inscrição) ainda fraca |
| Qwen3-VL-4B-Instruct (aberto) | Existe oficialmente, mas RAM real não é documentada e não testamos ainda | Alta, o mais forte entre os abertos | Zero, local | OCR em 32 idiomas e melhor localização entre os abertos — ainda fraco em termos absolutos |
| Pixtral / Llama (abertos) | Não testado aqui | Média | Zero, local | Não avaliado |
| MiniCPM-V / SmolVLM / Moondream (abertos) | Alta, feitos pra hardware fraco | Baixa | Zero, local | Não avaliado — foco é rodar leve |
| GeoChat / EarthDial / VHM (aéreo, abertos) | Baixa — stack de pesquisa pesada | Média em tese, treinados em cena inteira | Zero, local | Incerto em ortofoto urbana fina (30cm/px) |
| Falcon (aéreo, aberto) | Alta — só 0,7B, MIT | Média | Zero, local | Incerto, mas leve o bastante pra valer testar |
| Gemini Flash-Lite | Alta (API) | Alta | US$0,10/0,40 por 1M tokens | Melhor localização entre os pagos |
| DeepSeek V4.1 Flash | Alta (API/self-host) | Média | US$0,15–1,20 por 1M tokens | Classifica bem, não localiza |
| Grok 4 Fast | Alta (API) | Baixa | US$0,20/0,50 por 1M tokens | Visão fraca |
| GPT-5 | Alta (API) | Alta | US$1,25/10 por 1M tokens | Mesmo gap de localização |
| Claude (Sonnet 5 / Opus 5 / 5.5 / Haiku 4.5) | Alta (API) | Alta | US$1–5 de entrada / US$5–25 de saída por 1M tokens, conforme o modelo | Mesma limitação — documentada oficialmente pela Anthropic |

Fontes de cada linha estão no fim do documento.

## Decisão

Revisão e anotação ficam com o **InternVL3.5-1B**. É o único já testado com
dado real deste projeto, roda local em 8GB sem GPU, não custa nada por
imagem, e a ortofoto da prefeitura não sai da máquina. Funciona bem como
filtro binário — separar sinalização real de lixo do detector. Não dá pra
confiar ainda na subclasse que ele escolhe entre crosswalk, linha e
inscrição; isso ainda erra bastante.

O **Qwen3-VL** é o próximo a testar, não a adotar. Parece melhor em OCR e
localização segundo a documentação do fabricante, mas ninguém rodou ele
neste hardware nem neste dataset ainda. Antes de trocar, precisa do mesmo
teste que já fizemos com o InternVL — mesmos recortes, mesma comparação de
acerto.

Importante não confundir: o Qwen3-VL é um modelo **generalista**, não um
especialista em imagem aérea — ele ganha só por ter o gap de localização
*menos ruim* entre os modelos de uso geral, não porque foi treinado pra
detecção espacial. Os modelos feitos especificamente pra isso são os
listados na linha de baixo (GeoChat/EarthDial/VHM/Falcon), e mesmo assim
ficaram de fora da escolha, pelos motivos já explicados.

APIs pagas de propósito geral (Gemini, GPT, Claude, Grok, DeepSeek) ficam de
fora por enquanto: têm a mesma dificuldade de localização espacial que os
modelos abertos — a própria Anthropic documenta isso oficialmente pro
Claude — e além disso cobram por imagem e tiram a ortofoto da máquina local.
Modelos de imagem aérea (GeoChat, EarthDial, VHM) também ficam de fora:
instalação pesada e sem garantia de que ajudem numa ortofoto de 30cm/pixel,
bem mais fina que o satélite em que treinaram. Falcon é exceção — é leve
(0,7B, MIT) e vale testar antes de descartar.

Achamos um projeto público, o CrosswalkNet, que resolve o mesmo problema
(faixa de pedestre em ortofoto) só com detector CV, sem LLM nenhum — reforça
de fora que "detector localiza, LLM classifica depois" é o caminho certo.

## Quando reabrir essa decisão

- Se alguém rodar o mesmo teste comparativo com Qwen3-VL e ele ganhar do
  InternVL3.5 na subclassificação.
- Se o volume de imagens crescer a ponto de justificar reconsiderar API paga.
- Se o hardware mudar (GPU dedicada, mais RAM) — libera variantes maiores.

## Fontes

Pesquisa feita além do `README.md` desta pasta. Acessado em 2026-09-26;
preços e specs mudam com frequência, reconferir antes de decisão de
produção.

- InternVL3.5-1B: [model card](https://huggingface.co/OpenGVLab/InternVL3_5-1B) · [paper](https://arxiv.org/abs/2508.18265)
- Qwen3-VL-4B-Instruct: [model card](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) · [repo](https://github.com/QwenLM/Qwen3-VL) · [anúncio](https://simonwillison.net/2025/Sep/23/qwen3-vl/)
- GeoChat: [paper](https://arxiv.org/abs/2311.15826) · EarthDial: [repo](https://github.com/hiyamdebary/EarthDial) · Falcon: [paper](https://arxiv.org/abs/2503.11070) · [repo](https://github.com/TianHuiLab/Falcon)
- "Resolution illusion" em VLM de sensoriamento remoto: [UHR-Micro](https://arxiv.org/abs/2605.12237) · [UHR-DETR](https://arxiv.org/abs/2604.21435)
- VLM e localização espacial fraca: [GPT-4V em dado de observação da Terra](https://arxiv.org/abs/2401.17600) · [ViewSpatial-Bench](https://arxiv.org/abs/2505.21500) · [SATGround](https://arxiv.org/abs/2512.08881)
- Preços de API: [Gemini](https://devtk.ai/en/models/gemini-2-5-flash-lite/) · [DeepSeek](https://api-docs.deepseek.com/quick_start/pricing/) · [Grok](https://docs.x.ai/developers/pricing) · [GPT-5](https://devtk.ai/en/models/gpt-5/) · [Claude](https://platform.claude.com/docs/en/about-claude/pricing)
- Limitação de localização documentada por provedor: [Claude](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates) · [GPT-5, benchmark independente](https://blog.roboflow.com/gpt-5-vision-multimodal-evaluation/)
- CrosswalkNet (detector sem LLM, mesmo problema): [paper](https://arxiv.org/abs/2506.07885) · ver também [detecção de mudança de faixa via GIS/CV](https://arxiv.org/abs/2406.09731)
