# 📊 Modern Data Platform Pipeline

Projeto de Engenharia de Dados que implementa um pipeline completo **end-to-end**, desde a ingestão até a visualização de dados em um dashboard interativo.

O objetivo é demonstrar a construção de uma **plataforma de dados moderna**, organizada em camadas e com exposição de dados via API e visualização analítica.

---

# 🚀 Visão Geral

O projeto simula um ambiente real de engenharia de dados, onde dados de múltiplas fontes são:

1. ingeridos
2. limpos
3. validados
4. transformados
5. disponibilizados para análise

---

# 🏗 Arquitetura

O pipeline segue uma arquitetura inspirada em plataformas modernas de dados.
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
API
↓
Interactive Dashboard


---

# 🧰 Tecnologias Utilizadas

O projeto foi desenvolvido utilizando:

- Python
- Pandas
- DuckDB
- FastAPI
- Streamlit
- Plotly
- Docker
- Pytest

Essas ferramentas são comuns em ambientes modernos de engenharia de dados.

---

# 📂 Estrutura do Projeto
modern-data-platform-pipeline
│
├── api # API para acesso aos dados
├── ingestion # Scripts de ingestão de dados
├── pipeline # Orquestração do pipeline
├── processing # Limpeza, validação e transformação
├── dashboard # Dashboard interativo
├── storage
│ ├── raw # Dados brutos
│ ├── trusted # Dados limpos
│ └── analytics # Dados prontos para análise
│
├── tests # Testes unitários e integração
├── requirements.txt
└── README.md


---

# 🔄 Pipeline de Dados

O pipeline executa as seguintes etapas:

### 1️⃣ Ingestion

Coleta dados de diferentes fontes:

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

Os dados são armazenados na camada **Trusted**.

---

### 3️⃣ Data Validation

Validação da integridade dos dados antes das transformações.

---

### 4️⃣ Data Transformation

Criação de métricas analíticas, como:

- total de vendas por produto
- ticket médio
- tempo médio de entrega
- avaliação média de clientes

Os resultados são armazenados na camada **Analytics**.

---

# 🌐 API de Dados

O projeto disponibiliza os dados através de uma API desenvolvida com **FastAPI**.

Exemplos de endpoints:
/customers
/orders
/products
/sellers
/payments
/reviews


---

# 📊 Dashboard

Os dados transformados podem ser explorados em um dashboard interativo criado com **Streamlit** e **Plotly**.

O dashboard permite visualizar:

- vendas por categoria
- produtos mais vendidos
- métricas de clientes
- distribuição de avaliações
- indicadores de performance

---

### 2️⃣ Instalar dependências
pip install -r requirements.txt

---
### 3️⃣ Executar pipeline
python pipeline/run_pipeline.py

---
### 4️⃣ Iniciar API
uvicorn api.main:app --reload

---
### 5️⃣ Iniciar dashboard
streamlit run dashboard/app.py

---
# 🧪 Testes

O projeto inclui testes para garantir qualidade e confiabilidade do pipeline.

Estrutura:
tests
├── unit
├── integration
└── data_quality


---

# 🎯 Objetivo do Projeto

Este projeto foi desenvolvido para demonstrar conceitos importantes de **engenharia de dados**, incluindo:

- construção de pipelines de dados
- arquitetura em camadas
- transformação de dados
- disponibilização via API
- visualização analítica
- testes e qualidade de dados

---

# 👩‍💻 Autora Samara Paloma

Projeto desenvolvido como estudo prático de Engenharia de Dados.



