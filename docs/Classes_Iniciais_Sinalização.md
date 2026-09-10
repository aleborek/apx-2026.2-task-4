# Estudo e definição das classes iniciais de sinalização

O presente documento apresenta uma proposta inicial para organizar as principais classes de sinalização viária que poderão ser identificadas automaticamente em ortofotos. A ideia é criar uma base clara para o inventário e para o desenvolvimento futuro de detectores de features (sinalizações) e de modelos de reconhecimento de imagens auxiliares.

O foco principal está nas marcas pintadas diretamente no pavimento. Em uma ortofoto vista de cima, esses elementos costumam ser mais fáceis de observar do que placas, semáforos e outros objetos verticais. Por isso, a sinalização horizontal será o ponto de partida para a análise do tema.

Obs.: A classificação poderá ser ajustada quando forem disponibilizados novos arquivos, imagens ou informações sobre essa área. Algumas classes poderão ser divididas em categorias mais específicas, enquanto outras poderão ser reunidas se apresentarem comportamento visual muito semelhante (embora este último seja menos provável).

## Visão geral

Os elementos de estudo podem ser organizados em três grandes grupos, segundo pesquisas diversas (BARBERO-GARCÍA et al., 2025; JIANG et al., 2023; DER/PR, 2024):

| Grupo | Descrição | Visibilidade em ortofotos |
|---|---|---|
| **Sinalização horizontal** | Faixas de pedestres, setas, inscrições, linhas de pista, linhas de retenção e vagas. | Geralmente alta, sendo o grupo mais indicado para o mapeamento inicial. |
| **Sinalização vertical** | Placas de regulamentação, advertência e indicação, além de seus suportes. | Baixa, pois a ortofoto mostra principalmente o topo do objeto ou sua sombra, além da escala em questão dificultar o reconhecimento apropriado deles. |
| **Dispositivos físicos** | Lombadas, travessias elevadas, ilhas, guard-rails, bueiros, pontes e outros elementos da infraestrutura. | Variável. A identificação costuma melhorar com imagens oblíquas ou dados de altura (se possível). |

A literatura sobre imagens aéreas mostra que a extração de marcas viárias no pavimento é uma aplicação relativamente adequada para técnicas de segmentação de imagens (Visão Computacional + Processamento de Imagens). Esses dados também são usados na produção de mapas detalhados de vias e no apoio a sistemas de condução automatizada (CIRA et al., 2023; BARBERO-GARCÍA et al., 2025; SHIN; CHOI, 2025; KURZ et al., 2019).

A distinção entre os três grupos é importante porque cada um exige uma abordagem diferente. As marcas horizontais podem ser tratadas principalmente como linhas, faixas, polígonos e símbolos. Já placas e dispositivos físicos são objetos 3D, cuja forma completa nem sempre aparece em uma imagem vista de cima (BRIZZI; TOZEVICH, 2025; JIANG et al., 2023).

## Classes recorrentes

### - Faixas de pedestres

São conjuntos de faixas ou blocos pintados transversalmente à via para indicar o local de travessia de pedestres. Em geral, aparecem como retângulos alongados, paralelos entre si e perpendiculares ao sentido de circulação.

Essa classe deve receber prioridade máxima porque está diretamente ligada à segurança dos pedestres. Também pode ser usada para estudar a distribuição das travessias, sua relação com cruzamentos, seu estado de conservação e a relação espacial com outros elementos de sinalização.

Um potencial empecilho seria confundir uma faixa de pedestres com uma área zebrada. A posição na via, a orientação das faixas e o espaçamento entre elas servirão como informações importantes para essa distinção.

### - Inscrições

São palavras, números, letras ou símbolos pintados no pavimento. Podem indicar parada, velocidade, transporte público, escola, circulação preferencial, advertência ou outras orientações.

Exemplos comuns incluem “PARE”, “ÔNIBUS”, “ESCOLA”, “DEVAGAR” e limites de velocidade. Em uma primeira etapa, recomenda-se identificar apenas a região onde existe uma inscrição. A leitura do texto pode ser realizada depois, como uma tarefa separada.

Essa separação é importante porque uma inscrição pode ser detectada mesmo quando o texto está desgastado ou parcialmente ilegível. O reconhecimento do conteúdo depende bastante da resolução da imagem, do contraste, da fonte usada e da orientação da pintura (CIRA et al., 2023; BRIZZI; TOZEVICH, 2025).

### - Setas cicloviárias

São setas e símbolos pintados no pavimento para indicar o sentido ou a orientação da circulação de bicicletas. Podem aparecer em ciclovias, ciclofaixas ou faixas compartilhadas.

