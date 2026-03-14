import sys
import os

# Adiciona a raiz do projeto ao sys.path para importar processing
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

import pandas as pd
import pytest
from processing.transform_data import merge_orders_items_products, fill_missing_categories

# --- Dados de teste ---
orders_sample = pd.DataFrame({
    "order_id": [1, 2],
    "customer_id": ["c1", "c2"]
})

order_items_sample = pd.DataFrame({
    "order_id": [1, 2],
    "product_id": ["p1", "p2"],
    "price": [100, 200]
})

products_sample = pd.DataFrame({
    "product_id": ["p1", "p2"],
    "product_category_name": ["cat1", None]
})

# --- Testes unitários ---
def test_merge_orders_items_products():
    merged = merge_orders_items_products(orders_sample, order_items_sample, products_sample)
    # Verifica se as colunas essenciais existem
    assert "customer_id" in merged.columns
    assert "price" in merged.columns
    assert "product_category_name" in merged.columns
    # Verifica o número de linhas
    assert merged.shape[0] == 2

def test_fill_missing_categories():
    df = products_sample.copy()
    filled = fill_missing_categories(df)
    # Não deve haver valores nulos
    assert filled["product_category_name"].isnull().sum() == 0
    # O valor None deve ter sido preenchido com 'unknown'
    assert filled.loc[filled["product_id"] == "p2", "product_category_name"].iloc[0] == "unknown"

