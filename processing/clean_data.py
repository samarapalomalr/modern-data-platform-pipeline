import os
import pandas as pd
import duckdb

# Diretórios
RAW_PATH = os.path.join(os.path.dirname(__file__), "../storage/raw")
TRUSTED_PATH = os.path.join(os.path.dirname(__file__), "../storage/trusted")
os.makedirs(TRUSTED_PATH, exist_ok=True)

# Conecta DuckDB
DB_FILE = os.path.join(RAW_PATH, "olist.duckdb")
con = duckdb.connect(DB_FILE)

print("Iniciando limpeza de dados...")

# -------------------------------
# 1️⃣ CUSTOMERS
# -------------------------------
customers = pd.read_csv(os.path.join(RAW_PATH, "customers_db.csv"))

# Padroniza colunas
customers.columns = [c.lower() for c in customers.columns]

# Remove duplicados
customers = customers.drop_duplicates(subset=["customer_id"])

# Preenche valores nulos (se houver)
customers["customer_city"].fillna("Unknown", inplace=True)
customers["customer_state"].fillna("Unknown", inplace=True)

# Salva
customers.to_csv(os.path.join(TRUSTED_PATH, "customers_clean.csv"), index=False)
print(f"customers_clean.csv com {len(customers)} registros")

# -------------------------------
# 2️⃣ ORDERS
# -------------------------------
orders = pd.read_csv(os.path.join(RAW_PATH, "orders_db.csv"))
orders.columns = [c.lower() for c in orders.columns]

# Datas
for col in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"]:
    orders[col] = pd.to_datetime(orders[col], errors="coerce")

# Remove duplicados
orders = orders.drop_duplicates(subset=["order_id"])

# Salva
orders.to_csv(os.path.join(TRUSTED_PATH, "orders_clean.csv"), index=False)
print(f"orders_clean.csv com {len(orders)} registros")

# -------------------------------
# 3️⃣ ORDER_ITEMS
# -------------------------------
order_items = pd.read_csv(os.path.join(RAW_PATH, "order_items_db.csv"))
order_items.columns = [c.lower() for c in order_items.columns]

# Remove duplicados
order_items = order_items.drop_duplicates(subset=["order_id", "order_item_id"])

# Preenche preços nulos
order_items["price"].fillna(0, inplace=True)
order_items["freight_value"].fillna(0, inplace=True)

# Salva
order_items.to_csv(os.path.join(TRUSTED_PATH, "order_items_clean.csv"), index=False)
print(f"order_items_clean.csv com {len(order_items)} registros")

# -------------------------------
# 4️⃣ PRODUCTS
# -------------------------------
products = pd.read_csv(os.path.join(RAW_PATH, "products_db.csv"))
products.columns = [c.lower() for c in products.columns]

# Corrige categorias nulas
products["product_category_name"].fillna("unknown", inplace=True)

# Salva
products.to_csv(os.path.join(TRUSTED_PATH, "products_clean.csv"), index=False)
print(f"products_clean.csv com {len(products)} registros")

# -------------------------------
# 5️⃣ SELLERS
# -------------------------------
sellers = pd.read_csv(os.path.join(RAW_PATH, "sellers_db.csv"))
sellers.columns = [c.lower() for c in sellers.columns]

# Remove duplicados
sellers = sellers.drop_duplicates(subset=["seller_id"])

# Salva
sellers.to_csv(os.path.join(TRUSTED_PATH, "sellers_clean.csv"), index=False)
print(f"sellers_clean.csv com {len(sellers)} registros")

# -------------------------------
# 6️⃣ PAYMENTS
# -------------------------------
payments = pd.read_csv(os.path.join(RAW_PATH, "payments_db.csv"))
payments.columns = [c.lower() for c in payments.columns]

# Remove duplicados
payments = payments.drop_duplicates(subset=["order_id", "payment_type"])

# Preenche valores nulos
payments["payment_value"].fillna(0, inplace=True)

# Salva
payments.to_csv(os.path.join(TRUSTED_PATH, "payments_clean.csv"), index=False)
print(f"payments_clean.csv com {len(payments)} registros")

# -------------------------------
# 7️⃣ REVIEWS
# -------------------------------
reviews = pd.read_csv(os.path.join(RAW_PATH, "reviews_db.csv"))
reviews.columns = [c.lower() for c in reviews.columns]

# Datas
reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"], errors="coerce")
reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"], errors="coerce")

# Remove duplicados
reviews = reviews.drop_duplicates(subset=["review_id"])

# Preenche nulos
reviews["review_comment_message"].fillna("", inplace=True)
reviews["review_score"].fillna(0, inplace=True)

# Salva
reviews.to_csv(os.path.join(TRUSTED_PATH, "reviews_clean.csv"), index=False)
print(f"reviews_clean.csv com {len(reviews)} registros")

# -------------------------------
# 8️⃣ GEOLOCATION
# -------------------------------
geolocation = pd.read_csv(os.path.join(RAW_PATH, "geolocation_db.csv"))
geolocation.columns = [c.lower() for c in geolocation.columns]

# Remove duplicados
geolocation = geolocation.drop_duplicates(subset=["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"])

# Salva
geolocation.to_csv(os.path.join(TRUSTED_PATH, "geolocation_clean.csv"), index=False)
print(f"geolocation_clean.csv com {len(geolocation)} registros")

# -------------------------------
# 9️⃣ CATEGORY TRANSLATION
# -------------------------------
category_translation = pd.read_csv(os.path.join(RAW_PATH, "category_translation_db.csv"))
category_translation.columns = [c.lower() for c in category_translation.columns]

# Salva
category_translation.to_csv(os.path.join(TRUSTED_PATH, "category_translation_clean.csv"), index=False)
print(f"category_translation_clean.csv com {len(category_translation)} registros")

print("Limpeza de dados concluída com sucesso!")