A classe é importante para o catálogo da infraestrutura cicloviária e para o estudo da continuidade e do sentido das rotas. No entanto, uma seta isolada pode ser confundida com uma seta destinada aos veículos motorizados. Por isso, a posição da marca, a largura do espaço de circulação e a presença de outros símbolos devem ser considerados.

Estudos específicos mostram que setas pintadas no pavimento podem ser identificadas e ter sua orientação estimada a partir de ortofotos retificadas (CIRA et al., 2023).

### - Linhas de retenção

São linhas transversais que indicam o ponto em que os veículos devem parar antes de um cruzamento, de uma faixa de pedestres, de um semáforo ou de uma placa de parada.

A classe tem prioridade muito alta porque está relacionada ao controle direto da interação entre veículos e pedestres. Em uma ortofoto, normalmente aparece como uma linha contínua, perpendicular ao sentido da faixa de circulação.

É importante discernir uma linha de retenção de uma das faixas de uma travessia de pedestres ou com outras linhas transversais usadas para organizar a pista. A relação com a aproximação de um cruzamento ou travessia ajuda a confirmar a classificação.

### - Vagas

São marcações que delimitam espaços de estacionamento, parada ou uso reservado. Podem ser representadas por retângulos, polígonos ou segmentos de linha próximos ao meio-fio e em bolsões de estacionamento.

A classe é relevante para o mapeamento do espaço viário e para o estudo da oferta de estacionamento. Porém, vale ressaltar que os padrões podem variar bastante entre bairros e áreas. Há vagas paralelas, diagonais, perpendiculares, reservadas e destinadas a carga e descarga.

A identificação da geometria da vaga deve ser separada da identificação de sua finalidade. Como complemento, a verificação que uma vaga é acessível, exclusiva ou reservada, pode ser feita observando uma inscrição, uma cor, uma placa ou outro elemento secundário.

### - Áreas zebradas

São áreas delimitadas ou preenchidas por linhas diagonais repetidas. Normalmente servem para canalizar o tráfego, separar fluxos, proteger uma área de conflito ou impedir a circulação e o estacionamento de veículos.

Novamento, essa classe possui alta relevância, pois ajuda a entender como os fluxos são organizados e quais áreas não devem ser ocupadas pelos veículos. Em uma imagem, pode aparecer como um polígono ou faixa preenchida por linhas oblíquas aproximadamente paralelas.

A principal dificuldade é diferenciá-la de uma faixa de pedestres. As áreas zebradas costumam ter linhas diagonais e função de canalização, enquanto as faixas de pedestres costumam apresentar barras transversais destinadas à travessia.

### - Linhas longitudinais

São linhas paralelas ou aproximadamente paralelas ao eixo da via. Podem separar faixas de circulação, indicar o bordo da pista, dividir sentidos opostos ou marcar restrições.

Essa classe é essencial para compreender a estrutura da via e para localizar as demais marcações. Também é uma das classes mais presentes nas imagens, o que a torna importante para reconstruir a organização do tráfego.

Inicialmente, estudos recomendam manter uma classe geral de linhas longitudinais. Em uma etapa posterior, ela poderá ser dividida em linhas centrais, linhas divisórias de faixas, linhas de bordo, linhas de canalização e linhas de restrição.

## - Classes complementares

As classes a seguir podem ser incorporadas à medida que o projeto avançar e novos dados vierem à tona. Por exemplo, vejamos esta tabela:

| Classe | Descrição | Prioridade |
|---|---|---|
| Redutores e travessias elevadas | Lombadas, ondulações, mesas de velocidade e travessias elevadas. | Alta, caso o inventário inclua dispositivos físicos. |
| Marcas e áreas de canalização | Áreas pintadas ou estruturas que separam fluxos e orientam os veículos. | Alta. Complementam as áreas zebradas. |
| Rotatórias e minirrotatórias | Estruturas circulares que organizam a circulação em cruzamentos. | Média a alta. A geometria costuma ser visível, mas a interpretação pode exigir contexto nos arredores. |
| Sinalização vertical | Placas, postes e pórticos identificados pelo topo ou pela sombra. | Média ou baixa em ortofotos verticais. |
| Semáforos e equipamentos eletrônicos | Estruturas associadas ao controle semafórico e à fiscalização. | Baixa para um projeto baseado apenas no pavimento. |
| Tratamentos ópticos | Padrões pintados para chamar atenção, sugerir redução de velocidade ou criar sensação de estreitamento. | Média. Exige um catálogo dos padrões usados na área de estudo. |

