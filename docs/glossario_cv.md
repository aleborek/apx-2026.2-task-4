# Glossário de Visão Computacional e Machine Learning

Este glossário tem como objetivo agregar e relacionar de forma simples os
principais conceitos relacionados à visão computacional moderna e Machine
Learning, possibilitando consultas rápidas e aprendizado.

## Inteligência Artificial
Inteligência Artificial (Artificial Intelligence), sigla IA ou AI, é um campo
amplo que estuda a criação de tecnologias para permitir que computadores
realizem tarefas normalmente associadas à inteligência humana.

## Machine Learning
Machine Learning (Aprendizado de Máquina), sigla ML, é um subcampo da
[IA](#inteligência-artificial) focado em ensinar máquinas a reconhecer
padrões em dados de forma autônoma e se aprimorar, sem uma programação
explícita.

Uma parte dos algoritmos de ML utiliza [Redes Reurais](#redes-neurais).

## Redes Neurais
Uma Rede Neural (Neural Network) ou Rede Neural Artificial, sigla NN ou ANN,
é um modelo computacional inspirado pelas redes neurais biológicas.

### Redes Neurais Profundas
Uma Rede Neural Profunda (Deep Neural Network), sigla DNN, é uma Rede Neural
que possui múltiplas camadas.

## Deep Learning
Deep Learning (Aprendizado profundo) é um tipo de
[Machine Learning](#machine-learning) que utiliza
[Redes Neurais Profundas](#redes-neurais-profundas).

## Dataset
Um Dataset é um conjunto de dados.

No contexto de [ML](#machine-learning), esses
dados podem ser categorizados em classes utilizando Labels (rótulos),
criando os chamados [Metadados](#metadados).
Esse proceso é chamado de Anotação de Dados (Data Annotation).

### Tipos
Normalmente se classifica os Datasets em:
- Estruturados
- Não estruturados
- Semiestruturados

## Metadados
Metadados (Metadata) são dados sobre outros dados.

## Treinamento
O treinamento de um modelo de [ML](#machine-learning) é o processo de ensiná-los
a partir de [Datasets](#dataset) para poderem fazer predições sobre novos dados.
Nesse processo, para melhorar a acurácia, os engenheiros precisam o modelo com
dados e realizar ajustes.

## Algoritmo
Em termos matemáticos, um algoritmo pode ser considerado uma equação com
múltiplos [parâmetros](#parâmetros) inicialmente indefinidos.

Os algoritmos de ML variam entre abordagens tradicionais (como regressão linear
e árvores de decisão) e abordagens de Deep Learning (como as redes neurais).

## Parâmetros
Os parâmetros de um algoritmo de ML se dividem em pesos (weights)
e vieses (biases).

## Modelo
Um modelo de [ML](#machine-learning) é um tipo de modelo matemático, que após
ser treinado sobre um [Dataset](#dataset) é capaz de realizar previsões ou
classificações de novos dados.

Para construir um modelo, parte-se de um algoritmo ou um conjunto de
algoritmos, combinados com os dados de treinamento, e o resultado é o
conjunto de algoritmos com seus parâmetros definidos (com base nos dados).

Como em alguns casos o modelo usa apenas um algoritmo, os dois termos
(modelo e algoritmo) são às vezes utilizados como sinônimos, mas o modelo em
si é o resultado do treinamento.

### Modelo pré-treinado
Um modelo pré-treinado (Pretrained Model) é um modelo que é disponibilizado
aos usuários após já ter sido treinado sobre um determinado [Dataset](#dataset).
Assim, ele pode ser utilizado em diversos contextos sem que os usuários finais
precisem treiná-lo a partir do zero.

### Modelo de linguagem natural
Um modelo de linguagem natural (ou modelo de linguagem) é um modelo que é capaz
de processar [linguagem natural](#linguagem-natural).

#### Large language model (LLM)
Large Language Model é a forma mais avançada de modelos de linguagem
natural atualmente. LLMs são caracterizados por terem sido treinados
em uma enorme quantidade de dados, resultando em modelos com enormes
quantidades de parâmetros. Eles utilizam redes neurais.

#### Vision Language Model
Vision Language Model (VLM) é um modelo construido combinando uma LLM com
a capacidade de interpretar e gerar imagens, estendendo as capacidade de uma
LLM comum.

#### Multimodal LLM (MLLM)
Multimodal LLM é uma LLM que é capaz de processar múltiplos tipos
(ou modalidades) de dados, como texto, imagens e audio.

## Linguagem natural
Uma linguagem (ou língua) natural é uma linguagem desenvolvida naturalmente
pelo ser humano.

## Visão Computacional
Visão Computacional (Computer Vision), sigla CV, é um
subcampo da [IA](#inteligência-artificial) que estuda métodos computacionais
para extração de informações úteis de imagens e vídeos, possibilitando um
entendimento de seu conteúdo.

### Exemplos de aplicações
- Detecção de objetos
- Reconhecimento facial
- Captura de movimento
- Reconhecimento de caracteres (OCR)
- Segmentação de objetos
- Reconstrução 3D

### Desenvolvimento histórico

Atualmente, o uso de técnicas de [ML](#machine-learning)
(especialmente [Deep Learning](#deep-learning))
vem impulsionando muito o desenvolvimento da área, aliado à crescente
quantidade de dados categorizados e ao crescente poder de processamento.

Abaixo estão alguns trechos interessantes do [Livro] "Computer Vision: Algorithms
and Applications, 2nd ed." de Richard Szeliski sobre o desenvolvimento da
visão computacional nos últimos anos:
```
2000s.
(...)
    The most notable trend from this decade, which has by now completely taken over visual
recognition and most other aspects of computer vision, was the application of sophisticated
machine learning techniques to computer vision problems. This trend
coincided with the increased availability of immense quantities of partially labeled data on
the internet, as well as significant increases in computational power, which makes it more
feasible to learn object categories without the use of careful human supervision.
```
```
2010s.
    The trend towards using large labeled (and also self-supervised) datasets to develop
machine learning algorithms became a tidal wave that totally revolutionized the development
of image recognition algorithms as well as other applications, such as denoising and optical
flow, which previously used Bayesian and global optimization techniques.
    This trend was enabled by the development of high-quality large-scale annotated datasets
such as ImageNet (Deng, Dong et al. 2009; Russakovsky, Deng et al. 2015), Microsoft COCO
(Common Objects in Context) (Lin, Maire et al. 2014), and LVIS (Gupta, Dollár, and Gir-
shick 2019). These datasets provided not only reliable metrics for tracking the progress of
recognition and semantic segmentation algorithms, but more importantly, sufficient labeled
data to develop complete solutions based on machine learning.
    Another major trend was the dramatic increase in computational power available from
the development of general purpose (data-parallel) algorithms on graphical processing units
(GPGPU). The breakthrough SuperVision (“AlexNet”) deep neural network (Figure 1.11a;
Krizhevsky, Sutskever, and Hinton 2012), which was the first neural network to win the
yearly ImageNet large-scale visual recognition challenge, relied on GPU training, as well
as a number of technical advances, for its dramatic performance. After the publication of
this paper, progress in using deep convolutional architectures accelerated dramatically, to the
point where they are now the only architecture considered for recognition and semantic seg-
mentation tasks (Figure 1.11b), as well as the preferred architecture for many other vision
tasks (Chapter 5; LeCun, Bengio, and Hinton 2015), including optical flow (Sun, Yang et al.
2018), denoising, and monocular depth inference (Li, Dekel et al. 2019).
    Large datasets and GPU architectures, coupled with the rapid dissemination of ideas
through timely publications on arXiv as well as the development of languages for deep learn-
ing and the open sourcing of neural network models, all contributed to an explosive growth
in this area, both in rapid advances and capabilities, and also in the sheer number of publica-
tions and researchers now working on these topics.
(...)
```

### Exemplo
#### Detecção de objetos com Darknet/YOLO a partir do dataset COCO
- Darknet: framework de rede neural escrito em C, tradicionalmente utilizado para
implementar algoritmos da família YOLO. Atualmente vem sendo substituído por
frameworks para Python, como PyTorch e TensorFlow, que permitem uma maior
customização e integração com outras ferramentas.
- YOLO (You Only Look Once): uma popular família de algoritmos para detecção de
objetos.
- COCO: Um dataset popular de grande escala, com diversas classes.
- yolov3.cfg: um arquivo de configuração que especifica a arquitetura do YOLO v3.
- yolov3.weights: arquivo com parâmetros (pré-treinados no COCO).
- coco.data: arquivo de texto que dentro dele possui uma referência para o
arquivo coco.names, que for sua vez contém uma lista das classes do COCO.

Uma detecção simples de objetos se dá pelo comando:
```
$ darknet detect yolov3.cfg yolov3.weights <image.jpg>
```
que é um atalho interno para:
```
$ darknet detector test coco.data yolov3.cfg yolov3.weights <image.jpg>
```

## Referências
- [Visão Computacional: O Roteiro de Estudos Definitivo (2026)](https://youtu.be/PCU8r1jwQvE)
- [Computer Vision: Algorithms and Applications, 2nd ed.]([https://szeliski.org/Book/])
- [pyimageseatch](https://pyimagesearch.com/)
- [Machine learning - Wikipedia](https://en.wikipedia.org/wiki/Machine_learning)
- [What is a Dataset? - IBM](https://www.ibm.com/think/topics/dataset)
- [What is a Machine Learning? - IBM](https://www.ibm.com/think/topics/machine-learning)
- [What is model training?](https://www.ibm.com/think/topics/model-training)
- [What is a multimodal LLM (MLLM)?](https://www.ibm.com/think/topics/multimodal-llm)
- [What Is AI Model Training & Why Is It Important? - Oracle](https://www.oracle.com/artificial-intelligence/ai-model-training/)
- [What Is AI? Learn About Artificial Intelligence - Oracle](https://www.oracle.com/artificial-intelligence/what-is-ai/)
- [Machine Learning Glossary - Google for Developers](https://developers.google.com/machine-learning/glossary)
- [What Are Vision Language Models - NVIDIA](https://www.nvidia.com/en-us/glossary/vision-language-models/)

[Livro]: https://szeliski.org/Book/