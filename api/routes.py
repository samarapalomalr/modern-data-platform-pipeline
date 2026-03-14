import os
import pandas as pd
from fastapi import APIRouter, HTTPException

router = APIRouter()

# Caminho absoluto da pasta trusted
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRUSTED_PATH = os.path.join(BASE_DIR, "../storage/trusted")

# Função auxiliar para ler CSV
def read_csv(file_name: str):
    file_path = os.path.join(TRUSTED_PATH, file_name)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Arquivo {file_name} não encontrado")
    return pd.read_csv(file_path)

# Endpoints para cada CSV
@router.get("/customers")
def get_customers():
    df = read_csv("customers_clean.csv")
    return df.to_dict(orient="records")

@router.get("/orders")
def get_orders():
    df = read_csv("orders_clean.csv")
    return df.to_dict(orient="records")

@router.get("/order_items")
def get_order_items():
    df = read_csv("order_items_clean.csv")
    return df.to_dict(orient="records")

@router.get("/products")
def get_products():
    df = read_csv("products_clean.csv")
    return df.to_dict(orient="records")

@router.get("/sellers")
def get_sellers():
    df = read_csv("sellers_clean.csv")
    return df.to_dict(orient="records")

@router.get("/payments")
def get_payments():
    df = read_csv("payments_clean.csv")
    return df.to_dict(orient="records")

@router.get("/reviews")
def get_reviews():
    df = read_csv("reviews_clean.csv")
    return df.to_dict(orient="records")

@router.get("/geolocation")
def get_geolocation():
    df = read_csv("geolocation_clean.csv")
    return df.to_dict(orient="records")

@router.get("/category_translation")
def get_category_translation():
    df = read_csv("category_translation_clean.csv")
    return df.to_dict(orient="records")

