# YOLO com OBB

Neste documento é descrito como treinar modelos YOLO da Ultralytics com OBBs.

## OBB

Uma Bounding Box (caixa delimitadora) é um retângulo dentro de uma imagem usado
para delimitar um objeto dentro de uma imagem, tanto na fase de
anotação do treinamento quanto pelo YOLO na detecção. Porém, Bounding Boxes
tradicionais não possuem rotação, o que é pouco adequado para o projetos como
este. Elas normalmente são representadas como:
```
class center_x, center_y, width, height
```

Para solucionar este problema, existe a OBB (Oriented Bounding Box), que é
um tipo de caixa delimitadora com rotação, permitindo delimitar com mais
precisão os objetos. Existem diversas formas de representá-la, sendo que a
mais comum é a que contém as coordenadas dos 4 pontos do retângulo:
```
class x1, y1, x2, y2, x3, y3, x4, y4
```

## Pastas

Para realizar um treinamento, é necessário utilizar uma organização mínima
de pastas. Nos exemplos abaixo, assume-se que o dataset se chama "my_dataset_obb",
<base_dir> é a pasta raíz de trabalho. Exemplo de conteúdo da pasta de trabalho:

``` sh
$ ls
my_dataset_obb/
runs/
.venv/
detect.py
my_dataset_obb.yaml
train.py
yolo26n-obb.pt
yolo26x-obb.pt
```

### Dataset

