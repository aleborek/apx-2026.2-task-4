# Panorama de Ferramentas e Serviços

Resumo de ferramentas e serviços de dados, IA, infraestrutura e produtividade que podem aparecer em projetos como este, com o **que é** cada uma e seus **casos de uso**. O objetivo é servir de mapa: saber o que é a ferramenta  e para que serve. A última seção argumenta **quais delas têm relação com o projeto atual** , agora ou no futuro.

> **Obs:** os resumos descrevem o estado das ferramentas em 2026/12. Preços, cotas gratuitas e licenças mudam com frequência, então é imprescindível checar nas páginas oficiais antes de decidir algo. Os projetos mais novos (Paperclip, OpenClaw, Hermes Agent) evoluem rápido e merecem essa checagem com mais atenção.

---

## 1. Datasets e notebooks

### Fontes de datasets

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Kaggle Datasets** | Repositório de datasets do Google, com competições e uma comunidade grande. | Achar dados de benchmark, publicar um dataset próprio com versionamento e licença, estudar soluções de competições. |
| **Google Dataset Search** | Buscador de datasets (não hospeda nada: indexa dados de repositórios e sites). | Descobrir se já existe um dataset público sobre o tema (imagens aéreas, sinalização) e para onde ele aponta. |
| **Hugging Face Datasets** | Hub de datasets integrado à biblioteca `datasets` (carregamento em *streaming*, formato Parquet). | Hospedar e versionar dataset e modelo juntos, carregar dados em uma linha de código, compartilhar com a comunidade. |

### Notebooks e análise em nuvem

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Google Colab** | Notebooks Jupyter hospedados pelo Google, com GPU gratuita limitada e planos pagos com GPUs maiores. | Treinar ou testar modelos sem GPU local, ensino, prototipação rápida. |
| **Kaggle Notebooks** | Notebooks do Kaggle com GPU/TPU gratuitas em cota semanal e acesso direto aos datasets do site. | Treinos curtos de graça, reproduzir soluções de competições. |
| **Deepnote** | Notebook colaborativo em tempo real (estilo Google Docs), com blocos de SQL e gráficos. | Análise em equipe, explorar dados de um banco e compartilhar o resultado com quem não programa. |
| **Jupyter Notebook / JupyterLab** | O padrão aberto de notebooks. Roda local ou em servidor próprio (JupyterHub). | Análise exploratória e documentação executável, como o notebook de otimização deste repositório. |

---

## 2. Bancos de dados

### Relacionais transacionais (OLTP)

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **PostgreSQL** | Banco relacional open source, muito extensível (PostGIS, pgvector, TimescaleDB). | Aplicações em geral; com **PostGIS** vira um banco geoespacial completo. |
| **MySQL** | Banco relacional open source (hoje da Oracle), muito presente em hospedagem web. | Sites e sistemas web (WordPress, aplicações PHP), cargas de leitura intensa. |
| **Oracle Database** | Banco relacional comercial para grandes corporações, com recursos avançados de disponibilidade. | Sistemas críticos de bancos e governos, ambientes legados. |
| **SQL Server** | Banco relacional da Microsoft (T-SQL), integrado ao ecossistema .NET e Azure. | Aplicações corporativas Windows/.NET, integração com Power BI. |

### Data warehouses (OLAP relacional)

Voltados a **análise** de grandes volumes: armazenamento em colunas, consultas agregadas rápidas, poucas escritas pontuais.

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Snowflake** | Data warehouse em nuvem, com computação e armazenamento separados, multi-nuvem. | Análise corporativa, compartilhamento de dados entre organizações. |
| **Google BigQuery** | Data warehouse *serverless* do Google, cobrado por dados consultados, com funções geoespaciais (BigQuery GIS). | Consultas SQL sobre terabytes sem administrar servidores, análises geográficas. |
| **Amazon Redshift** | Data warehouse colunar da AWS. | Análise de dados já dentro da AWS, integração com S3. |
| **ClickHouse** | Banco colunar open source (Parquet), muito rápido em agregações. | Análises em tempo real, logs e eventos em grande volume (pode ser auto-hospedado). |

### NoSQL