Lombadas, travessias elevadas, chicanes e estreitamentos são categorias reconhecidas em manuais de moderação de tráfego (FEDERAL HIGHWAY ADMINISTRATION, 2025; DER/PR, 2024). Como possuem características físicas diferentes das pinturas, recomenda-se mantê-los separados das classes de sinalização horizontal.

## Classificação por importância

A prioridade foi definida considerando três aspectos: a importância para a segurança e a operação da via, o valor agregado e a possibilidade de identificação em uma ortofoto.

### 1 Prioridade absoluta

| Classe | Motivo |
|---|---|
| **Faixas de pedestres** | Estão diretamente relacionadas à segurança dos pedestres e são importantes para avaliar a cobertura das travessias. |
| **Linhas de retenção** | Indicam o ponto de parada dos veículos e ajudam a localizar e interpretar cruzamentos e travessias. |
| **Linhas longitudinais** | Permitem entender a divisão da pista e servem de referência para localizar outras marcações. |
| **Áreas zebradas** | Mostram áreas de canalização e espaços que não devem ser ocupados pelos veículos. |

### 2 Prioridade alta

| Classe | Motivo |
|---|---|
| **Inscrições** | Podem transmitir mensagens importantes, embora sua leitura seja afetada pelo desgaste e pela resolução. |
| **Setas cicloviárias** | Ajudam a mapear a infraestrutura para bicicletas, seus sentidos e sua continuidade. |
| **Vagas** | São úteis para inventariar o estacionamento e o uso do espaço junto às vias. |

### 3 Prioridade média

Entram nesse grupo as "ilhas", os redutores físicos, as travessias elevadas, as rotatórias, os tratamentos ópticos, as placas e os semáforos. Esses elementos podem ser importantes, mas sua identificação costuma depender de dados complementares, como imagens oblíquas, sombras, informações de altura ou levantamentos de campo (BARBERO-GARCÍA et al., 2025; KURZ et al., 2019; JIANG et al., 2023).


## Sugestão de organização de dados (opcional)

Nesta amostra, cada marcação identificada pode receber uma geometria e algumas informações básicas. O formato exato poderá ser ajustado conforme o tipo de modelo escolhido.

| Campo | Descrição |
|---|---|
| `id` | Identificador da marcação. |
| `classe` | Nome e código da classe. |
| `geometria` | Linha, polígono, máscara ou caixa orientada. |
| `subtipo` | Tipo mais específico, quando for possível identificá-lo. |
| `orientacao` | Direção predominante da marcação. |
| `estado_visual` | Íntegro, desgastado, parcialmente visível, encoberto ou não classificável. |
| `confiabilidade_dado` | Alta, média ou baixa. |
| `contexto` | Cruzamento, travessia, estacionamento, ciclovia, faixa de circulação ou outro. Pode causar ambiguidade dependendo do contexto.|
| `data` | Data ou período da ortofoto, quando disponível. |
| `observacao` | Informações sobre dúvidas, sobreposição ou oclusões. |


É importante manter uma categoria para casos incertos. Por exemplo, uma imagem muito desgastada, parcialmente coberta ou com duas interpretações possíveis, não deve ser forçada a entrar em uma classe com alta confiabilidade.

## Possíveis dificuldades para a identificação automática

### 1 Resolução da imagem

Linhas estreitas, detalhes de setas e caracteres pequenos podem ocupar poucos pixels. Quando a imagem tem resolução insuficiente, classes diferentes acabam parecendo iguais. Ortofotos com GSD próximos podem ser um bom ponto de partida, mas o valor ideal depende do tamanho das marcações e da qualidade da imagem (SHIN; CHOI, 2025).

### 2 Desgaste e repintura

A pintura pode estar apagada, manchada, interrompida ou misturada com marcas antigas. Uma repintura também pode deixar duas linhas próximas ou sobrepostas. O sistema, em teoria, deve conseguir reconhecer que uma marca desgastada ainda pode pertencer a uma classe válida.

### 3 Veículos, árvores e sombras

Carros, caminhões, vegetação, postes, obras, sujeira e sombras podem cobrir parte da sinalização. 

### 4 Equívoco entre padrões parecidos

Faixas de pedestres, áreas zebradas e linhas de retenção podem aparecer próximas umas das outras. A orientação, o espaçamento, a posição no cruzamento e a relação com o eixo da via ajudam a diferenciar esses elementos.

### 5 Setas cicloviárias e setas veiculares

