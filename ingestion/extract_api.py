import os
import json
import pandas as pd

# Diretório de saída RAW
RAW_PATH = os.path.join(os.path.dirname(__file__), "../storage/raw")
os.makedirs(RAW_PATH, exist_ok=True)

# Lista de arquivos que simularemos como "API"
csv_files = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv"
}

ARCHIVE_PATH = os.path.join(os.path.dirname(__file__), "../archive")

for key, file_name in csv_files.items():
    file_path = os.path.join(ARCHIVE_PATH, file_name)
    
    try:
        # Lê CSV
        df = pd.read_csv(file_path)
        # Converte para JSON (orientação records → lista de dicionários)
        data_json = df.to_dict(orient="records")
        
        # Salva em RAW como JSON
        output_file = os.path.join(RAW_PATH, f"{key}_api.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data_json, f, ensure_ascii=False, indent=4)
        
        print(f"Arquivo {output_file} gerado com {len(data_json)} registros")
    
    except Exception as e:
        print(f"Erro ao processar {file_name}: {e}")

print("Extração tipo 'API' concluída com sucesso!")