| Serviço | Modelo | O que é | Casos de uso |
| :--- | :--- | :--- | :--- |
| **MongoDB** | Documentos | Armazena JSON (BSON) sem esquema fixo, com índices geoespaciais. | Dados semiestruturados, catálogos, aplicações com esquema que muda muito. |
| **Redis** | Chave-valor em memória | Estrutura de dados em memória, extremamente rápida. | Cache, filas, sessões, contadores, rate limiting. |
| **Amazon DynamoDB** | Chave-valor/documento | Banco NoSQL *serverless* gerenciado da AWS, latência de poucos milissegundos. | Aplicações com escala imprevisível e padrão de acesso conhecido (carrinhos, sessões, IoT). |
| **Apache Cassandra** | Colunar larga | Banco distribuído sem ponto único de falha, ótimo para escrita em massa. | Telemetria, mensagens e históricos em escala global. |
| **Neo4j** | Grafos | Banco de grafos (linguagem Cypher) que guarda e percorre relações. | Redes (rotas, recomendações, fraude), consultas de "quem se conecta a quem". |

### Busca e análise de logs

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Elasticsearch / Elastic** | Motor de busca e análise distribuído (a "Elastic Stack" inclui Kibana, Logstash e Beats). A Elastic é a empresa por trás. | Busca textual, logs, observabilidade, busca vetorial. |
| **OpenSearch** | *Fork* open source do Elasticsearch, mantido pela AWS e comunidade a partir de 2021. | Mesmo uso do Elasticsearch, com licença Apache 2.0 e integração com a AWS. |
| **Splunk** | Plataforma comercial de análise de logs e segurança (SIEM), hoje da Cisco. | Monitoramento de segurança, auditoria, análise de logs de grandes empresas. |

### Séries temporais

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **TimescaleDB** | Extensão do PostgreSQL para séries temporais (particiona os dados por tempo). | Métricas e sensores sem abrir mão do SQL e do ecossistema PostgreSQL. |
| **InfluxDB** | Banco dedicado a séries temporais com transmissão massiva de dados, com linguagem própria e integração com Grafana. | Métricas de infraestrutura, IoT, telemetria. |

### Vetoriais

Guardam *embeddings* (vetores numéricos) e buscam por **similaridade**, a base de RAG e busca semântica.

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Pinecone** | Banco vetorial 100% gerenciado (SaaS). | Colocar busca semântica em produção sem operar infraestrutura. |
| **Qdrant** | Banco vetorial open source em Rust, com filtros por metadados. | Auto-hospedar RAG com bom desempenho e consumo baixo. |
| **Weaviate** | Banco vetorial open source com busca híbrida (vetor + palavra-chave). | RAG e busca semântica com módulos de vetorização integrados. |
| **Milvus** | Banco vetorial open source feito para bilhões de vetores. | Escala muito grande, busca de imagens e recomendação. |

> Para volumes pequenos e médios, a extensão **pgvector** do PostgreSQL costuma bastar e evita mais um serviço.

---

## 3. Pipelines e Big Data

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Apache Spark** | Motor de processamento distribuído em memória (PySpark, SQL, ML, streaming). | Processar tabelas enormes que não cabem em uma máquina, ETL em larga escala. |
| **Apache Kafka** | Plataforma de *streaming* de eventos: um log distribuído onde produtores publicam e consumidores leem. | Integrar sistemas em tempo real, ingestão contínua de eventos e *change data capture*. |
| **Apache Hadoop** | Ecossistema pioneiro de Big Data (HDFS para arquivos, MapReduce e YARN para processar). | Hoje é sobretudo legado: clusters antigos, com o papel de armazenamento trocado por nuvem (S3) e Spark. |
| **Databricks** | Plataforma de *lakehouse* criada pelos autores do Spark (Delta Lake, notebooks, MLflow). | Engenharia de dados e ML em uma plataforma só, geralmente em AWS/Azure/GCP. |
| **dbt (Data Build Tool)** | Transforma dados **dentro do warehouse** usando SQL versionado, com testes e documentação. | Camada "T" do ELT: organizar modelos SQL de analytics com qualidade e rastreabilidade. |
| **Apache Airflow** | Orquestrador de fluxos de trabalho definidos em Python (DAGs), com agendamento e reexecução. | Pipelines recorrentes (baixar, processar, carregar), dependências entre tarefas. |

> Snowflake e BigQuery também são tratados como Big Data, mas aparecem na seção de *data warehouses*.