Um arquivo .yaml descreve o dataset, e é lido posteriormente pelo
[script de treinamento](#treinamento).

``` sh
$ cat my_dataset_obb.yaml
path: <base_dir>/my_dataset_obb
train: train
val: val

names:
 0: ciclovia
 1: pare
 2: pedestre
 3: seta
```

Na pasta my_dataset_obb/ usa-se um arquivo classes.txt contentdo as classes na
mesma ordem em que estão no .yaml, para que o programa de anotação crie as OBBs
usando os números corretos para cada classe (0, 1, 2, ...):

``` sh
$ cat my_dataset_obb/classes.txt
ciclovia
pare
pedestre
seta
```

Dentro de my_dataset_obb/ é recomendado criar uma pasta separada xanylabeling/
(ou com qualquer outro nome) para manter todas imagens que serão
[anotadas com o programa X-AnyLabeling](#anotação). É esta pasta que deve ser aberta com o programa, que
cria um JSON para cada uma para uso interno.

No momento de exportação das anotações, será criado um arquivo .txt para cada
imagem, contendo as OBBs. É importante observar se o programa avisa que há
caixas com partes fora da imagem, caso em que será preciso corrigir.

Após isso, é preciso separar manualmente entre pastas
separar manualmente entre as pastas train/ e val/ (de treinamento e validação).


``` sh
$ tree my_dataset_obb/
my_dataset_obb/
├── train/
│   ├── images/
│   │   ├── 1.tif
│   │   ├── 2.tif
│   │   └── 3.tif
│   └── labels/
│       ├── 1.txt
│       ├── 2.txt
│       └── 3.txt
├── val/
│   ├── images/
│   │   ├── 4.tif
│   │   └── 5.tif
│   └── labels/
│       ├── 4.txt
│       └── 5.txt
├── xanylabeling/
│   ├── 1.json
│   ├── 1.tif
│   ├── 2.json
│   ├── 2.tif
│   ├── 3.json
│   ├── 3.tif
│   ├── 4.json
│   ├── 4.tif
│   ├── 5.json
│   └── 5.tif
└── classes.txt
```

Ao contrário do X-AnyLabeling, o programa AnyLabeling permite uma separação
automática entre imagens de treinamento e validação na exportação, mas este
não suporta OBBs.

### Modelo

A pasta run/ é criada automaticamente durante momento do treinamento, sendo
que "my_train_obb" e "my_model_obb_v0" são especificados no
[script de treinamento](#treinamento).
Dentro da pasta há o arquivo best.pt para ser usado na [detecção](#detecção).

``` sh
$ tree runs/
runs/
└── obb/
   ├── my_train_obb/
   │   └── my_model_obb_v0/
   │       ├── weights/
   │       │   ├── best.onnx
   │       │   ├── best.pt
   │       │   └── last.pt
   │       ├── args.yaml
   │       ├── BoxF1_curve.png
   │       ├── BoxP_curve.png
   │       ├── BoxPR_curve.png
   │       ├── BoxR_curve.png
   │       ├── confusion_matrix_normalized.png
   │       ├── confusion_matrix.png
   │       ├── labels.jpg
   │       ├── results.csv
   │       ├── results.png
   │       ├── train_batch0.jpg
   │       ├── train_batch1.jpg
   │       ├── train_batch2.jpg
   │       ├── train_batch90.jpg
   │       ├── train_batch91.jpg
   │       ├── train_batch92.jpg
   │       ├── val_batch0_labels.jpg
   │       └── val_batch0_pred.jpg
   ├── train/
   │   ├── weights/
   │   ├── args.yaml
   │   ├── labels.jpg
   │   └── train_batch0.jpg
   ├── val/
   │   ├── BoxF1_curve.png
   │   ├── BoxP_curve.png
   │   ├── BoxPR_curve.png
   │   ├── BoxR_curve.png
   │   ├── confusion_matrix_normalized.png
   │   ├── confusion_matrix.png
   │   ├── val_batch0_labels.jpg
   │   └── val_batch0_pred.jpg
   └── val-2/
       ├── BoxF1_curve.png
       ├── BoxP_curve.png
       ├── BoxPR_curve.png
       ├── BoxR_curve.png
       ├── confusion_matrix_normalized.png
       ├── confusion_matrix.png
       ├── val_batch0_labels.jpg
       └── val_batch0_pred.jpg
```

## Anotação

Para anotar um dataset com OBBs, a ferramenta recomendada é a X-AnyLabeling.

### Instalação

``` sh
(.venv) $ pip install "x-anylabeling-cvhub[cpu]"
```
A instalação também pode ser feita com suporte ao CUDA. Para isso ver as
instruções no [GitHub] do programa.

### Abrir programa

``` sh
(.venv) $ xanylabeling
```

> Aviso:
O X-AnyLabeling possui por padrão um limite de tamanho de imagem a ser aberta,
que na versão 4.1.0, por exemplo, é de 256 MB. Mas isso pode ser contornado
atribuindo um novo valor limite (em MB) à variável de ambiente
`QT_IMAGEIO_MAXALLOC`. Por exemplo, para definir o limite de 300 MB:

``` sh
(.venv) $ QT_IMAGEIO_MAXALLOC=300 xanylabeling
```

ou

``` sh
(.venv) $ export QT_IMAGEIO_MAXALLOC=300
(.venv) $ xanylabeling
```

### Abrir pasta com imagens

Abrir uma pasta com imagens permite realizar múltiplas anotações e revisões
em um mesmo espaço de trabalho:

```
Menu -> File -> Open Dir -> <dir>
```

### Criar OBB

```
Menu -> Edit -> Create Rotation (O)
-> preencher o primeiro campo (Enter object label) com o nome da classe
```

Opcionalmente, o campo de texto `Label description` pode ser preenchido com,
por exemplo, uma descrição da anotação, uma observação, ou o nome do autor.

É possível modificar uma caixa criada clicando duas vezes sobre ela ou com
`botão direito -> Edit Label (Ctrl+E)`.

Na fase de revisão, é possível navegar rapidamente pelas imagens com os atalhos
`A` e `D` do teclado.

### JSON

Após criar/modificar caixas, um arquivo JSON é automaticamente criado/modificado
na mesma pasta da imagem anotada (e com o mesmo nome). Nele, ficam contidas
todas as informações das caixas.

### Auto Use Last Label

A seguinte configuração pode ser desmarcada para evitar a criação de caixas com
a classe errada, de forma a sempre abrir o diálogo para escolher a classe em vez
de selecionar automaticamente a última classe usada:

```
Menu -> Edit -> Auto Use Last Label (Ctrl+Y)
```

### Mark as Checked

Uma imagem pode ser marcada com um "check" clicando com o botão direito em
qualquer local da imagem e marcando a opção `Mark as Checked (Ctrl+Alt+K)`.

Isso pode ser útil para, por exemplo, marcar a imagem como revisada.

### Exportar

A exportação das anotações em `.txt` ocorre na fase de separação do dataset, para
ser lido no treinamento do YOLO:

``` sh
Menu -> Export -> YOLO OBB
-> Classes file: my_dataset_obb/classes.txt
-> Export path: my_dataset_obb/labels
```

Um exemplo de conteúdo de arquivos train/labels/*.txt:

``` sh
$ cat train/labels/1.txt
2 0.5476 0.2374 0.7074 0.3286 0.6590 0.4134 0.4992 0.3222
0 0.4835 0.3173 0.6695 0.4215 0.6350 0.4830 0.4491 0.3788
2 0.2774 0.6682 0.4036 0.7488 0.3513 0.8308 0.2251 0.7502
2 0.5156 0.7131 0.6333 0.5239 0.7131 0.5735 0.5954 0.7628
0 0.1923 0.5298 0.3387 0.3344 0.3902 0.3729 0.2438 0.5683
```

O X-AnyLabeling ainda possui o menu ``Train -> Ultralytics``, onde podem ser
feitos treinamentos e detecções usando uma interface gráfica. Mas usar scripts
é o mais indicado.

## Ultralytics YOLO

Nos exemplos mostrados em seguida, é utilizado o modelo YOLO mais recente da
Ultralytics (YOLO26). Para isso, a biblioteca da própria Ultralytics facilita
bastante o desenvolvimento, sendo que ela utiliza por baixo o PyTorch.

### Modelos

Os modelos YOLO padrão da Ultralytics possuem sufixos que indicam o seu tamanho,
e são pré-treinados. Por exemplo, os variações do YOLO26 estão disponíveis:
- yolo26n (nano)
- yolo26s (small)
- yolo26m (medium)
- yolo26l (large)
- yolo26x (extra large)

Para o uso com OBBs, é preciso utilizar os com sufixo "-obb":
- yolo26n-obb
- yolo26s-obb
- yolo26m-obb
- yolo26l-obb
- yolo26x-obb

Os modelos são baixado em um arquivo .pt, que é o formato de arquivo padrão do
PyTorch. Os scripts usando a biblioteca da Ultralytics baixam automaticamente
esses quando se tenta utilizar um modelo.

### Instalação

``` sh
(.venv) $ pip install ultralytics
```

### Treinamento

Exemplo de script simples de treinamento:

``` python
from ultralytics import YOLO

# Load a pretrained model
model = YOLO("yolo26n-obb.pt")

# Train the model
train_results = model.train(
   data="my_dataset_obb.yaml",
   epochs=100,
   imgsz=640,
   device="cpu",
   project="my_train_obb",
   name="my_model_obb_v0",
)

# Evaluate the model's performance on the validation set
metrics = model.val()

# Export the model to ONNX format for deployment
path = model.export(format="onnx")
```

Nota-se que inicialmente é carregado um modelo pré-treinado para auxiliar
o treinamento, sendo que utilizar um modelo grande exige uma máquina
com mais recursos.

### Detecção

Exemplo de script simples para detectar objetos usando o modelo treinado:

``` python
from ultralytics import YOLO

# Load a pretrained model
model = YOLO("runs/obb/my_train_obb/my_model_obb_v0/weights/best.pt")

# Run inference
results = model.predict(
    "../imgs/1.png"
    conf=0.10,
    agnostic_nms=True,
    iou=0.55,
)
results[0].show()  # display results
```

## Links

- [Models - Ultralytics](https://docs.ultralytics.com/models)
- [Bounding Box - Ultralytics](https://www.ultralytics.com/glossary/bounding-box)
- [Datasets - Ultralytics](https://docs.ultralytics.com/datasets/obb)
- [OBB - Ultralytics](https://docs.ultralytics.com/tasks/obb)
- [X-AnyLabeling GitHub](https://github.com/CVHub520/X-AnyLabeling)

[GitHub]: https://github.com/CVHub520/X-AnyLabeling/blob/main/docs/en/get_started.md#121-pip-installation
