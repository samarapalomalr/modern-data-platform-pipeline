"""Camada TRUSTED: dados limpos, tipados e sem duplicatas.

Cada tabela tem uma função pura (DataFrame → DataFrame), testada em
tests/unit/test_clean.py.
"""
from __future__ import annotations

import unicodedata

import pandas as pd

from core.log import get_logger
from core.settings import Settings
from core.storage import read_table, write_table

log = get_logger()

LINEAGE_COLS = ["_source_file", "_ingested_at"]

ORDER_DATE_COLS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

# Duas categorias do Olist não têm tradução no arquivo oficial
MISSING_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_and_food_preparers",
}


# ------------------------------------------------------------------ utilitários
def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.drop(columns=[c for c in LINEAGE_COLS if c in df.columns])
    out.columns = [str(c).strip().lower() for c in out.columns]
    return out


def strip_accents(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))


def normalize_city(s: pd.Series) -> pd.Series:
    """'  São   Paulo ' → 'sao paulo'"""
    return (
        s.fillna("desconhecida")
        .astype(str)
        .map(strip_accents)
        .str.lower()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )


def normalize_zip(s: pd.Series) -> pd.Series:
    """Prefixo de CEP sempre com 5 dígitos ('1310' → '01310')."""
    return s.astype("string").str.extract(r"(\d+)", expand=False).str.zfill(5)


def pretty_category(name: str) -> str:
    """'cama_mesa_banho' → 'Cama mesa banho'"""
    text = str(name).replace("_", " ").strip()
    return text[:1].upper() + text[1:] if text else text


# ------------------------------------------------------------------ tabelas
def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df).dropna(subset=["customer_id"])
    df = df.drop_duplicates(subset=["customer_id"], keep="last")
    return df.assign(
        customer_zip_code_prefix=normalize_zip(df["customer_zip_code_prefix"]),
        customer_city=normalize_city(df["customer_city"]),
        customer_state=df["customer_state"].astype(str).str.upper().str.strip(),
    ).reset_index(drop=True)


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df).dropna(subset=["order_id", "customer_id"])
    df = df.drop_duplicates(subset=["order_id"], keep="last")
    dates = {c: pd.to_datetime(df[c], errors="coerce") for c in ORDER_DATE_COLS if c in df.columns}
    return df.assign(order_status=df["order_status"].astype(str).str.lower().str.strip(), **dates).reset_index(drop=True)


def clean_order_items(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df).dropna(subset=["order_id", "product_id", "seller_id"])
    df = df.drop_duplicates(subset=["order_id", "order_item_id"], keep="last")
    return df.assign(
        shipping_limit_date=pd.to_datetime(df["shipping_limit_date"], errors="coerce"),
        price=pd.to_numeric(df["price"], errors="coerce").fillna(0.0),
        freight_value=pd.to_numeric(df["freight_value"], errors="coerce").fillna(0.0),
    ).reset_index(drop=True)


def clean_products(df: pd.DataFrame, translation: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df).dropna(subset=["product_id"]).drop_duplicates(subset=["product_id"], keep="last")
    # corrige o "lenght" do dataset original
    df = df.rename(columns=lambda c: c.replace("lenght", "length"))
    category = df["product_category_name"].fillna("sem_categoria").astype(str).str.strip()

    tr = normalize_columns(translation)
    mapping = dict(zip(tr["product_category_name"], tr["product_category_name_english"]))
    mapping.update(MISSING_TRANSLATIONS)
    mapping["sem_categoria"] = "uncategorized"

    return df.assign(
        product_category_name=category,
        category_en=category.map(mapping).fillna(category),
        category_pt=category.map(pretty_category),
    ).reset_index(drop=True)


def clean_sellers(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df).dropna(subset=["seller_id"]).drop_duplicates(subset=["seller_id"], keep="last")
    return df.assign(
        seller_zip_code_prefix=normalize_zip(df["seller_zip_code_prefix"]),
        seller_city=normalize_city(df["seller_city"]),
        seller_state=df["seller_state"].astype(str).str.upper().str.strip(),
    ).reset_index(drop=True)


def clean_payments(df: pd.DataFrame) -> pd.DataFrame:
    """Um pedido pode ter vários pagamentos (ex.: cartão + vouchers).
    A chave é (order_id, payment_sequential). A versão antiga deduplicava por
    (order_id, payment_type) e apagava pagamentos legítimos."""
    df = normalize_columns(df).dropna(subset=["order_id"])
    df = df.drop_duplicates(subset=["order_id", "payment_sequential"], keep="last")
    return df.assign(
        payment_type=df["payment_type"].astype(str).str.lower().str.strip(),
        payment_value=pd.to_numeric(df["payment_value"], errors="coerce").fillna(0.0),
        payment_installments=pd.to_numeric(df["payment_installments"], errors="coerce").fillna(1).astype(int),
    ).reset_index(drop=True)


def clean_reviews(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df).dropna(subset=["review_id", "order_id"])
    df = df.assign(
        review_creation_date=pd.to_datetime(df["review_creation_date"], errors="coerce"),
        review_answer_timestamp=pd.to_datetime(df["review_answer_timestamp"], errors="coerce"),
        review_score=pd.to_numeric(df["review_score"], errors="coerce"),
        review_comment_title=df["review_comment_title"].fillna(""),
        review_comment_message=df["review_comment_message"].fillna(""),
    )
    # a mesma avaliação pode aparecer repetida: fica a resposta mais recente
    df = df.sort_values("review_answer_timestamp").drop_duplicates(subset=["review_id", "order_id"], keep="last")
    return df.dropna(subset=["review_score"]).reset_index(drop=True)


def clean_geolocation(df: pd.DataFrame) -> pd.DataFrame:
    """1 milhão de linhas com muitas coordenadas por CEP → 1 linha por prefixo de CEP
    (mediana das coordenadas, estado mais frequente)."""
    df = normalize_columns(df).assign(
        geolocation_zip_code_prefix=lambda d: normalize_zip(d["geolocation_zip_code_prefix"]),
        geolocation_state=lambda d: d["geolocation_state"].astype(str).str.upper(),
    )
    # coordenadas fora do território brasileiro são ruído do dataset
    df = df[df["geolocation_lat"].between(-34, 6) & df["geolocation_lng"].between(-75, -34)]
    grouped = df.groupby("geolocation_zip_code_prefix")
    out = grouped.agg(lat=("geolocation_lat", "median"), lng=("geolocation_lng", "median"))
    out["state"] = grouped["geolocation_state"].agg(lambda s: s.mode().iat[0])
    return out.reset_index().rename(columns={"geolocation_zip_code_prefix": "zip_code_prefix"})


# ------------------------------------------------------------------ execução
def clean_all(settings: Settings) -> dict[str, int]:
    raw = lambda name: read_table(settings, "raw", name)  # noqa: E731
    translation = raw("category_translation")
    cleaned = {
        "customers": clean_customers(raw("customers")),
        "orders": clean_orders(raw("orders")),
        "order_items": clean_order_items(raw("order_items")),
        "products": clean_products(raw("products"), translation),
        "sellers": clean_sellers(raw("sellers")),
        "payments": clean_payments(raw("payments")),
        "reviews": clean_reviews(raw("reviews")),
        "geolocation": clean_geolocation(raw("geolocation")),
    }
    counts = {}
    for name, df in cleaned.items():
        write_table(df, settings, "trusted", name)
        counts[name] = len(df)
        log.info("  trusted.%-18s %10s linhas", name, f"{len(df):,}".replace(",", "."))
    return counts
