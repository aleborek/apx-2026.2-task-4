# Dataset de sinalização horizontal

Como o dataset está organizado, como usá-lo para treinar e revisar, e como acrescentar
tiles e classes. Instalação e uso geral do X-AnyLabeling e do Ultralytics estão em
[yolo_obb.md](yolo_obb.md); a origem dos dados do OSM, em [osm.md](osm.md).

## Conteúdo

O ponto de partida é o `dataset_ready/` do DAN058. Ele tem tiles de 256×256 RGB com a
máscara de arruamento (quadras em preto) e uma classe, `crosswalk`:

| Split | Com faixa (`positive`) | Sem faixa (`negative`) |
| :--- | :--- | :--- |
| `train` | 840 | 266 |
| `val` | 164 | 229 |

A validação é fixa: todos os experimentos são comparados nela, e nenhum tile novo de treino
pode tocar a área dela (os scripts do OSM já descartam esses tiles). Os outros datasets, em
`data/processed/`, partem do `dataset_ready/` ou acrescentam tiles a ele.

## Estrutura

Todo dataset segue o mesmo formato, com os nomes de pasta em inglês:

```
<dataset>/
├── data.yaml                          # Ultralytics: splits e nomes das classes
├── classes.txt                        # X-AnyLabeling: uma classe por linha, na ordem do id
├── images/{train,val}/<grupo>/x.tif   # ou .png
├── images/{train,val}/<grupo>/x.json  # X-AnyLabeling: para ver e revisar
└── labels/{train,val}/<grupo>/x.txt   # YOLO-OBB: para treinar
```

* **`<grupo>`** é `positive` (tile com ao menos uma caixa, de qualquer classe) ou
  `negative` (tile sem caixa). É opcional: os datasets gerados pelo enriquecimento põem tudo
  direto em `images/train/`.
* **`.txt`:** uma caixa por linha, `id x1 y1 x2 y2 x3 y3 x4 y4`, com as coordenadas
  normalizadas em [0, 1]. Tile negativo tem `.txt` vazio.
* **`.json`:** mesmo conteúdo, em pixels, com a forma `rotation` do X-AnyLabeling e o nome
  da classe em `label`. Pode guardar metadados que o `.txt` não tem, como a flag `revisado`
  e a origem da caixa em `attributes`.
