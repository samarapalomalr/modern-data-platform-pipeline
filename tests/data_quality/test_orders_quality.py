import pandas as pd

# Carrega dados limpos
orders = pd.read_csv("storage/trusted/orders_clean.csv", parse_dates=[
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date"
])

def test_no_null_order_id():
    """Order ID nunca nulo"""
    assert orders["order_id"].isnull().sum() == 0, "Order ID com valor nulo"

def test_valid_order_status():
    """Verifica se todos os status de pedidos são válidos"""
    valid_status = ["delivered", "shipped", "canceled", "invoiced", "processing"]
    assert orders["order_status"].isin(valid_status).all(), "Status inválido encontrado"

def test_delivery_dates_coherence():
    """Entrega nunca antes da compra"""
    valid = orders["order_delivered_customer_date"].isna() | (orders["order_delivered_customer_date"] >= orders["order_purchase_timestamp"])
    assert valid.all(), "Data de entrega anterior à compra encontrada"

def test_estimated_delivery_after_purchase():
    """Entrega estimada nunca antes da compra"""
    valid = orders["order_estimated_delivery_date"] >= orders["order_purchase_timestamp"]
    assert valid.all(), "Data de entrega estimada anterior à compra encontrada"
