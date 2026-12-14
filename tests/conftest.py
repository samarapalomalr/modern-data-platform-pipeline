"""Fixtures compartilhadas: um mini e-commerce sintético para os testes unitários
e um pipeline de amostra (300 pedidos reais) para os testes de integração/API."""
import os
from pathlib import Path

import pandas as pd
import pytest

from core.settings import PROJECT_ROOT, Settings


@pytest.fixture
def tiny():
    """Dados mínimos com os casos difíceis: pedido com 2 itens, pagamento dividido,
    avaliação repetida, pedido cancelado e entrega atrasada."""
    orders = pd.DataFrame({
        "order_id": ["o1", "o2", "o3"],
        "customer_id": ["c1", "c2", "c3"],
        "order_status": ["delivered", "delivered", "canceled"],
        "order_purchase_timestamp": pd.to_datetime(["2018-01-01 10:00", "2018-01-15 12:00", "2018-02-01 09:00"]),
        "order_approved_at": pd.to_datetime(["2018-01-01 11:00", "2018-01-15 13:00", None]),
        "order_delivered_carrier_date": pd.to_datetime(["2018-01-02", "2018-01-16", None]),
        "order_delivered_customer_date": pd.to_datetime(["2018-01-05 10:00", "2018-02-10 10:00", None]),
        "order_estimated_delivery_date": pd.to_datetime(["2018-01-20", "2018-02-01", "2018-02-20"]),
    })
    customers = pd.DataFrame({
        "customer_id": ["c1", "c2", "c3"],
        "customer_unique_id": ["u1", "u2", "u1"],
        "customer_zip_code_prefix": ["01310", "20040", "01310"],
        "customer_city": ["sao paulo", "rio de janeiro", "sao paulo"],
        "customer_state": ["SP", "RJ", "SP"],
    })
    items = pd.DataFrame({
        "order_id": ["o1", "o1", "o2"],
        "order_item_id": [1, 2, 1],
        "product_id": ["p1", "p2", "p1"],
        "seller_id": ["s1", "s1", "s2"],
        "price": [100.0, 50.0, 100.0],
        "freight_value": [10.0, 5.0, 20.0],
    })
    products = pd.DataFrame({
        "product_id": ["p1", "p2"],
        "product_category_name": ["beleza_saude", "esporte_lazer"],
        "category_pt": ["Beleza saude", "Esporte lazer"],
        "category_en": ["health_beauty", "sports_leisure"],
    })
    sellers = pd.DataFrame({"seller_id": ["s1", "s2"], "seller_city": ["campinas", "curitiba"], "seller_state": ["SP", "PR"]})
    payments = pd.DataFrame({
        "order_id": ["o1", "o1", "o2"],
        "payment_sequential": [1, 2, 1],
        "payment_type": ["credit_card", "voucher", "boleto"],
        "payment_installments": [3, 1, 1],
        "payment_value": [145.0, 20.0, 120.0],
    })
    reviews = pd.DataFrame({
        "review_id": ["r1", "r2", "r3"],
        "order_id": ["o1", "o2", "o2"],
        "review_score": [5, 1, 2],
        "review_answer_timestamp": pd.to_datetime(["2018-01-06", "2018-02-11", "2018-02-12"]),
    })
    return dict(orders=orders, customers=customers, order_items=items, products=products,
                sellers=sellers, payments=payments, reviews=reviews)


@pytest.fixture(scope="session")
def sample_settings(tmp_path_factory):
    """Roda o pipeline de verdade (300 pedidos) numa pasta temporária."""
    source = Path(os.getenv("MDP_SOURCE_DIR", PROJECT_ROOT / "archive"))
    if not (source / "olist_orders_dataset.csv").exists():
        pytest.skip("Dataset Olist não encontrado em archive/")
    settings = Settings(source_dir=source, storage_dir=tmp_path_factory.mktemp("storage"))
    from pipeline.run_pipeline import run

    run(settings=settings, sample=300)
    return settings
