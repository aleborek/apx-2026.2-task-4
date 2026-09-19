# Uso de modelos de linguagem para identificação de sinalização horizontal

Documento de referência sobre a viabilidade de usar modelos de linguagem na
identificação de sinalização horizontal a partir de ortofotos. Responde ao
issue aberto por Omar El Laden e resume o que levantamos durante a análise.

Data: setembro de 2026.

## Do que se trata

O issue propôs avaliar se modelos de linguagem ajudam a identificar os
elementos de sinalização (faixas de pedestre, setas, linhas de retenção,
áreas zebradas, etc.), de forma complementar aos métodos tradicionais de
visão computacional. A ideia levantada foi usar algo como a API do Gemini,
com um prompt por imagem dentro de um script. A pergunta era se isso compensa.

Aqui "modelo de linguagem" quer dizer, na prática, modelo multimodal: aquele
que recebe a imagem junto com um texto e responde em texto. É o tipo que
consegue "olhar" a imagem, diferente de um modelo que só lê e escreve texto.

## Conclusão

Vale a pena, mas não para o que se imagina de primeira.

Esses modelos são bons na parte de interpretação: classificar um recorte que
já foi encontrado, dizer se é faixa ou seta, ler o que está escrito numa
inscrição, avaliar se a pintura está desgastada. O que eles não fazem bem é
encontrar e localizar a sinalização na ortofoto com precisão. Entendem o
conteúdo, mas erram na posição exata, ainda mais com objeto pequeno visto de
cima, que é o nosso caso.

Resumindo, eles não substituem o detector. Entram depois dele, para dar sentido
ao que o detector achou.

## Modelos

Uma ressalva antes de tudo: nem todo modelo conhecido enxerga imagem, e os que
enxergam variam bastante na qualidade. O que existe hoje dá para separar em três
grupos.

Os pagos por API são o Gemini, o DeepSeek e o Grok. O Gemini é o mais capaz em
localizar objeto e também classifica bem. O DeepSeek pede atenção para não gerar
confusão: o modelo famoso, o de texto, não vê imagem nenhuma; quem vê é a versão
de visão (VL2 / V4-Flash-visão), que é aberta e pode rodar no nosso servidor, e
serve bem para classificar e ler recorte. O Grok tem visão, mas fraca para esse
tipo de trabalho. GPT e Claude entram na mesma categoria do Grok aqui: bons para
descrever um recorte, ruins para localizar.

Os abertos de uso geral são os mais interessantes para nós, porque rodam local e
não cobram por imagem. O Qwen3-VL (Alibaba) é hoje o mais forte entre os abertos,
com boa leitura de texto (OCR) e boa localização, e vem em vários tamanhos,
incluindo um de 4 bilhões de parâmetros que roda em máquina modesta; é o primeiro
que eu testaria. O InternVL3.5 (OpenGVLab) tem qualidade de ponta e licença livre
(MIT), com uma versão que ativa só parte do modelo de cada vez e fica leve de
rodar. Pixtral (Mistral) e Llama (Meta) são outras opções abertas conhecidas.
Para computador fraco existem os pequenos: MiniCPM-V, SmolVLM e Moondream.

Os feitos para imagem aérea são treinados só em imagem de cima, de satélite e
aérea, como o GeoChat, o EarthDial, o VHM e o Falcon, e todos são abertos. Em
teoria seriam perfeitos, mas foram treinados sobretudo em imagem de satélite de
baixa resolução e em tarefas de cena inteira (tipo de uso do solo, prédio,
avião). A nossa ortofoto é de 30 cm por pixel, com pintura fina no chão, um nível
de detalhe bem diferente do que esses modelos viram. Então "ser de imagem aérea"
não garante que vá bem na nossa sinalização, e pode até ir pior que um Qwen3-VL
atual. Vale testar, mas sem contar com eles de antemão.

Resumo de todos, com o custo por imagem. O detalhe de preço por token dos pagos
está na seção de custos; os abertos, incluindo os de imagem aérea, custam zero
por imagem rodando no nosso próprio computador.

- Gemini (geral, API paga, custo por token): o mais capaz em localizar; também
  classifica bem.
- DeepSeek na versão de visão (geral, API paga, custo por token): o modelo de
  texto não vê imagem; a versão de visão vê, e é aberta.
- Grok (geral, API paga, custo por token): visão fraca; serve no máximo para
  descrever.
- Qwen3-VL (geral, aberto, zero por imagem rodando local): melhor aposta aberta;
  OCR e localização bons; tem versão pequena.
- InternVL3.5 (geral, aberto, zero por imagem rodando local): alta qualidade;
  licença MIT; versão leve de rodar.
- Pixtral e Llama (geral, abertos, zero por imagem rodando local): alternativas
  abertas conhecidas.
- MiniCPM-V, SmolVLM e Moondream (gerais, pequenos, abertos, zero por imagem
  rodando local): para hardware fraco.
- GeoChat, EarthDial, VHM e Falcon (imagem aérea, abertos, zero por imagem
  rodando local): feitos para satélite de baixa resolução; testar com cautela.

