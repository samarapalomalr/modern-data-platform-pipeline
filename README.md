<h1 align="center">📊 Modern Data Platform Pipeline</h1>

<p align="center">
  <b>Pipeline de dados ponta a ponta sobre o e-commerce brasileiro Olist (100 mil pedidos):</b><br/>
  ingestão → limpeza → qualidade de dados → modelagem analítica → warehouse SQL → API → dashboard.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white"/>
  <img src="https://img.shields.io/badge/DuckDB-FFF000?style=for-the-badge&logo=duckdb&logoColor=black"/>
  <img src="https://img.shields.io/badge/Parquet-50ABF1?style=for-the-badge&logo=apacheparquet&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white"/>
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white"/>
</p>

---

## 🏗️ Arquitetura

```mermaid
flowchart LR
    A[9 CSVs Olist] -->|extract| B[(RAW<br/>dados brutos + linhagem)]
    B -->|clean| C[(TRUSTED<br/>limpos e tipados)]
    C -->|validate| D{28 regras de<br/>qualidade}
    D -->|transform| E[(ANALYTICS<br/>fatos + agregados)]
    E --> F[DuckDB<br/>warehouse SQL]
    E --> G[API FastAPI]
    E --> H[Dashboard Streamlit]
```

| Camada | O que tem | Formato |
|---|---|---|
| **raw** | cópia fiel das fontes + `_source_file` e `_ingested_at` | Parquet |
| **trusted** | tipos corretos, CEP com 5 dígitos, cidades normalizadas, sem duplicatas, categorias traduzidas, geolocalização agregada por CEP (1 mi → 19 mil linhas) | Parquet |
| **analytics** | `fact_orders` (1 linha por pedido), `fact_order_items` (1 por item) e 7 agregados: vendas mensais, categorias, estados, vendedores, clientes (RFM), pagamentos, atraso × nota | Parquet |
| **warehouse** | as 3 camadas como schemas `raw`, `trusted` e `analytics` num arquivo DuckDB | DuckDB |

O pipeline completo roda em **~20 segundos** e grava metadados de cada execução (duração e linhas por etapa) em `storage/metadata/`.

## 🧪 Qualidade de dados

São **28 regras declarativas** (`processing/validation.py`), divididas em dois níveis:
- **error** (quebra o pipeline): chaves únicas, integridade referencial (pedido → cliente, item → produto/vendedor, pagamento/avaliação → pedido), domínios aceitos e valores não negativos;
- **warning** (registrado no relatório): anomalias reais do dataset, como 166 pedidos postados antes da compra, 8 "entregues" sem data e 249 pedidos cujo pagamento não bate com itens + frete.

O relatório fica em `storage/metadata/quality_report.json`, em `GET /api/v1/quality` e na aba **Qualidade & pipeline** do dashboard.

## 📈 O que os dados mostram

| Indicador | Valor |
|---|---|
| Receita (itens + frete, sem cancelados) | **R$ 15,74 mi** em 98.207 pedidos |
| Ticket médio | R$ 160,23 |
| Entregas no prazo | 93,2% |
| Participação de SP na receita | 37,4% |
| Clientes que compraram 2+ vezes | ~3% |

💡 **O atraso derruba a satisfação:** pedidos entregues com mais de 7 dias de atraso têm nota média **1,70**, contra **4,31** dos que chegam bem antes do prazo.

## 🖥️ Dashboard

Feito em Streamlit com **tema claro**, filtros de período, estado e categoria, e 4 abas:
- **Visão geral:** KPIs com variação em relação ao período anterior, receita e pedidos por mês, mapa por estado e formas de pagamento;
- **Produtos & vendedores:** categorias que mais faturam, gráfico preço × satisfação e ranking de vendedores;
- **Clientes & entregas:** atraso × nota, distribuição das notas e tempo de entrega por estado;
- **Qualidade & pipeline:** arquitetura, resultado das 28 regras e duração de cada etapa.

## 🌐 API (`/api/v1`)

Documentação interativa em `http://localhost:8000/docs`. Todos os endpoints aceitam os filtros `start`/`end` (`YYYY-MM`), `state` (`SP,RJ`) e `category`.

