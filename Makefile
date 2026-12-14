.PHONY: install pipeline sample api dashboard test sql docker clean

install:      ## instala as dependências
	pip install -r requirements.txt

pipeline:     ## pipeline completo (~20 s)
	python -m pipeline.run_pipeline

sample:       ## pipeline rápido com 5 mil pedidos
	python -m pipeline.run_pipeline --sample 5000

api:          ## API em http://localhost:8000/docs
	uvicorn api.main:app --reload

dashboard:    ## dashboard em http://localhost:8501
	streamlit run dashboard/app.py

test:         ## testes unitários, integração e API
	python -m pytest

sql:          ## consultas de exemplo no DuckDB
	duckdb storage/warehouse.duckdb < sql/analytics_queries.sql

docker:       ## sobe pipeline + API + dashboard
	docker compose up --build

clean:        ## apaga as camadas geradas
	rm -rf storage