Se uma das classes for a inscrição cicloviária, que é basicamente texto no chão,
o Qwen3-VL já lê texto bem. Se precisar de mais precisão nisso, dá para usar um
modelo dedicado só a leitura de texto (OCR).

## Custos

Os modelos pagos de nuvem cobram por "token", que é um pedaço de texto. A imagem
que a gente manda também é convertida em tokens e cobrada como entrada. Na
prática, mandar um recorte pequeno de sinalização custa uma fração de centavo. O
problema aparece na escala: multiplicando pela cidade inteira a conta cresce, e
por isso a regra é chamar o modelo só nos recortes que o detector já separou,
nunca na ortofoto toda.

Os preços mudam com frequência. A lista abaixo é de setembro de 2026 e precisa
ser reconferida antes de fechar orçamento. Valores em dólar, por milhão de
tokens, no formato entrada / saída.

- Gemini 2.5 Flash-Lite: 0,10 / 0,40. O mais barato hoje, mas será desligado em
  outubro de 2026.
- Gemini 3.5 Flash-Lite: 0,30 / 2,50. Substituto do anterior.
- DeepSeek V4-Flash (visão): 0,22 / 0,66. Visão ainda experimental; a imagem
  conta como entrada.
- Grok 4 Fast: 0,20 / 0,50. Visão fraca, como já dito acima.
- Qualquer modelo aberto rodando localmente: 0 / 0 por imagem. Vale para
  Qwen-VL, InternVL, Pixtral e também os de imagem aérea (GeoChat e afins).

Se o objetivo é gastar o mínimo possível, o mais barato de verdade não é nenhuma
API paga: é rodar um modelo aberto no nosso próprio computador. Modelos como o
Qwen-VL e o InternVL são gratuitos para baixar e usar, e o mesmo vale para os
modelos de imagem aérea (GeoChat, EarthDial e afins). Depois de instalados, cada
imagem custa zero e a imagem da prefeitura nunca sai de casa, o que resolve
também a questão de privacidade e de onde o dado fica guardado. A conta vira
apenas o custo da máquina que vai rodar o modelo.

Se preferirmos uma API pronta pela facilidade de não ter que montar servidor, as
opções mais baratas com visão hoje são o Gemini Flash-Lite, o DeepSeek V4-Flash e
o Grok 4 Fast, todas na faixa de dez a vinte centavos de dólar por milhão de
tokens de entrada. Nessa faixa a diferença de preço entre elas é pequena, então o
que decide não é o preço e sim qual acerta mais na nossa tarefa.

## Recomendação

O arranjo que faz sentido é o híbrido. O detector tradicional acha e recorta a
sinalização, e o modelo de linguagem entra só para classificar e tirar
informação daquele recorte.

Como a meta é gastar o mínimo, o caminho a testar primeiro é um modelo aberto
rodando localmente (Qwen3-VL ou InternVL3.5), que zera o custo por imagem e
mantém o dado da prefeitura em casa. As APIs pagas baratas entram só como
comparação, para ver se compensam a diferença de trabalho.

Antes de decidir de vez, o certo é fazer um teste pequeno: pegar um punhado de
imagens já conferidas à mão, rodar dois ou três modelos e medir duas coisas,
acerto de classificação e custo por imagem. Com esses números dá para bater o
martelo sobre valer ou não a pena. Sem eles, fica no chute.

## Referências

Fontes consultadas para esta análise, acessadas em setembro de 2026. Preços e
capacidades mudam com frequência, então vale reconferir nos links oficiais.

- Gemini, documentação de entendimento de imagem, detecção e segmentação de
  objetos: https://ai.google.dev/gemini-api/docs/image-understanding
- Gemini, nota oficial sobre a imprecisão em localizar objetos e texto ("spatial
  reasoning"): https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/capabilities/image-understanding
- Detecção e segmentação zero-shot com Gemini, tutorial (Roboflow):
  https://blog.roboflow.com/gemini-2-5-object-detection-segmentation/
- Gemini, tabela de preços oficial da API:
  https://ai.google.dev/gemini-api/docs/pricing
- Estudo sobre a dificuldade dos modelos multimodais com objetos pequenos e
  localização, citando Qwen2.5-VL e InternVL-3.5: https://arxiv.org/abs/2606.01612
- Estudo sobre os modelos priorizarem semântica em vez de localização precisa:
  https://arxiv.org/abs/2605.19792
- Qwen3-VL (Alibaba), repositório oficial: https://github.com/QwenLM/Qwen3-VL
- InternVL3.5 (OpenGVLab), artigo: https://arxiv.org/abs/2508.18265
- GeoChat, primeiro VLM "aterrado" para sensoriamento remoto (CVPR 2024):
  https://github.com/mbzuai-oryx/GeoChat
- DeepSeek, preços oficiais da API:
  https://api-docs.deepseek.com/quick_start/pricing/
- xAI Grok, documentação oficial de modelos e preços: https://docs.x.ai
- Earth-Agent, uso de LLM como orquestrador de ferramentas em sensoriamento
  remoto: https://arxiv.org/abs/2509.23141
- The Spatial Edge, "Can we use LLMs to analyse satellite images?":
  https://www.spatialedge.co/p/can-we-use-llms-to-analyse-satellite