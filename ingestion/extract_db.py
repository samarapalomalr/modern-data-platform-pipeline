import os
import pandas as pd
import duckdb

# Diretório RAW e banco DuckDB
RAW_PATH = os.path.join(os.path.dirname(__file__), "../storage/raw")
DB_FILE = os.path.join(RAW_PATH, "olist.duckdb")

os.makedirs(RAW_PATH, exist_ok=True)

# Conecta/Cria banco DuckDB
con = duckdb.connect(DB_FILE)
print(f"Banco DuckDB criado em {DB_FILE}")

# Lista de CSVs que queremos transformar em tabelas
csv_files = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv"
}

ARCHIVE_PATH = os.path.join(os.path.dirname(__file__), "../archive")

# Importa CSVs e cria tabelas no DuckDB
for table_name, file_name in csv_files.items():
    file_path = os.path.join(ARCHIVE_PATH, file_name)
    try:
        df = pd.read_csv(file_path)
        # Cria tabela no DuckDB
        con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM df")
        # Exporta tabela para CSV também
        output_csv = os.path.join(RAW_PATH, f"{table_name}_db.csv")
        df.to_csv(output_csv, index=False)
        print(f"Tabela '{table_name}' criada com {len(df)} registros e exportada para {output_csv}")
    except Exception as e:
        print(f"Erro ao criar tabela '{table_name}': {e}")

con.close()
print("Importação para DuckDB concluída com sucesso!")