---

## 4. Ecossistema Apache

A **Apache Software Foundation** abriga centenas de projetos open source. Os 10 mais usados, em geral:

| Projeto | O que é | Casos de uso |
| :--- | :--- | :--- |
| **HTTP Server (httpd)** | Servidor web clássico. | Servir sites, proxy reverso, balanceamento. |
| **Tomcat** | Servidor de aplicações Java (servlets/JSP). | Hospedar aplicações web Java. |
| **Maven** | Gerenciador de dependências e build para Java. | Compilar, testar e publicar projetos Java. |
| **Kafka** | Streaming de eventos. | Ver seção 3. |
| **Spark** | Processamento distribuído. | Ver seção 3. |
| **Hadoop** | HDFS e MapReduce. | Ver seção 3. |
| **Airflow** | Orquestração de pipelines. | Ver seção 3. |
| **Cassandra** | Banco NoSQL colunar distribuído. | Ver seção 2. |
| **Flink** | Processamento de *streams* com estado e baixa latência. | Análise em tempo real, detecção de eventos, alternativa ao Spark Streaming. |
| **Superset** | Plataforma open source de BI e dashboards. | Dashboards sobre SQL sem pagar licença (alternativa ao Tableau/Power BI). |

---

## 5. Business Intelligence

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Power BI** | BI da Microsoft, integrado a Excel, Azure e SQL Server, com linguagem DAX. | Dashboards corporativos, muito usado onde já há licenças Microsoft. |
| **Tableau** | BI da Salesforce, forte em exploração visual interativa. | Análise visual avançada e dashboards para executivos. |

> Alternativas gratuitas e abertas que valem conhecer: **Metabase**, **Apache Superset** (seção 4) e **Looker Studio**.

---

## 6. Agentes e aplicações com LLM

### Frameworks de agentes (bibliotecas de código)

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **LangChain** | Biblioteca para montar aplicações com LLM (modelos, ferramentas, memória, RAG). | Encadear chamadas de LLM com ferramentas externas. |
| **LlamaIndex** | Biblioteca focada em **ingestão e indexação de dados** para LLMs. | RAG sobre documentos, PDFs e bancos, com muitos conectores. |

### Orquestradores de agentes

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **LangGraph** | Orquestração de agentes como **grafo** com estado (do ecossistema LangChain). | Fluxos com ramificação, laços e aprovação humana no meio. |
| **CrewAI** | Equipes de agentes com papéis definidos (pesquisador, redator...). | Tarefas divididas entre agentes especializados. |
| **MetaGPT** | Multiagente que simula uma empresa de software (gerente, arquiteto, engenheiro). | Gerar um projeto de software a partir de um requisito. |
| **Paperclip** | Orquestrador open source que organiza agentes como uma "empresa" (organograma, metas, orçamento). | Experimentar equipes de agentes autônomos com governança e controle de custo. |
| **Microsoft Agent Framework / AG2** | O Agent Framework da Microsoft une Semantic Kernel e AutoGen. O AG2 é o *fork* comunitário do AutoGen. | Conversas entre vários agentes, integração com Azure e .NET. É **híbrido**: biblioteca e orquestrador. |

### Plataformas de aplicações com LLM

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Dify** | Plataforma open source para criar apps com LLM: interface visual, RAG, agentes e API. | Protótipos e produtos de chat/RAG para quem não quer escrever tudo em código. |
| **LangFlow** | Editor visual de fluxos LangChain por arrastar e soltar. | Prototipar um pipeline de LLM e depois exportar ou chamar via API. |

### *Agent harnesses* especiais

Agentes prontos para uso (e não bibliotecas): já trazem o laço de execução, ferramentas e memória.

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **OpenClaw** | Assistente pessoal de IA open source, roda localmente e conversa por aplicativos de mensagem. | Automatizar tarefas do dia a dia (e-mail, agenda, arquivos) com um agente sempre ativo. |
| **Hermes Agent** | Agente open source da Nous Research, com memória persistente e *skills* aprendidas. | Agente de uso geral que melhora com o uso. |
| **OpenHands** | Plataforma open source de agentes de desenvolvimento de software (antes OpenDevin). | Corrigir issues, escrever código e rodar testes de forma autônoma. |

### Sandbox para IA

