"""Camada RAW: ingestão dos arquivos de origem (dataset público Olist, e-commerce brasileiro).

Cada arquivo vira uma tabela na camada raw, sem alterar o conteúdo, só com
colunas de linhagem (`_source_file`, `_ingested_at`).

Modo amostra (`--sample N`): sorteia N pedidos e leva junto apenas os
clientes, itens, produtos, vendedores, pagamentos e avaliações ligados a eles,
mantendo a integridade referencial. Serve para testes e para a CI rodarem em segundos.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from core.log import get_logger
from core.settings import Settings
from core.storage import write_table

log = get_logger()

SOURCES: dict[str, str] = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

# CEPs têm zero à esquerda: lidos como texto para não perder dígitos
DTYPES: dict[str, dict[str, str]] = {
    "customers": {"customer_zip_code_prefix": "string"},
    "sellers": {"seller_zip_code_prefix": "string"},
    "geolocation": {"geolocation_zip_code_prefix": "string"},
}


def read_source(settings: Settings, table: str) -> pd.DataFrame:
    path = settings.source_dir / SOURCES[table]
    if not path.exists():
        raise FileNotFoundError(
            f"Arquivo de origem não encontrado: {path}. Os CSVs do Olist devem estar em '{settings.source_dir}'."
        )
    return pd.read_csv(path, dtype=DTYPES.get(table), low_memory=False)


def sample_tables(tables: dict[str, pd.DataFrame], n_orders: int, seed: int = 42) -> dict[str, pd.DataFrame]:
    """Recorta um subconjunto consistente a partir de N pedidos sorteados."""
    orders = tables["orders"]
    orders = orders.sample(n=min(n_orders, len(orders)), random_state=seed)
    ids = set(orders["order_id"])
    items = tables["order_items"][tables["order_items"]["order_id"].isin(ids)]
    customers = tables["customers"][tables["customers"]["customer_id"].isin(orders["customer_id"])]
    sellers = tables["sellers"][tables["sellers"]["seller_id"].isin(items["seller_id"])]
    zips = set(customers["customer_zip_code_prefix"]) | set(sellers["seller_zip_code_prefix"])
    return {
        "orders": orders,
        "order_items": items,
        "customers": customers,
        "products": tables["products"][tables["products"]["product_id"].isin(items["product_id"])],
        "sellers": sellers,
        "payments": tables["payments"][tables["payments"]["order_id"].isin(ids)],
        "reviews": tables["reviews"][tables["reviews"]["order_id"].isin(ids)],
        "geolocation": tables["geolocation"][tables["geolocation"]["geolocation_zip_code_prefix"].isin(zips)],
        "category_translation": tables["category_translation"],
    }


def extract_all(settings: Settings, sample: int | None = None) -> dict[str, int]:
    """Lê as origens e grava na camada raw. Retorna o nº de linhas por tabela."""
    tables = {name: read_source(settings, name) for name in SOURCES}
    if sample:
        tables = sample_tables(tables, sample)
        log.info("Modo amostra: %s pedidos", f"{len(tables['orders']):,}".replace(",", "."))

    ingested_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    counts = {}
    for name, df in tables.items():
        df = df.copy()
        df["_source_file"] = SOURCES[name]
        df["_ingested_at"] = ingested_at
        write_table(df, settings, "raw", name)
        counts[name] = len(df)
        log.info("  raw.%-22s %10s linhas", name, f"{len(df):,}".replace(",", "."))
    return counts
