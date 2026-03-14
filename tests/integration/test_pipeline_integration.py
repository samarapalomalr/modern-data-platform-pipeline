import pandas as pd
import os

# Caminho base do projeto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

# Caminhos das camadas
TRUSTED_PATH = os.path.join(BASE_DIR, "storage", "trusted")
ANALYTICS_PATH = os.path.join(BASE_DIR, "storage", "analytics")

# Arquivos esperados
TRUSTED_FILES = {
    "customers": "customers_clean.csv",
    "orders": "orders_clean.csv",
    "order_items": "order_items_clean.csv",
    "products": "products_clean.csv",
    "sellers": "sellers_clean.csv",
    "payments": "payments_clean.csv",
    "reviews": "reviews_clean.csv",
    "geolocation": "geolocation_clean.csv",
    "category_translation": "category_translation_clean.csv"
}

ANALYTICS_FILES = {
    "orders_analytics": "orders_analytics.csv",
    "customer_metrics": "customer_metrics.csv",
    "product_metrics": "product_metrics.csv",
    "category_metrics": "category_metrics.csv"
}

# Carrega arquivos trusted
trusted_dfs = {}
for key, file in TRUSTED_FILES.items():
    path = os.path.join(TRUSTED_PATH, file)
    trusted_dfs[key] = pd.read_csv(path)

# Carrega arquivos analytics
analytics_dfs = {}
for key, file in ANALYTICS_FILES.items():
    path = os.path.join(ANALYTICS_PATH, file)
    analytics_dfs[key] = pd.read_csv(path)


# ---------- TESTES DE INTEGRAÇÃO ----------

def test_trusted_files_exist():
    """Verifica se todos os arquivos da camada trusted existem e têm linhas"""
    for key, df in trusted_dfs.items():
        assert df.shape[0] > 0, f"{key} está vazio ou não carregou"

def test_analytics_files_exist():
    """Verifica se todos os arquivos de analytics existem e têm linhas"""
    for key, df in analytics_dfs.items():
        assert df.shape[0] > 0, f"{key} está vazio ou não carregou"

def test_orders_customers_integrity():
    """Verifica se todos os orders referenciam um customer válido"""
    orders = trusted_dfs["orders"]
    customers = trusted_dfs["customers"]
    missing = set(orders["customer_id"]) - set(customers["customer_id"])
    assert len(missing) == 0, f"Orders referenciam customers inexistentes: {missing}"

def test_order_items_orders_products_integrity():
    """Verifica se order_items referenciam orders e products existentes"""
    order_items = trusted_dfs["order_items"]
    orders = trusted_dfs["orders"]
    products = trusted_dfs["products"]

    missing_orders = set(order_items["order_id"]) - set(orders["order_id"])
    missing_products = set(order_items["product_id"]) - set(products["product_id"])

    assert len(missing_orders) == 0, f"Order_items referenciam orders inexistentes: {missing_orders}"
    assert len(missing_products) == 0, f"Order_items referenciam products inexistentes: {missing_products}"

def test_numeric_columns_non_negative():
    """Verifica se colunas numéricas críticas são não-negativas"""
    payments = trusted_dfs["payments"]
    order_items = trusted_dfs["order_items"]
    products = trusted_dfs["products"]

    assert (payments["payment_value"] >= 0).all(), "Valores de payment_value negativos encontrados"
    assert (order_items["price"] >= 0).all(), "Valores de price negativos encontrados"
    assert (order_items["freight_value"] >= 0).all(), "Valores de freight_value negativos encontrados"
    numeric_product_cols = ["product_photos_qty", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
    for col in numeric_product_cols:
        assert (products[col].fillna(0) >= 0).all(), f"Valores negativos encontrados em {col}"

def test_analytics_consistency():
    """Verifica consistência básica entre analytics e trusted"""
    customer_metrics = analytics_dfs["customer_metrics"]
    product_metrics = analytics_dfs["product_metrics"]
    category_metrics = analytics_dfs["category_metrics"]

    # Número de customers únicos na camada analytics deve ser igual ao trusted
    assert customer_metrics["customer_id"].nunique() == trusted_dfs["customers"].shape[0], \
        "Número de customers em customer_metrics inconsistente"

    # Número de produtos únicos na camada analytics deve ser igual ao trusted
    assert product_metrics["product_id"].nunique() == trusted_dfs["products"].shape[0], \
        "Número de products em product_metrics inconsistente"

    # Número de categorias em category_metrics deve ser consistente
    categories_trusted = trusted_dfs["category_translation"]["product_category_name_english"].nunique()
    assert category_metrics.shape[0] >= categories_trusted, \
        "Número de categorias em category_metrics inconsistente"