Ambientes isolados para executar com segurança o código que um agente gera.

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **E2B** | Sandboxes na nuvem (microVMs) sob demanda para código de IA. | Dar um "interpretador de código" a um agente. |
| **Daytona** | Sandboxes e ambientes de desenvolvimento com inicialização muito rápida. | Execução de código de agentes e ambientes descartáveis. |
| **Modal** | Plataforma de computação *serverless* em Python com GPU, que também oferece sandboxes. | Rodar treino e inferência em GPU sob demanda e pagar só pelo uso. |

---

## 7. Automação e produtividade

### Automação sem código

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **n8n** | Automação de fluxos open source e auto-hospedável (licença *fair-code*), com nós de IA. | Integrar APIs, bancos e LLMs mantendo os dados sob seu controle. |
| **Make** | Automação visual em cenários (antes Integromat). | Fluxos médios entre aplicativos SaaS com bom custo-benefício. |
| **Zapier** | O mais simples e com mais integrações prontas, cobrado por tarefa executada. | Automações rápidas entre aplicativos de uso comum (formulário → planilha → e-mail). |

### Gestão, colaboração e organização

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Linear** | Gerenciador de *issues* rápido e enxuto para times de produto. | Planejar sprints e acompanhar bugs (alternativa ao Jira). |
| **Asana** | Gerenciador de tarefas e projetos para times diversos. | Projetos com várias áreas, cronogramas e responsáveis. |
| **Airtable** | Planilha com banco de dados relacional e automações, sem código. | Cadastros, inventários e pequenos sistemas internos. |
| **Miro** | Quadro branco online colaborativo. | *Workshops*, diagramas, mapas mentais e reuniões de levantamento. |
| **Factorial** | Software de **RH** (ponto, férias, folha). | Fora da categoria: serve à administração de pessoal, não à gestão de projetos. |

---

## 8. Hospedagem e deploy

### PaaS (deploy de aplicações)

Você entrega o código; a plataforma cuida do servidor.

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Render** | PaaS com deploy direto do Git e plano gratuito (que "dorme" por inatividade). | APIs, sites e bancos pequenos sem configurar infraestrutura. |
| **Heroku** | O PaaS pioneiro (*buildpacks*), hoje sem plano gratuito. | Aplicações web clássicas com muitos *add-ons*. |
| **Railway** | PaaS moderno com cobrança por uso e modelos prontos. | Subir um serviço com banco de dados rapidamente. |

### VPS

Você aluga uma máquina virtual e administra o sistema.

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Hetzner** | Provedor alemão com preço muito baixo (VPS, dedicados e servidores com GPU). | Hospedagem barata e potente, auto-hospedar bancos e serviços. |
| **DigitalOcean** | VPS ("Droplets") simples, com bancos gerenciados e documentação excelente. | Projetos pequenos e médios com boa experiência de uso. |
| **Akamai Cloud (Linode)** | Nuvem da Akamai, antes Linode, com rede de entrega de conteúdo própria. | VPS e Kubernetes com preço previsível e CDN integrada. |
| **Vultr** | VPS e servidores dedicados com muitas regiões e opção de GPU. | Instâncias próximas ao usuário, cargas com GPU. |

### Nuvens públicas (os 10 serviços mais usados de cada)

**AWS (Amazon Web Services)**: a maior e mais completa.

| Serviço | O que faz |
| :--- | :--- |
| **EC2** | Máquinas virtuais. |
| **S3** | Armazenamento de objetos (arquivos). |
| **Lambda** | Funções *serverless*. |
| **RDS** | Bancos relacionais gerenciados (PostgreSQL, MySQL...). |
| **DynamoDB** | Banco NoSQL *serverless*. |
| **VPC** | Redes virtuais privadas. |
| **IAM** | Identidade e permissões. |
| **CloudWatch** | Métricas, logs e alarmes. |
| **ECS / EKS** | Contêineres (Docker próprio da AWS / Kubernetes gerenciado). |
| **SageMaker** | Treino e implantação de modelos de ML. |

**GCP (Google Cloud Platform)**: forte em dados e IA.