* **Caixas dentro do tile:** quando a faixa é cortada pela borda, a caixa vira o retângulo
  alinhado aos eixos da parte que fica dentro (ver [osm.md](osm.md#recorte-às-bordas)).

Os dois formatos convivem porque cada ferramenta lê o seu. O Ultralytics só lê `labels/` e
ignora os JSON; o X-AnyLabeling só lê o JSON ao lado da imagem.

Em relação ao [yolo_obb.md](yolo_obb.md#pastas), que usa `train/images` e uma pasta
`xanylabeling/` à parte, aqui se mantém o layout do DAN058. Como o JSON fica ao lado da
imagem, as imagens não são duplicadas e a separação entre treino e validação já é a das
pastas.

### Classes

A lista `CLASSES` em `scripts/utils/dataset.py` é a única fonte dos nomes. A posição na
lista é o id gravado no `.txt`, e o `data.yaml` e o `classes.txt` gerados pelos scripts
saem dela. O `xanylabeling yolo` recusa um JSON com rótulo fora da lista, para que um nome
digitado errado não vire outra classe em silêncio.

## Como usar

### Ver e editar no X-AnyLabeling

`File -> Open Dir` em `images/<split>/<grupo>`, por exemplo `dataset_ready/images/train/positive`.
As caixas aparecem direto, sem importar nada. Depois de editar e salvar, regenere os `.txt`
e confira:

```bash
python -m scripts.utils.xanylabeling yolo dataset_ready       # JSON -> .txt
python -m scripts.utils.xanylabeling verificar dataset_ready  # JSON e .txt batem?
```

Se um dataset só tiver `.txt` (por exemplo, labels exportados por outra ferramenta), gere os
JSON antes de abrir:

```bash
python -m scripts.utils.xanylabeling json <dataset>   # não sobrescreve JSON existentes sem --forcar
```

### Treinar e avaliar

```bash
# dataset enriquecido 6× (flips, rotações e uma variante de iluminação por tile)
python -m scripts.transformacao.enriquecer_dataset --nome crosswalk_enriquecido
python -m scripts.transformacao.visualizar_labels --n 6   # conferir as caixas nas variantes

python -m scripts.treino.treinar --data data/processed/crosswalk_enriquecido/data.yaml \
    --name meu_run --model yolo26n-obb.pt --set optimizer=AdamW lr0=0.002
python -m scripts.treino.avaliar runs/obb/meu_run/weights/best.pt
python -m scripts.treino.prever runs/obb/meu_run/weights/best.pt --n 12
```

O `enriquecer_dataset` grava em `data/processed/<nome>/`. A validação é sempre a do
`dataset_ready/`, por symlink. Com `--origens`, ele junta vários datasets no treino:

```bash
python -m scripts.transformacao.enriquecer_dataset --nome crosswalk_atual_rec \
    --origens dataset_ready data/processed/crosswalk_osm_revisado
```

A configuração recomendada (modelo, otimizador, número de iterações) está em
[analise_deteccao_faixas.md](analise_deteccao_faixas.md).

## Como popular

Tile novo entra num dataset próprio em `data/processed/<nome>/`, com a estrutura acima, e
vai para o treino via `enriquecer_dataset --origens`. O `dataset_ready/` fica como está,
exceto para correções de rótulo.

### Anotando à mão

1. Coloque os tiles (256×256, com a máscara de arruamento) em
   `data/processed/<nome>/images/train/`.
2. Anote no X-AnyLabeling com `Create Rotation` (`O`), usando exatamente os nomes de
   `CLASSES`. Salve também os tiles sem nada, para que virem negativos.
3. Mova cada tile para `positive/` ou `negative/` e gere os labels:

   ```bash
   python -m scripts.utils.xanylabeling yolo data/processed/<nome>
   python -m scripts.utils.xanylabeling verificar data/processed/<nome>
   ```

4. Crie o `data.yaml` e o `classes.txt` com `escrever_yaml` (`scripts/utils/dataset.py`) e
   junte ao treino com `--origens`.

### Pré-anotação pelo OSM

O OSM indica onde há faixa e o modelo atual desenha a caixa; uma pessoa só confirma e
ajusta. Os detalhes e as taxas de acerto de cada origem estão em [osm.md](osm.md).

```bash
python -m scripts.osm.extrair_osm                                      # travessias do OSM
python -m scripts.osm.dataset_osm --ortofotos $ORTOFOTOS --arruamento $ARRUAMENTO --folhas H10 H11
python -m scripts.osm.negativos_osm --ortofotos $ORTOFOTOS --arruamento $ARRUAMENTO --pesos best.pt
python -m scripts.osm.revisao_xanylabeling exportar --pesos best.pt   # pacote para revisar
# revisão no X-AnyLabeling (fluxo em osm.md), depois:
python -m scripts.osm.revisao_xanylabeling recortar
python -m scripts.osm.revisao_xanylabeling importar --entrada data/processed/revisao_osm_recortada
```

O `importar` grava `data/processed/crosswalk_osm_revisado/` já no formato deste documento.
O pacote de revisão (`revisao_osm/`, com `crossings/` e `negatives/`) é só de trabalho e não
é um dataset.

### Nova classe

1. Acrescente o nome ao **final** de `CLASSES`. Inserir no meio muda os ids das classes que
   já existem e invalida os `.txt` atuais.
2. Regenere `data.yaml` e `classes.txt` de cada dataset (`escrever_yaml`). No
   `dataset_ready/`, atualize os dois à mão.
3. Anote a nova classe **em todos os tiles do dataset**, inclusive os já anotados com outras
   classes. Um tile do DAN058 com uma linha de retenção não anotada ensina ao modelo que
   aquilo é fundo. Se não der para anotar tudo, use um dataset separado só com tiles
   completos.
4. Para achar candidatos, o OSM ajuda em algumas classes (semáforos e placas de pare para
   linhas de retenção; ver [osm.md](osm.md#outros-usos-do-osm)) com o mesmo fluxo de
   pré-anotação.
5. Revise os grupos: um tile antes `negative` que recebe uma caixa nova passa para
   `positive`.

Já funcionam com várias classes:

* `treinar`, que lê as classes do `data.yaml`;
* `enriquecer_dataset`, que mantém o id de cada caixa nas variantes;
* `xanylabeling`.

Ainda tratam tudo como `crosswalk`:

* a pré-anotação do OSM;
* o `importar` da revisão;
* a métrica por tile do `avaliar` ("o tile tem alguma caixa?").
