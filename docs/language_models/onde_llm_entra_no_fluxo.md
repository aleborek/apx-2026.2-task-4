# Onde a LLM entra no fluxo

Baseado no diagrama de pipeline do `APx_1o_checkpoint.pdf` (slide 11). O
grupo já reduziu a decisão a dois candidatos: **pré-processamento** ou
**revisão de recortes (classificação/subclassificação)**. Comparo os dois
abaixo.

## Pipeline

```
Insumos → 1. Preparação → 2. Detecção (YOLO → NMS/filtro de tamanho → VLM?) → 3. SIG e validação (humano, QGIS) → Ciclo de treino
```

## Candidato 1 — Pré-processamento (bloco 1)

O que existe hoje nesse bloco é 100% geométrico: máscara de via a partir do
`EIXO_RUA.shp` + buffer por classe funcional, sem nenhum modelo de
linguagem. O que uma LLM poderia fazer aqui, em tese:

- **Triagem de tile antes de rodar o YOLO** — pedir pro VLM classificar a
  cena inteira (urbano/denso, rural/vegetação, via sem malha) e pular tile
  que claramente não tem via, sem depender do `EIXO_RUA.shp`. Isso é
  diferente de "localizar a via com precisão": é só "essa cena tem rua ou
  não", uma classificação de cena inteira — tarefa em que VLM é bem mais
  forte que em apontar coordenada exata.
- **Máscara fina de via/quadra** (o que o buffer geométrico faz hoje) — essa
  parte **não** dá pra fazer com VLM. Isso já foi testado indiretamente: é
  a mesma habilidade (localização espacial precisa de objeto/região) que
  falhou na detecção direta na ortofoto (slide 10 do checkpoint, "lento e
  impreciso", "inviável"). Não há motivo pra achar que vai sair melhor
  numa tarefa de segmentação fina de via do que numa de detecção de
  objeto — é a mesma fraqueza estrutural.

**Status: não testado.** A única coisa com alguma base é a ideia de
classificação de cena inteira (urbano vs. sem malha viária), que é
plausível porque não exige coordenada — mas ninguém rodou esse teste ainda.
A vantagem, se funcionar, é não depender do `EIXO_RUA.shp` (hoje restrito à
malha que o IPPUC mapeou) — útil se um dia a área piloto sair da cobertura
desse shapefile. A desvantagem é que o buffer geométrico atual já resolve
isso sem IA, de graça e com precisão que VLM não tem.

## Candidato 2 — Revisão de recortes: classificação e subclassificação (bloco 2)

Isso já está testado nos dois modelos (InternVL3.5-1B em produção,
Qwen3-VL-4B em teste). Entra **depois** do YOLO + NMS + filtro de tamanho:
recebe o recorte já isolado e classifica.

- **Classificação (real vs. falso)**: funciona. Qwen3-VL pegou os dois
  falsos positivos conhecidos (telhado listrado, pátio de terra) que o
  InternVL3.5 não pegava; em 132 detecções testadas, nunca usou resposta de
  escape tipo "não sei".
- **Subclassificação** (que tipo de sinalização — crosswalk, inscrição,
  linha etc.): ainda fraca nos dois. InternVL joga 24 de 30 detecções em
  "não sei"; Qwen distribui melhor, mas também erra sozinho (um caso óbvio
  de faixa de pedestre virou "inscrição"). O próprio checkpoint marca
  subclasse como "futura" no diagrama.

**Status: testado, com resultado misto.** O filtro real/falso está maduro o
bastante pra usar; a subclasse ainda não.

## Comparação direta

| | Pré-processamento | Revisão de recortes |
|---|---|---|
| Testado? | Não | Sim (132 detecções, 2 modelos) |
| O que já existe sem IA | Máscara geométrica via `EIXO_RUA.shp` — funciona bem | Nada — YOLO só detecta, não classifica tipo/qualidade |
| Onde a IA ganharia | Só triagem grosseira de cena (sem shapefile) | Filtrar lixo do detector + (no futuro) subclasse |
| Risco principal | Localização espacial fina é fraqueza conhecida — não serve pra máscara de via | Subclasse ainda erra bastante; real/falso já é confiável |
| Esforço pra validar | Alto — teste do zero, sem baseline | Baixo — só falta rótulo manual linha a linha pra fechar comparação Qwen x InternVL |

## Recomendação

**Priorizar revisão de recortes.** Já tem teste, já tem modelo em produção,
e resolve um problema real que hoje não tem solução sem IA (separar
sinalização de verdade do lixo geométrico do YOLO). Pré-processamento seria
redundante com o que o `EIXO_RUA.shp` já faz bem — só valeria a pena testar
se a área piloto algum dia sair da cobertura desse shapefile, e mesmo assim
só pra triagem grosseira de cena, nunca pra máscara fina.

## Modelo por tarefa (revisão de recortes)

- **InternVL3.5-1B**: em produção hoje. ~5s/recorte, 5,4GB de pico.
- **Qwen3-VL-4B** (MLX 4-bit): candidato testado, não promovido ainda.
  ~1,8s/recorte, ~4,2GB de pico — mais rápido apesar de maior.
