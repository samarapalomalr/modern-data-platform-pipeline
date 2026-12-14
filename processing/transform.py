"""Camada ANALYTICS: modelo dimensional pronto para consumo (API, dashboard, SQL).

Tabelas fato
- fact_orders       1 linha por pedido (valores, pagamento, entrega, avaliação)
- fact_order_items  1 linha por item vendido (produto, categoria, vendedor)

Agregados
- monthly_sales, category_metrics, state_metrics, seller_metrics,
  customer_metrics, payment_metrics, delivery_review

Correção importante em relação à versão anterior: antes, pedidos, itens,
pagamentos e avaliações eram juntados numa única tabela, o que repetia o valor
de pagamento em cada item e duplicava linhas de pedidos com mais de uma
avaliação, inflando a receita. Agora cada métrica é calculada na granularidade
certa (pedido ou item) antes de qualquer junção.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from core.log import get_logger
from core.settings import NON_REVENUE_STATUSES, Settings
from core.storage import write_table
from processing.clean import normalize_zip

log = get_logger()

DELAY_BUCKETS = [
    (-np.inf, -7, "Adiantado (+7 dias)"),
    (-7, 0, "No prazo"),
    (0, 3, "Atraso de 1 a 3 dias"),
    (3, 7, "Atraso de 4 a 7 dias"),
    (7, np.inf, "Atraso de mais de 7 dias"),
]


# ------------------------------------------------------------------ funções base (testadas)
def calculate_ticket_average(order_items: pd.DataFrame) -> pd.Series:
    """Valor de cada item (preço + frete)."""
    return order_items["price"] + order_items["freight_value"]


def calculate_delivery_time(orders: pd.DataFrame) -> pd.Series:
    """Dias corridos entre a compra e a entrega ao cliente (com 1 casa decimal)."""
    delta = pd.to_datetime(orders["order_delivered_customer_date"]) - pd.to_datetime(orders["order_purchase_timestamp"])
    return (delta.dt.total_seconds() / 86400).round(1)


def calculate_delay(orders: pd.DataFrame) -> pd.Series:
    """Dias de atraso em relação à data prometida (negativo = chegou antes)."""
    delivered = pd.to_datetime(orders["order_delivered_customer_date"]).dt.normalize()
    estimated = pd.to_datetime(orders["order_estimated_delivery_date"]).dt.normalize()
    return (delivered - estimated).dt.days


def delay_bucket(delay_days: pd.Series) -> pd.Series:
    labels = pd.Series(pd.NA, index=delay_days.index, dtype="object")
    for low, high, label in DELAY_BUCKETS:
        labels[(delay_days > low) & (delay_days <= high)] = label
    return labels


def calculate_product_sales(order_items: pd.DataFrame) -> pd.DataFrame:
    df = order_items.assign(total_sales=calculate_ticket_average(order_items))
    return df.groupby("product_id", as_index=False).agg(total_sales=("total_sales", "sum"))


def latest_review_per_order(reviews: pd.DataFrame) -> pd.DataFrame:
    """Um pedido pode ter mais de uma avaliação: vale a respondida por último."""
    return (
        reviews.sort_values("review_answer_timestamp")
        .drop_duplicates(subset=["order_id"], keep="last")[["order_id", "review_score"]]
    )


# ------------------------------------------------------------------ fatos
def build_fact_order_items(items, orders, products, sellers) -> pd.DataFrame:
    fact = (
        items[["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"]]
        .merge(orders[["order_id", "order_status", "order_purchase_timestamp"]], on="order_id", how="left")
        .merge(products[["product_id", "product_category_name", "category_pt", "category_en"]], on="product_id", how="left")
        .merge(sellers[["seller_id", "seller_city", "seller_state"]], on="seller_id", how="left")
    )
    fact["item_value"] = calculate_ticket_average(fact)
    fact["purchase_month"] = fact["order_purchase_timestamp"].dt.strftime("%Y-%m")
    fact["is_revenue"] = ~fact["order_status"].isin(NON_REVENUE_STATUSES)
    return fact


def build_fact_orders(orders, customers, items, products, payments, reviews) -> pd.DataFrame:
    # itens agregados por pedido (categoria principal = a do item mais caro)
    items_cat = items.merge(products[["product_id", "category_pt"]], on="product_id", how="left")
    main_cat = items_cat.sort_values("price").drop_duplicates("order_id", keep="last")[["order_id", "category_pt"]]
    items_agg = items.groupby("order_id").agg(
        items_count=("order_item_id", "count"),
        sellers_count=("seller_id", "nunique"),
        products_value=("price", "sum"),
        freight_value=("freight_value", "sum"),
    )

    pay_agg = payments.groupby("order_id").agg(
        payment_value=("payment_value", "sum"),
        installments=("payment_installments", "max"),
        payment_methods=("payment_type", "nunique"),
    )
    main_pay = payments.sort_values("payment_value").drop_duplicates("order_id", keep="last")[["order_id", "payment_type"]]

    fact = (
        orders.merge(customers[["customer_id", "customer_unique_id", "customer_city", "customer_state", "customer_zip_code_prefix"]],
                     on="customer_id", how="left")
        .merge(items_agg, on="order_id", how="left")
        .merge(main_cat.rename(columns={"category_pt": "main_category"}), on="order_id", how="left")
        .merge(pay_agg, on="order_id", how="left")
        .merge(main_pay.rename(columns={"payment_type": "main_payment_type"}), on="order_id", how="left")
        .merge(latest_review_per_order(reviews), on="order_id", how="left")
    )
    fact[["items_count", "sellers_count"]] = fact[["items_count", "sellers_count"]].fillna(0).astype(int)
    fact[["products_value", "freight_value"]] = fact[["products_value", "freight_value"]].fillna(0.0)
    fact["order_value"] = fact["products_value"] + fact["freight_value"]
    fact["purchase_month"] = fact["order_purchase_timestamp"].dt.strftime("%Y-%m")
    fact["purchase_date"] = fact["order_purchase_timestamp"].dt.normalize()
    fact["delivery_days"] = calculate_delivery_time(fact)
    fact["delay_days"] = calculate_delay(fact)
    fact["is_delivered"] = fact["order_delivered_customer_date"].notna()
    fact["on_time"] = np.where(fact["is_delivered"], fact["delay_days"] <= 0, np.nan)
    fact["delay_bucket"] = delay_bucket(fact["delay_days"])
    fact["is_revenue"] = ~fact["order_status"].isin(NON_REVENUE_STATUSES)
    return fact


# ------------------------------------------------------------------ agregados
def _rate(s: pd.Series) -> float:
    s = pd.to_numeric(s, errors="coerce").dropna()
    return float(s.mean()) if len(s) else float("nan")


def monthly_sales(fact_orders: pd.DataFrame) -> pd.DataFrame:
    f = fact_orders[fact_orders["is_revenue"]]
    out = f.groupby("purchase_month").agg(
        orders=("order_id", "nunique"),
        customers=("customer_unique_id", "nunique"),
        revenue=("order_value", "sum"),
        avg_ticket=("order_value", "mean"),
        avg_review=("review_score", "mean"),
        avg_delivery_days=("delivery_days", "mean"),
        on_time_rate=("on_time", _rate),
    ).reset_index()
    return out.sort_values("purchase_month").reset_index(drop=True)


def category_metrics(fact_items: pd.DataFrame, fact_orders: pd.DataFrame) -> pd.DataFrame:
    f = fact_items[fact_items["is_revenue"]].merge(fact_orders[["order_id", "review_score"]], on="order_id", how="left")
    out = f.groupby(["category_pt", "category_en"]).agg(
        items=("order_item_id", "count"),
        orders=("order_id", "nunique"),
        revenue=("item_value", "sum"),
        avg_price=("price", "mean"),
        avg_review=("review_score", "mean"),
    ).reset_index()
    out["revenue_share"] = out["revenue"] / out["revenue"].sum()
    return out.sort_values("revenue", ascending=False).reset_index(drop=True)


def state_metrics(fact_orders: pd.DataFrame, geolocation: pd.DataFrame) -> pd.DataFrame:
    f = fact_orders[fact_orders["is_revenue"]]
    out = f.groupby("customer_state").agg(
        orders=("order_id", "nunique"),
        customers=("customer_unique_id", "nunique"),
        revenue=("order_value", "sum"),
        avg_ticket=("order_value", "mean"),
        avg_freight=("freight_value", "mean"),
        avg_delivery_days=("delivery_days", "mean"),
        on_time_rate=("on_time", _rate),
        avg_review=("review_score", "mean"),
    ).reset_index()
    centroids = geolocation.groupby("state", as_index=False).agg(lat=("lat", "mean"), lng=("lng", "mean"))
    out = out.merge(centroids, left_on="customer_state", right_on="state", how="left").drop(columns="state")
    return out.sort_values("revenue", ascending=False).reset_index(drop=True)


def seller_metrics(fact_items: pd.DataFrame, fact_orders: pd.DataFrame) -> pd.DataFrame:
    f = fact_items[fact_items["is_revenue"]].merge(
        fact_orders[["order_id", "review_score", "on_time"]], on="order_id", how="left")
    out = f.groupby(["seller_id", "seller_city", "seller_state"]).agg(
        orders=("order_id", "nunique"),
        items=("order_item_id", "count"),
        revenue=("item_value", "sum"),
        avg_review=("review_score", "mean"),
        on_time_rate=("on_time", _rate),
        categories=("category_pt", "nunique"),
    ).reset_index()
    return out.sort_values("revenue", ascending=False).reset_index(drop=True)


def customer_metrics(fact_orders: pd.DataFrame) -> pd.DataFrame:
    """Métricas por cliente real (customer_unique_id) com segmentação RFM simplificada."""
    f = fact_orders[fact_orders["is_revenue"]]
    ref = f["order_purchase_timestamp"].max()
    out = f.groupby("customer_unique_id").agg(
        state=("customer_state", "last"),
        city=("customer_city", "last"),
        orders=("order_id", "nunique"),
        total_spent=("order_value", "sum"),
        avg_ticket=("order_value", "mean"),
        first_purchase=("order_purchase_timestamp", "min"),
        last_purchase=("order_purchase_timestamp", "max"),
        avg_review=("review_score", "mean"),
    ).reset_index()
    out["recency_days"] = (ref - out["last_purchase"]).dt.days
    high_value = out["total_spent"] >= out["total_spent"].quantile(0.9)
    out["segment"] = np.select(
        [out["orders"] >= 2, high_value, out["recency_days"] <= 90],
        ["Recorrente", "Alto valor", "Novo"],
        default="Ocasional",
    )
    return out


def payment_metrics(payments: pd.DataFrame, fact_orders: pd.DataFrame) -> pd.DataFrame:
    valid = fact_orders.loc[fact_orders["is_revenue"], "order_id"]
    p = payments[payments["order_id"].isin(valid)]
    out = p.groupby("payment_type").agg(
        payments=("order_id", "count"),
        orders=("order_id", "nunique"),
        value=("payment_value", "sum"),
        avg_installments=("payment_installments", "mean"),
    ).reset_index()
    out["value_share"] = out["value"] / out["value"].sum()
    return out.sort_values("value", ascending=False).reset_index(drop=True)


def delivery_review(fact_orders: pd.DataFrame) -> pd.DataFrame:
    """Nota média por faixa de atraso: mostra o quanto o atraso derruba a satisfação."""
    f = fact_orders[fact_orders["is_delivered"] & fact_orders["review_score"].notna()]
    order = [label for _, _, label in DELAY_BUCKETS]
    out = f.groupby("delay_bucket").agg(orders=("order_id", "nunique"), avg_review=("review_score", "mean")).reset_index()
    out["delay_bucket"] = pd.Categorical(out["delay_bucket"], categories=order, ordered=True)
    return out.sort_values("delay_bucket").assign(delay_bucket=lambda d: d["delay_bucket"].astype(str)).reset_index(drop=True)


# ------------------------------------------------------------------ execução
def transform_all(settings: Settings) -> dict[str, int]:
    from processing.validation import load_trusted

    t = load_trusted(settings)
    t["customers"] = t["customers"].assign(customer_zip_code_prefix=lambda d: normalize_zip(d["customer_zip_code_prefix"]))

    fact_items = build_fact_order_items(t["order_items"], t["orders"], t["products"], t["sellers"])
    fact_orders = build_fact_orders(t["orders"], t["customers"], t["order_items"], t["products"], t["payments"], t["reviews"])

    outputs = {
        "fact_orders": fact_orders,
        "fact_order_items": fact_items,
        "monthly_sales": monthly_sales(fact_orders),
        "category_metrics": category_metrics(fact_items, fact_orders),
        "state_metrics": state_metrics(fact_orders, t["geolocation"]),
        "seller_metrics": seller_metrics(fact_items, fact_orders),
        "customer_metrics": customer_metrics(fact_orders),
        "payment_metrics": payment_metrics(t["payments"], fact_orders),
        "delivery_review": delivery_review(fact_orders),
    }
    counts = {}
    for name, df in outputs.items():
        write_table(df, settings, "analytics", name)
        counts[name] = len(df)
        log.info("  analytics.%-16s %10s linhas", name, f"{len(df):,}".replace(",", "."))
    return counts