| Serviço | O que faz |
| :--- | :--- |
| **Compute Engine** | Máquinas virtuais. |
| **Cloud Storage** | Armazenamento de objetos. |
| **BigQuery** | Data warehouse *serverless*. |
| **Cloud Run** | Contêineres *serverless* com escala a zero. |
| **GKE** | Kubernetes gerenciado. |
| **Cloud Functions** | Funções *serverless*. |
| **Cloud SQL** | Bancos relacionais gerenciados. |
| **Pub/Sub** | Mensageria e eventos. |
| **Vertex AI** | Plataforma de ML e modelos generativos. |
| **Firestore** | Banco de documentos *serverless*. |

**Microsoft Azure**: forte em empresas e no ecossistema Microsoft.

| Serviço | O que faz |
| :--- | :--- |
| **Virtual Machines** | Máquinas virtuais. |
| **Blob Storage** | Armazenamento de objetos. |
| **Azure Functions** | Funções *serverless*. |
| **App Service** | PaaS para aplicações web. |
| **AKS** | Kubernetes gerenciado. |
| **Azure SQL Database** | SQL Server gerenciado. |
| **Cosmos DB** | Banco NoSQL multimodelo global. |
| **Microsoft Entra ID** | Identidade (antigo Azure AD). |
| **Azure Monitor** | Métricas, logs e alertas. |
| **Azure OpenAI / AI Foundry** | Modelos de IA generativa e plataforma de IA. |

> O **GCP** também oferece o **Google Earth Engine**, plataforma de análise de imagens de satélite, que não entra nos 10 mais usados, mas é relevante para trabalho geoespacial.

---

## 9. Contêineres, orquestração e infraestrutura como código

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Docker** | Empacota a aplicação e suas dependências em uma imagem que roda igual em qualquer máquina. | Ambientes reprodutíveis, deploy consistente, isolar versões de CUDA e bibliotecas. |
| **Kubernetes** | Orquestrador de contêineres: agenda, escala e reinicia serviços em um cluster. | Muitos serviços com alta disponibilidade e escala automática. |
| **Red Hat OpenShift (RHOS)** | Kubernetes empresarial da Red Hat, com segurança, CI/CD e suporte adicionados. | Ambientes corporativos e governamentais que exigem suporte e conformidade. |
| **Terraform** | Descreve a infraestrutura em código (HCL) e a cria em qualquer nuvem. | Reproduzir ambientes, versionar infraestrutura. (*Fork* aberto: OpenTofu.) |
| **Ansible** | Automação de configuração por arquivos YAML, sem agente nos servidores (usa SSH). | Instalar e configurar pacotes em vários servidores. |

---

## 10. Monitoramento e observabilidade

| Serviço | O que é | Casos de uso |
| :--- | :--- | :--- |
| **Grafana** | Plataforma open source de dashboards, que lê de Prometheus, Loki, bancos SQL e outros. | Dashboards unificados de métricas, logs e dados de negócio. |
| **Better Stack** | Monitoramento de disponibilidade, logs e gestão de incidentes, com plano acessível. | Saber se o serviço caiu e ser avisado, com *status page* pública. |
| **New Relic** | Plataforma SaaS de observabilidade e APM (desempenho de aplicações). | Encontrar gargalos em aplicações em produção. |
| **Datadog** | Plataforma SaaS completa de métricas, logs, traces e segurança. | Observabilidade de todo o ambiente em uma ferramenta (cara em escala). |
| **Dynatrace** | Observabilidade empresarial com instrumentação automática e IA para achar causa raiz. | Grandes ambientes corporativos com muitas dependências. |
| **SigNoz** | Alternativa open source ao Datadog, nativa do OpenTelemetry. | Métricas, logs e traces auto-hospedados, sem custo de licença. |

---

## Quais delas podem ser incorporados ao projeto?

**Contexto resumido:** o projeto treina e usa um detector YOLO-OBB para localizar faixas de pedestre e outras sinalizações horizontais em ortofotos de Curitiba, cruza o resultado com dados do OpenStreetMap, revisa as detecções com um VLM local (Qwen3-VL, em máquinas com cerca de 8 GB de RAM e sem GPU dedicada) e entrega o resultado a um órgão público (IPPUC) como camadas geográficas. O volume é de uma cidade, não de uma plataforma de milhões de usuários.

### Faz sentido agora

