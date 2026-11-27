# Teste: Qwen3-VL-4B-Instruct no lugar do InternVL3.5-1B

O `decisao_llm_pipeline.md` apontava o Qwen3-VL como "testar antes de
adotar". Rodei de verdade, neste Mac (M2, 8GB de RAM, sem GPU), usando a
versão MLX quantizada em 4-bit — em precisão normal o modelo nem cabe na
memória.

## Desempenho

| Métrica | Valor |
|---|---|
| Download do modelo | ~2,9GB, 58s |
| Carga do modelo | 7-9s |
| Inferência por recorte | ~1,7s |
| Pico de memória | ~4,2GB |

Cabe com folga nos 8GB disponíveis — não chegou perto de travar a máquina
em nenhum dos testes.

## O que ele mostrou

Testei em duas etapas: primeiro nas 55 detecções já revisadas de `H20-SE`
e `G21-SO` (comparando com o InternVL3.5, que já tinha rótulo salvo), depois
nas 4 imagens inteiras (132 detecções), gerando uma imagem anotada com uma
cor por classe.

**Ele nunca usou `LINHA`.** Nas 132 detecções, zero vezes. O InternVL
usava `LINHA` como resposta de "não sei" — era a maioria dos rótulos em
`G21-SO` e `H20-SE`. O Qwen prefere se comprometer com uma classe
específica ou com `FALSO`.

**Ele separa telhado de rua.** Os dois falsos positivos conhecidos do
InternVL — um telhado com padrão listrado e um pátio de terra — o Qwen
identificou como não-sinalização (`OUTRO` e `FALSO`); o InternVL chamava
os dois de `LINHA`. Olhando a imagem anotada inteira, o padrão se repete:
os polígonos vermelhos/magenta (`FALSO`/`OUTRO`) caem quase todos em cima
de telhado, dentro do quarteirão; os verdes/azuis (`CROSSWALK`/
`INSCRICAO`) caem na rua, onde faixa de pedestre de verdade fica. Em
`I24-SE` (área rural, sem malha viária real) quase tudo virou `FALSO` —
também esperado, porque não tem faixa pra achar ali.

**Mas erra sozinho às vezes.** Uma detecção que parece ser faixa de
pedestre real (listras verticais numa calçada, conf. 0,69) ele classificou
como `INSCRICAO` — errado.

Imagens salvas em `data/processed/<tile>_demo/<tile>_qwen_classificado_anotado.tif`
(`G21-SO`, `H20-SE`, `I24-SE`, `I5-SO`).

## Comparação direta no mesmo tile (`G21-SO`)

Rodei os dois modelos nas mesmas 30 detecções de `G21-SO`, mesmo prompt,
mesma imagem — pra comparar lado a lado sem depender de rótulo salvo de
antes. Arquivos: `G21-SO_intern_classificado_anotado.tif` e
`G21-SO_qwen_classificado_anotado.tif` (mesma pasta, cor por classe:
verde=`CROSSWALK`, azul=`INSCRICAO`, amarelo=`LINHA`, magenta=`OUTRO`,
vermelho=`FALSO`).

| | InternVL3.5-1B | Qwen3-VL-4B |
|---|---|---|
| CROSSWALK | 5 | 4 |
| INSCRICAO | 1 | 4 |
| LINHA | 24 | 0 |
| OUTRO | 0 | 8 |
| FALSO | 0 | 14 |
| Tempo por recorte | 4,98s | 1,80s |
| Pico de memória | 5,4GB | ~4,2GB |

Visualmente a diferença é nítida: no InternVL o amarelo (`LINHA`) cobre
telhado pelo tile inteiro, sem distinguir de via real; no Qwen o
vermelho/magenta cai quase só em telhado e o verde/azul fica perto da rua.
O Qwen também é ~2,8x mais rápido por recorte e usa menos memória de pico,
mesmo sendo um modelo maior (4B vs 1B) — a quantização em 4-bit (MLX) pesa
mais nisso do que o tamanho do modelo.

**Anotação "embolada" em cima da sinalização — causa real era outra.**
Nas primeiras imagens geradas, dava pra ver texto/caixa dobrados em cima de
quase toda detecção (ex.: `FALSO` e `CROSSWALK` meio sobrepostos). A causa
principal **não é o modelo nem o NMS** - é que as imagens-base usadas
(`*_anotado.tif`) já vinham com caixa vermelha + número de confiança
desenhados pelo `detectar_faixas.py`, porque a ortofoto crua não está mais
no disco (ver nota no topo do README desta pasta). O script de comparação
desenhava a anotação por classe *em cima* dessa anotação antiga, nas mesmas
coordenadas, embolando os dois textos. Corrigido desenhando um contorno
branco + fundo sólido atrás do texto antes de escrever a classe, cobrindo a
anotação velha. As imagens em `data/processed/` já estão regeradas com essa
correção.

Separado disso, existe uma limitação real e menor: **pares de detecção
quase-duplicados** (duas detecções do YOLO muito próximas, mas com IoU
abaixo do limiar de NMS de `detectar_faixas.py`, `--iou-nms 0.3`, então não
fundem). Medindo isso nas 4 imagens: 7 pares no total (G21-SO: 1, H20-SE: 3,
I24-SE: 1, I5-SO: 4), IoU entre 0,06 e 0,28. Cada uma dessas vira um
recorte levemente diferente pro VLM e pode sair com classe diferente -
nesses poucos casos (não na maioria das detecções), o "duplicado" é real,
não só visual. Mitigação não testada ainda: subir o `--iou-nms` (ex. pra
0,15-0,2) ou fundir por centro geométrico em vez de IoU puro.

## Conclusão

Sinal positivo, mas ainda não é prova definitiva. Nos dois pontos fracos
documentados do InternVL — usar `LINHA` como escape e não pegar falso
positivo difícil — o Qwen foi melhor em tudo que conferi à mão. Falta
ainda: rodar contra a imagem crua (sem polígono desenhado em cima, que não
tínhamos mais no disco) e revisar linha por linha pra ter um placar de
acerto de verdade, não só concordância com o modelo anterior.

## Como rodar

Script de produção: `scripts/detect/classificar_deteccoes_qwen.py` — mesmo
CLI do `classificar_deteccoes.py`, só troca o modelo.

```bash
pip install mlx-vlm
python classificar_deteccoes_qwen.py deteccoes.csv ortofoto.tif saida.csv
```

**Cuidado**: `mlx-vlm` exige `transformers>=5.14`, e isso quebra o
InternVL3.5 (precisa de `transformers==4.55.4`, ver `README.md` desta
pasta). Os dois modelos não convivem na mesma instalação — pra rodar um
depois do outro no mesmo ambiente, reinstala a versão certa do
`transformers` antes de cada um.