A seta isolada nem sempre indica para qual tipo de usuário foi desenhada. O símbolo de bicicleta pode estar apagado ou pequeno demais para ser reconhecido. A classificação deve considerar também o espaço onde a seta está pintada e a sequência de marcações próximas.

### 6 Leitura das inscrições

A leitura automática é afetada pelo tamanho das letras, pelo desgaste, pela fonte, pelo contraste e pela orientação do texto. Por isso, deixa-se-ia a leitura para uma segunda etapa e priorizar o reconhecimento da região de inscrição. Quando o conteúdo não puder ser lido, ele pode ser movido para categoria diferente.

### 7 Variação das vagas

Assim como abordado anteriormente, as vagas podem ser marcadas por linhas completas, pequenos segmentos, cores, tachas ou apenas pela organização do espaço. A aparência também muda conforme o tipo de estacionamento. Isso torna importante reunir exemplos de diferentes bairros, áreas e condições de conservação.

### 8 Diferenças de iluminação e pavimento

Sombras e mudanças na iluminação alteram a aparência da pintura. Remendos, rachaduras, juntas e manchas do pavimento também podem parecer linhas de sinalização. Imagens de diferentes datas e sensores podem ainda apresentar cores e contrastes diferentes.

### 9 Mudanças ao longo do tempo

A imagem pode mostrar uma situação que já foi alterada. Uma faixa pode ter sido repintada, removida ou deslocada, e uma vaga pode ter mudado de função. Portanto, é imprescindível que a data da ortofoto seja registrada e considerada na análise.

### 10 Intepretação pessoal

Indivíduos podem ser opiniões distintas sobre o início de uma linha de trânsito, a separação entre duas faixas ou a classificação de uma pintura parcialmente apagada. Desse modo, o preparo de um guia simples com exemplos comuns, casos particulares e regras para objetos incompletos pode se tornar útil.

### 11 Distribuição desigual das classes

Linhas longitudinais provavelmente aparecerão muito mais vezes do que inscrições ou setas cicloviárias. Se esse desequilíbrio não for considerado, o modelo poderá ter um bom resultado geral e ainda falhar nas classes menos frequentes. A avaliação deve apresentar resultados separados para cada classe, ou então, aplicar métodos para medir a acurácia verdadeira de um modelo (over/undersampling, SMOTE, ponderação, entre outros).

## Recomendações para futuras etapas

As etapas subsequentes podem reunir um catálogo visual com exemplos reais de cada classe. Esse catálogo pode admitir marcações novas, desgastadas, parcialmente cobertas, sobrepostas e fora do padrão mais comum.

Também será necessário decidir qual será o formato do resultado: detecção de objetos, segmentação de áreas, identificação de linhas ou uma combinação dessas abordagens. Linhas longitudinais e linhas de retenção podem ser bem representadas como linhas ou segmentos. Faixas de pedestres, vagas e áreas zebradas podem exigir polígonos ou máscaras para preservar sua forma.

O conjunto de treinamento, validação e teste deve ser separado por trechos ou áreas diferentes. Dividir aleatoriamente recortes vizinhos pode produzir resultados melhores do que os obtidos em uma situação real, pois imagens muito parecidas acabam ficando em grupos diferentes.

Por fim, o inventário deve ter a capacidade de distinguir amostras que podem ser agrupados dentro de alguma das classes ou não. Essas categorias ajudam a registrar os limites da imagem e evitam que o sistema pareça mais seguro do que realmente é.

## Síntese

As classes com maior prioridade para o primeiro protótipo são faixas de pedestres, linhas de retenção, áreas zebradas e linhas longitudinais. Inscrições, setas cicloviárias e vagas também devem fazer parte do escopo inicial, mas exigem mais atenção ao contexto e às diferenças entre locais.

A proposta deve permanecer modular. Classes como redutores, travessias elevadas, ilhas, rotatórias, placas e semáforos podem ser adicionadas depois, quando houver imagens e regras de gerenciamento suficientes. Dessarte, a definição e gestão dos elementos pode avançar sem misturar elementos visualmente muito diferentes.

## Referências

BARBERO-GARCÍA, I.; MARTÍNEZ-LASTRAS, S.; MATEU, Á. M.; HERNÁNDEZ-LÓPEZ, D. qAicedrone-Roads: a robust tool for road marking extraction using aerial photogrammetry and U-Net. *The Photogrammetric Record*, v. 40, n. 191, 2025. DOI: 10.1111/phor.70024. Disponível em: https://doi.org/10.1111/phor.70024. Acesso em: 9 set. 2026.

