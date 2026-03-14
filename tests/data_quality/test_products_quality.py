import pandas as pd

# Carrega dados limpos
products = pd.read_csv("storage/trusted/products_clean.csv")

def test_no_null_product_id():
    """Product ID nunca nulo"""
    assert products["product_id"].isnull().sum() == 0, "Product ID nulo encontrado"

def test_product_category_not_null():
    """Categoria nunca nula"""
    assert products["product_category_name"].isnull().sum() == 0, "Categoria nula encontrada"

def test_numeric_columns_positive():
    """Campos numéricos não podem ter valores negativos"""
    numeric_cols = ["product_name_lenght", "product_description_lenght", "product_photos_qty",
                    "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
    for col in numeric_cols:
        assert (products[col].fillna(0) >= 0).all(), f"Valores negativos encontrados em {col}"

def test_no_duplicate_product_id():
    """Não existem IDs de produto duplicados"""
    assert products["product_id"].duplicated().sum() == 0, "Duplicados encontrados em product_id"
