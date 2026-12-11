# Dataset de sinalização (5 classes)

Dataset em YOLO-OBB montado a partir das 16 folhas de ortofoto anotadas e revisadas pela equipe
no X-AnyLabeling.

## Classes

| Id | Código | Sinalização |
| ---: | :--- | :--- |
| 0 | `ftp-1` | Faixa de travessia de pedestres, tipo zebrada |
| 1 | `mac` | Marcação de área de conflito |
| 2 | `mae` | Marcação de área de cruzamento com faixa exclusiva |
| 3 | `mcc` | Marcação de cruzamento rodocicloviário |
| 4 | `pare` | Inscrição PARE |

Os critérios de cada classe estão em [classes_sinalizacao.md](classes_sinalizacao.md).

## Origem

Os tiles têm 500 px, com passo de 372 px, o que dá 128 px de sobreposição entre vizinhos. O nome
de cada tile termina com a linha e a coluna, em pixels, dentro da folha.

```
tiles_mask_filter/
├── README.md          # seção "Revisão" com as folhas já revisadas (- [x] F14-NE)
├── F14-NE/            # tiles com marca: x.tif + x.json (X-AnyLabeling, shape_type rotation)
├── ...
└── no/
    ├── F14-NE/        # tiles sem marca: x.tif
    └── ...
```

Só entram as folhas marcadas na seção "Revisão" do README, ou as passadas em `--folhas`. As
anotações que não têm 4 pontos são ignoradas.

## Divisão em treino, validação e teste

1. **Por blocos espaciais.** Como os tiles se sobrepõem, a divisão tile a tile colocaria a
   mesma faixa no treino e no teste. Os tiles são agrupados em blocos de 8 × 8 (cerca de
   250 × 250 m), e cada bloco vai inteiro para um split.
2. **Sorteio equilibrado.** Os blocos são sorteados 15 mil vezes para cada uma das 6 sementes.
   Fica a divisão mais próxima de 70/15/15 em cada classe, nos tiles com marca e no total de
   tiles. `ftp-1` e os tiles com marca pesam mais no custo. Entre as sementes, o desempate
   favorece a que descarta menos `ftp-1` na regra 3.
3. **Descarte na fronteira.** Um tile sai do dataset quando a faixa que ele divide com um
   vizinho de split de maior prioridade (teste > validação > treino) contém alguma caixa, dele
   ou do vizinho.
4. **Caixas fora da imagem.** As caixas com vértices fora do tile são encaixadas mantendo o
   ângulo, com `scripts/utils/fora_dos_limites.py`. Só o tamanho muda, e a correção é feita
   apenas na cópia do dataset. Caixas sem nenhuma parte dentro da imagem são removidas.

## Resultado (16 folhas)

| Split | Tiles | Com marca | ftp-1 | mac | mae | mcc | pare |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Treino | 2.968 | 668 | 1.007 | 182 | 36 | 37 | 163 |
| Validação | 613 | 131 | 229 | 47 | 10 | 8 | 35 |
| Teste | 576 | 121 | 208 | 45 | 10 | 6 | 32 |
| **Total** | **4.157** | **920** | **1.444** | **274** | **56** | **51** | **230** |

60 tiles foram descartados na fronteira. `mae` e `mcc` têm poucos exemplos, por isso o primeiro
detector foi treinado só com `ftp-1`, `mac` e `pare`.

## Saída

```
dataset_sinalizacao/
├── images/{train,val,test}/{positive,negative}/x.tif (+ x.json nos positivos)
├── labels/{train,val,test}/{positive,negative}/x.txt
├── data.yaml
├── classes.txt
└── split.json
```

O `split.json` guarda os parâmetros (folhas, bloco, alvo, semente escolhida e custo), o resumo
por split e, para cada tile, o split, o bloco, se é positivo e, quando ele é descartado, o
vizinho e de quem é a caixa na sobreposição.

## Como rodar

```bash
pip install -r requirements.txt
python -m scripts.transformacao.montar_dataset --origem <pasta tiles_mask_filter> --saida dataset_sinalizacao
```

| Opção | Padrão | Uso |
| :--- | :--- | :--- |
| `--folhas` | as do README | folhas a incluir |
| `--bloco` | 8 | lado do bloco, em tiles |
| `--val` / `--test` | 0.15 / 0.15 | fração alvo de cada split |
| `--seeds` / `--iters` | 6 / 15000 | sementes e sorteios por semente |

Para conferir ou corrigir caixas fora da imagem em outra pasta:

```bash
python -m scripts.utils.fora_dos_limites <pasta>              # só lista
python -m scripts.utils.fora_dos_limites <pasta> --corrigir   # grava nos JSON
```

Os tiles e o dataset não ficam no repositório.
