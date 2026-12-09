# Few-shot reference images (recortes reais das ortofotos)

Substitui a tentativa anterior com diagramas do manual CONTRAN (ver
`docs/language_models/few_shot_normas_contran.md`) - diagrama oficial é
sinalização idealizada, sem nenhuma das idiossincrasias reais que
confundem o VLM hoje (carro em cima da faixa, sombra, telhado parecido
com linha). Estes recortes vêm de detecções reais das 4 ortofotos de
teste, já revisadas manualmente, com a classe correta anotada.

## Proveniência

Sem ortofoto crua no disco (só as versões `_anotado.tif`, já com
caixa+confiança desenhadas por `detectar_faixas.py`) - cada recorte
teve essa marcação removida por inpainting (`cv2.inpaint`, máscara por
cor vermelha) antes de entrar aqui. Margem de 150px ao redor da
detecção (bem maior que os 40px usados na classificação em si) pra dar
contexto e não ficar borrado.

| Arquivo | Classe (verdade) | Tile / confiança | O que mostra |
|---|---|---|---|
| `crosswalk_occluded_by_car.png` | `CROSSWALK` | H20-SE, 0.77 | Faixa real com carro estacionado em cima |
| `crosswalk_in_building_shadow.png` | `CROSSWALK` | H20-SE, 0.64 | Faixa real na sombra de prédio |
| `crosswalk_in_tree_shadow.png` | `CROSSWALK` | I5-SO, 0.94 | Faixa real na sombra picotada de árvore |
| `crosswalk_near_parking.png` | `CROSSWALK` | I5-SO, 0.84 | Faixa limpa perto de estacionamento |
| `crosswalk_clean_reference.png` | `CROSSWALK` | H20-SE, 0.91 | Faixa limpa, sem oclusão (baseline) |
| `hard_fp_striped_roof_g21so.png` | `FALSO` | G21-SO, 0.74 | Telhado listrado - falso positivo recorrente |
| `hard_fp_striped_roof_i5so.png` | `FALSO` | I5-SO, 0.71 | Mesmo padrão, telhado diferente - confirma que não é de um prédio só |
| `hard_fp_dirt_lot.png` | `FALSO` | G21-SO, 0.73 | Pátio de terra/carros, sem pintura |
| `hard_fp_vegetation.png` | `FALSO` | I24-SE, 0.30 | Vegetação rural pura, sem via por perto |

As 5 de `CROSSWALK` eram rotuladas `LINHA`/`OUTRO` pelos VLMs em algum
teste anterior (ver `scripts/detect/README.md`, "Conferimos
manualmente as 15 `LINHA`") - exatamente o erro que o few-shot tenta
corrigir. O telhado listrado é o falso positivo mais documentado do
projeto (`scripts/detect/README.md` confirma o mesmo padrão nos 3 tiles
urbanos); por isso tem 2 exemplos, de tiles diferentes.

Sem exemplo de `LINHA`/`INSCRICAO` reais ainda - não achei um caso
inequívoco nas 4 ortofotos. Adicionar quando aparecer um bom candidato.

## Estrutura do prompt importa mais que a quantidade

Testado no `Qwen3-VL-2B-Instruct-4bit`, 30 detecções de `G21-SO`
(memória do MLX ficou travada em 1,66GB em todos os casos, nenhum
travou a máquina):

| Estrutura | Referências | Resultado |
|---|---|---|
| Sem few-shot | 0 | 27 `LINHA`, 3 `INSCRICAO` |
| Bloco de texto único (1 turno, todas legendas juntas) | 2 | 28 `LINHA` - piorou |
| Bloco de texto único | 9 | 30 `LINHA` (100%) - colapsou |
| **Multi-turno** (1 exemplo por turno, resposta simulada) | 2 | 22 `LINHA`, 7 `FALSO`, 1 `CROSSWALK` |
| **Multi-turno** | 4 | 16 `LINHA`, 12 `FALSO`, 1 `CROSSWALK`, 1 `INSCRICAO` |
| **Multi-turno** | 9 | 4 `LINHA`, 24 `FALSO` - colapsou pro outro lado |

O modelo de 2B não aproveita bem várias legendas espremidas num
parágrafo só (piora). Em conversa multi-turno (`montar_mensagens()` em
`classificar_deteccoes_qwen.py`, 1 exemplo + resposta curta simulada
por turno) ele usa as classes de forma mais equilibrada - mas com 9
referências super-corrige e vira quase tudo `FALSO`, só trocando de
viés.

**Recomendação: `--referencias` entre 2 e 4, sempre multi-turno (já é o
padrão do script), nunca o conjunto inteiro de uma vez.**

## Limitação de recursos

Ver `docs/language_models/prevencao_vazamento_memoria_mlx.md` - cada
imagem de referência conta como mais uma imagem codificada por chamada
do VLM. O manifest tem 9 exemplos pra escolher, mas `--referencias N`
usa só os N primeiros - comece baixo numa amostra pequena (`--limite`)
antes de escalar.
