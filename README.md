# 📊 Data Engineering Pipeline — Modern Data Platform

Projeto de engenharia de dados que implementa um **pipeline completo de dados** inspirado em arquiteturas modernas de Data Platforms.

O sistema realiza ingestão, limpeza, validação, transformação e disponibilização de dados através de API e camada analítica para dashboards.

---

# 🚀 Arquitetura do Projeto

O pipeline segue uma arquitetura em camadas inspirada na **:contentReference[oaicite:0]{index=0}**:
Data Sources
↓
Ingestion Layer
↓
Raw Data
↓
Data Cleaning
↓
Trusted Layer
↓
Data Transformation
↓
Analytics Layer
↓
API / BI Tools


---

# 🧰 Tecnologias Utilizadas

Este projeto utiliza ferramentas comuns no ecossistema moderno de engenharia de dados:

- Python
- :contentReference[oaicite:1]{index=1}
- :contentReference[oaicite:2]{index=2}
- :contentReference[oaicite:3]{index=3}
- :contentReference[oaicite:4]{index=4}
- :contentReference[oaicite:5]{index=5}

---

# 📂 Estrutura do Projeto
projetodados/
│
├── ingestion/ # Extração de dados (API, CSV, DB)
├── processing/ # Limpeza, validação e transformação
├── pipeline/ # Orquestração do pipeline
├── api/ # API para acesso aos dados
├── storage/
│ ├── raw/ # Dados brutos
│ ├── trusted/ # Dados limpos e confiáveis
│ └── analytics/ # Dados agregados para análise
│
├── tests/ # Testes unitários, integração e qualidade
├── power_bi/ # Dashboard analítico
├── docker/ # Configuração de containers
│
└── README.md


---

# 🔄 Pipeline de Dados

O pipeline executa as seguintes etapas:

### 1️⃣ Ingestion
Extração de dados a partir de diferentes fontes:

- CSV
- APIs
- Banco de dados

Os dados são armazenados na camada **Raw**.

---

### 2️⃣ Data Cleaning

Processamento inicial para garantir qualidade dos dados:

- padronização de colunas
- remoção de duplicados
- tratamento de valores nulos
- conversão de datas

Os dados são então armazenados na camada **Trusted**.

---

### 3️⃣ Data Validation

Validação da integridade e consistência dos dados antes das transformações.

---

### 4️⃣ Data Transformation

Criação de datasets analíticos e métricas importantes para análise.

Exemplos de métricas:

- total de vendas por produto
- ticket médio
- tempo médio de entrega
- avaliação média de clientes

---

### 5️⃣ Analytics Layer

Datasets finais utilizados para dashboards:

- `orders_analytics.csv`
- `customer_metrics.csv`
- `product_metrics.csv`
- `category_metrics.csv`

---

# 🌐 API de Dados

O projeto expõe os dados através de uma API construída com **:contentReference[oaicite:6]{index=6}**.

Endpoints disponíveis:
/customers
/orders
/order_items
/products
/sellers
/payments
/reviews
/geolocation
/category_translation