- **Hugging Face Datasets e Kaggle Datasets.** O projeto já produz um dataset anotado de ortofotos, com negativos e faixas extraídas do OSM. Publicar o dataset e os pesos do modelo (versionados, com licença) cumpre o objetivo de realizar contribuições positivas e impactantes, e achar datasets públicos de imagens aéreas pode ajudar no treino. O Google Dataset Search pode servir para a busca inicial.
- **Google Colab e Kaggle Notebooks.** A máquina de desenvolvimento tem GPU, mas nem todos os integrantes têm, e o próprio projeto já assume hardware modesto. O uso do Google Colab já está sendo feito por parte dos integrantes. A GPU gratuita desses serviços permite treinos e experimentos curtos sem comprar nada. **Jupyter** já está em uso (`notebooks/`).
- **PostgreSQL com PostGIS.** É a ferramenta que mais acrescenta valor ao projeto, e o que tem a melhor jusitificativa para ser usado. Hoje as detecções vivem em arquivos; guardá-las em tabelas com geometria permite consultas espaciais ("faixas a menos de 20 m de um cruzamento do OSM", "faixas por bairro"), comparação entre anos e entrega direta ao QGIS, que o repositório já documenta. Para volumes pequenos, um GeoPackage resolve, e o PostGIS entra quando houver mais de uma pessoa escrevendo ou consultando os mesmos dados.
- **Docker.** O documento de otimização mostra que a combinação CUDA 13, PyTorch, ONNX Runtime e TensorRT é frágil: uma versão errada faz o provedor CUDA cair silenciosamente para CPU. Uma imagem versionada elimina o "na minha máquina funciona" e deixa o próximo grupo reproduzir o ambiente.
- **Miro** (opcional). Útil para oficinas de levantamento com o IPPUC.

### Usos futuros

- **Qdrant ou pgvector, com LlamaIndex (ou LangChain).** O repositório já tem um estudo de *few-shot* com as normas do CONTRAN e uma decisão sobre qual LLM usar na revisão. Se a revisão passar a **consultar as normas** (RAG) ou buscar recortes parecidos já revisados, um banco vetorial vira necessário. Como o PostgreSQL provavelmente já estará em uso, **pgvector** é o caminho mais simples; Qdrant só se a busca crescer. O LlamaIndex é mais adequado que o LangChain para esse caso, por ser focado em indexação de documentos.
- **LangGraph.** Se o pipeline de revisão virar um fluxo com etapas condicionais (detectar → classificar → pedir segunda opinião a um modelo maior quando a confiança for baixa → aprovação humana), um grafo com estado é mais claro do que um script cheio de `if`s. Hoje isso seria exagero.
- **Apache Airflow** (ou um agendador equivalente). Se o IPPUC receber novas ortofotos a cada ano e o ciclo "baixar → fatiar → detectar → classificar → publicar" precisar ser repetido e monitorado, vale transformá-lo em um fluxo agendado. Para uma execução esporádica, os scripts atuais bastam. **dbt** só faz sentido junto de um warehouse, o que não é o caso hoje.
- **Grafana ou Metabase/Superset, e Power BI.** Power BI é a escolha realista se o IPPUC já usa o ecossistema Microsoft, mas seu suporte a mapas é limitado. Grafana, Metabase ou Superset são gratuitos e podem rodar junto do PostgreSQL. Tableau não se justifica pelo custo.
- **Hetzner ou Cloud Run (GCP), e Modal.** Se for preciso hospedar uma API de inferência ou um painel, um **VPS Hetzner** é o caminho de menor custo e permite até alugar GPU. **Cloud Run** é bom se o uso for esporádico (escala a zero), e **Modal** serve para rodar treinos e lotes de inferência em GPU pagando só pelo tempo usado. Convém revisar as exigências de localização e proteção dos dados antes de escolher.
- **Google Earth Engine e BigQuery GIS.** Interessantes para análise espacial em escala ou para combinar com imagens de satélite, mas só se o escopo sair das ortofotos municipais.
- **n8n.** Pode automatizar avisos (por exemplo, "o treino terminou", "chegaram novas imagens") e a integração entre serviços, caso as tarefas manuais passem a ser frequentes.
- **Dify.** Pode servir para montar rapidamente um protótipo de interface de revisão com LLM para usuários não técnicos, antes de investir em uma aplicação própria.
- **Better Stack ou Grafana**, se o serviço for ao ar. Só se houver algo em produção que precise de aviso quando cair.
