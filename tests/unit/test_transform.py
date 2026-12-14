import math

import pandas as pd

from processing.transform import (
    build_fact_order_items, build_fact_orders, calculate_delay, calculate_delivery_time,
    calculate_product_sales, calculate_ticket_average, category_metrics, customer_metrics,
    delivery_review, monthly_sales, payment_metrics,
)


def facts(t):
    fo = build_fact_orders(t["orders"], t["customers"], t["order_items"], t["products"], t["payments"], t["reviews"])
    fi = build_fact_order_items(t["order_items"], t["orders"], t["products"], t["sellers"])
    return fo, fi


def test_ticket_and_product_sales():
    items = pd.DataFrame({"product_id": ["p1", "p1", "p2"], "price": [100, 50, 10], "freight_value": [10, 5, 1]})
    assert calculate_ticket_average(items).tolist() == [110, 55, 11]
    assert calculate_product_sales(items).set_index("product_id")["total_sales"].to_dict() == {"p1": 165, "p2": 11}


def test_delivery_time_and_delay():
    orders = pd.DataFrame({
        "order_purchase_timestamp": pd.to_datetime(["2023-01-01 00:00"]),
        "order_delivered_customer_date": pd.to_datetime(["2023-01-05 12:00"]),
        "order_estimated_delivery_date": pd.to_datetime(["2023-01-03"]),
    })
    assert calculate_delivery_time(orders).iloc[0] == 4.5
    assert calculate_delay(orders).iloc[0] == 2


def test_fact_orders_is_one_row_per_order_without_inflation(tiny):
    fo, _ = facts(tiny)
    assert fo["order_id"].is_unique and len(fo) == 3
    o1 = fo.set_index("order_id").loc["o1"]
    # 2 itens + 2 pagamentos: valores somados uma única vez
    assert o1["items_count"] == 2
    assert o1["order_value"] == 165.0
    assert o1["payment_value"] == 165.0
    assert o1["main_category"] == "Beleza saude"  # item mais caro
    assert o1["main_payment_type"] == "credit_card"


def test_latest_review_wins_and_delay_flags(tiny):
    fo, _ = facts(tiny)
    o2 = fo.set_index("order_id").loc["o2"]
    assert o2["review_score"] == 2  # avaliação respondida por último
    assert o2["delay_days"] == 9 and o2["on_time"] == 0
    assert o2["delay_bucket"] == "Atraso de mais de 7 dias"
    o3 = fo.set_index("order_id").loc["o3"]
    assert not o3["is_revenue"] and math.isnan(o3["on_time"])


def test_monthly_sales_excludes_canceled(tiny):
    fo, _ = facts(tiny)
    m = monthly_sales(fo).set_index("purchase_month")
    assert m.loc["2018-01", "revenue"] == 165 + 120
    assert "2018-02" not in m.index  # só havia um pedido cancelado


def test_category_metrics_share_sums_to_one(tiny):
    fo, fi = facts(tiny)
    cm = category_metrics(fi, fo)
    assert abs(cm["revenue_share"].sum() - 1) < 1e-9
    assert cm.iloc[0]["category_pt"] == "Beleza saude"


def test_customer_metrics_uses_unique_customer(tiny):
    fo, _ = facts(tiny)
    cm = customer_metrics(fo).set_index("customer_unique_id")
    assert cm.loc["u1", "orders"] == 1  # o pedido cancelado de u1 não conta


def test_payment_metrics_and_delivery_review(tiny):
    fo, _ = facts(tiny)
    pm = payment_metrics(tiny["payments"], fo).set_index("payment_type")
    assert pm.loc["voucher", "value"] == 20
    dr = delivery_review(fo).set_index("delay_bucket")
    assert dr.loc["Adiantado (+7 dias)", "avg_review"] == 5