BRIZZI, G.; TOZEVICH, L. G. W. Sinalização vista de cima: desenvolvimento de um modelo de visão computacional para classificação da conservação de marcações rodoviárias. 2025. DOI: 10.5753/eramiars.2025.16629. Disponível em: https://doi.org/10.5753/eramiars.2025.16629. Acesso em: 9 set. 2026.

CIRA, C.-I.; DÍAZ-ÁLVAREZ, A.; SERRADILLA, F.; MANSO-CALLEJO, M.-Á. Convolutional neural networks adapted for regression tasks: predicting the orientation of straight arrows on marked road pavement using deep learning and rectified orthophotography. *Electronics*, 2023. DOI: 10.3390/electronics12183980. Disponível em: https://doi.org/10.3390/electronics12183980. Acesso em: 9 set. 2026.

DER/PR. *Procedimento de sinalização de segurança viária*. Curitiba: Departamento de Estradas de Rodagem do Paraná, 2024. Disponível em: https://www.der.pr.gov.br/sites/der/arquivos_restritos/files/documento/2024-11/PSR-E_08_Sinalizacao_seguranca_viaria.pdf. Acesso em: 9 set. 2026.

FEDERAL HIGHWAY ADMINISTRATION. *Traffic calming guide / university course*. [S. l.]: U.S. Department of Transportation, 2025. Disponível em: https://api.army.mil/e2/c/downloads/2025/08/25/fdfd00d6/bulletin-19-01-traffic-calming.pdf. Acesso em: 9 set. 2026.

JIANG, X. et al. A model for infrastructure detection along highways based on remote sensing images from UAVs. *Sensors*, v. 23, n. 8, p. 3847, 2023. DOI: 10.3390/s23083847. Disponível em: https://doi.org/10.3390/s23083847. Acesso em: 9 set. 2026.

KARAER, A. et al. Traffic data on-the-fly: developing a statewide crosswalk inventory using artificial intelligence and aerial images (AI2) for pedestrian safety policy improvements in Florida. 2023. DOI: 10.1007/s42421-023-00070-1. Disponível em: https://doi.org/10.1007/s42421-023-00070-1. Acesso em: 9 set. 2026.

KURZ, F.; AZIMI, S. M.; SHEU, C.-Y.; D’ANGELO, P. Deep learning segmentation and 3D reconstruction of road markings using multiview aerial imagery. *ISPRS International Journal of Geo-Information*, v. 8, n. 1, p. 47, 2019. DOI: 10.3390/ijgi8010047. Disponível em: https://doi.org/10.3390/ijgi8010047. Acesso em: 9 set. 2026.

NITTRANS. *Elementos de redução de velocidade*. Niterói: NitTrans, [s. d.]. Disponível em: https://nittrans.niteroi.rj.gov.br/elementos-de-reducao-de-velocidade/. Acesso em: 9 set. 2026.

SÃO PAULO (Estado). Departamento de Estradas de Rodagem. *Manual de segurança viária*. São Paulo: DER/SP, [s. d.]. Disponível em: http://www.der.sp.gov.br/WebSite/Documentos/ebook_sv/files/basic-html/page340.html. Acesso em: 9 set. 2026.

SCIENCE DIRECT. *Tratamentos ópticos do pavimento e percepção de velocidade*. [S. l.]: Elsevier, [s. d.]. Disponível em: https://www.sciencedirect.com/science/article/pii/S000145752031736X. Acesso em: 9 set. 2026.

SHIN, K.; CHOI, H. A comprehensive satellite imagery dataset for road marking detection. *IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing*, 2025. DOI: 10.1109/JSTARS.2025.3604411. Disponível em: https://doi.org/10.1109/JSTARS.2025.3604411. Acesso em: 9 set. 2026.

MAJID SEYED, A.; PETER, F.; MARCO, K.; PETER, R. Aerial LaneNet: lane marking semantic segmentation in aerial imagery using wavelet-enhanced cost-sensitive symmetric fully convolutional neural networks. 2022. DOI: 10.48550/arXiv.1803.06904. Disponível em: https://doi.org/10.48550/arXiv.1803.06904. Acesso em: 9 set. 2026.

MARKCAPSNET: road marking extraction from aerial images using self-attention-guided capsule network. *IEEE Geoscience and Remote Sensing Letters*, v. 19, p. 1-5, 2022. DOI: 10.1109/LGRS.2021.3124575. Disponível em: https://doi.org/10.1109/LGRS.2021.3124575. Acesso em: 9 set. 2026.