| Endpoint | Descrição |
|---|---|
| `GET /health` | status, pedidos carregados e última execução do pipeline |
| `GET /kpis` | KPIs do período + variação em relação ao período anterior |
| `GET /sales/monthly` | série mensal (receita, pedidos, ticket, nota, prazo) |
| `GET /categories` · `/sellers/top` · `/states` | rankings |
| `GET /payments` · `/delivery/reviews` | mix de pagamento e atraso × nota |
| `GET /orders?limit=&offset=&status=` | pedidos paginados |
| `GET /orders/{id}` · `/customers/{id}` | detalhe de pedido e de cliente |
| `GET /quality` · `/pipeline/runs` | relatório de qualidade e histórico de execuções |

A API e o dashboard usam as **mesmas consultas** (`core/queries.py`), então os números sempre batem.

## 🚀 Como rodar

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

python -m pipeline.run_pipeline              # pipeline completo (~20 s)
python -m pipeline.run_pipeline --sample 5000   # versão rápida
streamlit run dashboard/app.py               # http://localhost:8501
uvicorn api.main:app --reload                # http://localhost:8000/docs
```

Também dá para rodar só algumas etapas (`--steps transform warehouse`), usar o `Makefile` (`make pipeline`, `make dashboard`, `make test`) ou subir tudo com **Docker**:

```bash
docker compose up --build   # pipeline → API (8000) + dashboard (8501)
```

**SQL no warehouse:** `duckdb storage/warehouse.duckdb < sql/analytics_queries.sql`

## ✅ Testes e CI

```bash
python -m pytest
```
- **unitários:** limpeza, regras de qualidade e transformações, com um mini e-commerce sintético que cobre os casos difíceis (pagamento dividido, avaliação repetida, pedido cancelado, entrega atrasada);
- **integração:** roda o pipeline de verdade com 300 pedidos numa pasta temporária e confere cada camada (por exemplo, a receita do fato bate centavo a centavo com a camada trusted);
- **API:** endpoints, paginação, validação de parâmetros e 404.

O GitHub Actions roda os testes e o pipeline em modo amostra a cada push.

## 📂 Estrutura

```
├── core/            configuração, leitura/escrita das camadas, consultas compartilhadas
├── ingestion/       extract.py: fontes → raw (com modo amostra)
├── processing/      clean.py · validation.py · transform.py · warehouse.py
├── pipeline/        run_pipeline.py: orquestrador com CLI e metadados
├── api/             FastAPI v1
├── dashboard/       Streamlit (tema claro em .streamlit/config.toml)
├── sql/             consultas de exemplo no DuckDB
├── tests/           unit · integration · api
├── archive/         CSVs originais do Olist (fonte)
└── storage/         camadas geradas (fora do Git)
```

## 🔧 O que mudou na versão 2

- O orquestrador antigo só **importava** os módulos de ingestão e transformação, que tinham a lógica dentro de `main()`. Na prática, a ingestão e a transformação **nunca rodavam** pelo pipeline.
- A tabela analítica juntava pedidos, itens, pagamentos e avaliações numa linha só. Isso **repetia valores** em pedidos com vários itens ou várias avaliações. Agora cada métrica é calculada na granularidade correta.
- Pagamentos eram deduplicados por (pedido, tipo), o que **apagava vouchers legítimos**. Agora a chave é (pedido, sequência).
- A API devolvia tabelas inteiras (100 mil linhas) e **quebrava com valores nulos (NaN)**. Agora é paginada, com filtros e JSON seguro.
- Os `fillna(inplace=True)` encadeados deixam de funcionar no pandas 3. A limpeza foi reescrita sem eles.
- O teste de status de pedido rejeitava status válidos do dataset (`unavailable`, `created`, `approved`).
- Os dados gerados (~600 MB) saíram do Git. O dashboard ganhou tema claro e filtros, e o projeto ganhou warehouse DuckDB, Docker, Makefile e CI.

---

<p align="center">Dados: <a href="https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce">Brazilian E-Commerce Public Dataset by Olist</a> · Feito por <b>Samara Paloma</b></p>
