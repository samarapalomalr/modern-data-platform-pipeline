import pandas as pd
import os

# Caminho absoluto relativo à raiz do projeto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
customers_file = os.path.join(BASE_DIR, "storage", "trusted", "customers_clean.csv")

# Carrega dados limpos
customers = pd.read_csv(customers_file)

def test_no_null_customer_columns():
    """Verifica se colunas críticas não possuem valores nulos"""
    critical_cols = [
        "customer_id",
        "customer_unique_id",
        "customer_zip_code_prefix",
        "customer_city",
        "customer_state"
    ]
    for col in critical_cols:
        assert customers[col].isnull().sum() == 0, f"Nulos encontrados em {col}"

def test_no_duplicate_customers():
    """Verifica se não existem customer_id duplicados"""
    assert customers["customer_id"].duplicated().sum() == 0, "Duplicados encontrados em customer_id"

def test_zip_code_prefix_positive():
    """Verifica se o prefixo do CEP é positivo"""
    assert (customers["customer_zip_code_prefix"] > 0).all(), "CEP com valor negativo ou zero encontrado"

