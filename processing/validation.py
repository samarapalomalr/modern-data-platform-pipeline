import os
import pandas as pd

# Diretórios
TRUSTED_PATH = os.path.join(os.path.dirname(__file__), "../storage/trusted")
ANALYTICS_PATH = os.path.join(os.path.dirname(__file__), "../storage/analytics")

print("Iniciando validação de dados...")

# Lista de arquivos para validar
files_to_check = [
    "customers_clean.csv",
    "orders_clean.csv",
    "order_items_clean.csv",
    "products_clean.csv",
    "sellers_clean.csv",
    "payments_clean.csv",
    "reviews_clean.csv",
    "geolocation_clean.csv",
    "category_translation_clean.csv"
]

# -------------------------------
# 1️⃣ Validação de nulos e duplicados
# -------------------------------
for file in files_to_check:
    df = pd.read_csv(os.path.join(TRUSTED_PATH, file))
    print(f"\nValidando {file}:")
    print(f" - Total registros: {len(df)}")
    print(f" - Duplicados: {df.duplicated().sum()}")
    print(f" - Valores nulos por coluna:\n{df.isnull().sum()}")

# -------------------------------
# 2️⃣ Integridade de chaves (ex.: orders -> customers, order_items -> orders)
# -------------------------------
orders = pd.read_csv(os.path.join(TRUSTED_PATH, "orders_clean.csv"))
customers = pd.read_csv(os.path.join(TRUSTED_PATH, "customers_clean.csv"))
order_items = pd.read_csv(os.path.join(TRUSTED_PATH, "order_items_clean.csv"))
products = pd.read_csv(os.path.join(TRUSTED_PATH, "products_clean.csv"))
sellers = pd.read_csv(os.path.join(TRUSTED_PATH, "sellers_clean.csv"))

# Verifica se todos os customer_id em orders existem em customers
missing_customers = set(orders["customer_id"]) - set(customers["customer_id"])
print(f"\nCustomers referenciados em orders não encontrados em customers_clean: {len(missing_customers)}")

# Verifica se todos os order_id em order_items existem em orders
missing_orders = set(order_items["order_id"]) - set(orders["order_id"])
print(f"Orders referenciados em order_items não encontrados em orders_clean: {len(missing_orders)}")

# Verifica se todos os product_id em order_items existem em products
missing_products = set(order_items["product_id"]) - set(products["product_id"])
print(f"Products referenciados em order_items não encontrados em products_clean: {len(missing_products)}")

# Verifica se todos os seller_id em order_items existem em sellers
missing_sellers = set(order_items["seller_id"]) - set(sellers["seller_id"])
print(f"Sellers referenciados em order_items não encontrados em sellers_clean: {len(missing_sellers)}")

print("\nValidação de dados concluída com sucesso!")
