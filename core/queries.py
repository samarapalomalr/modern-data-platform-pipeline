"""Consultas analíticas compartilhadas pela API e pelo dashboard.

Tudo parte das tabelas fato da camada analytics, com filtros de período,
estado e categoria, então API e dashboard sempre mostram os mesmos números.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd

from core.settings import Settings
from core.storage import read_table
from processing.transform import category_metrics, delivery_review, monthly_sales, seller_metrics

ORDER_DATES = [
    "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
    "order_delivered_customer_date", "order_estimated_delivery_date", "purchase_date",
]

PAYMENT_LABELS = {
    "credit_card": "Cartão de crédito",
    "boleto": "Boleto",
    "voucher": "Voucher",
    "debit_card": "Cartão de débito",
    "not_defined": "Não definido",
}

STATUS_LABELS = {
    "delivered": "Entregue", "shipped": "Enviado", "canceled": "Cancelado", "unavailable": "Indisponível",
    "invoiced": "Faturado", "processing": "Em processamento", "created": "Criado", "approved": "Aprovado",
}


@dataclass
class Facts:
    orders: pd.DataFrame
    items: pd.DataFrame
    states: pd.DataFrame


def load_facts(settings: Settings | None = None) -> Facts:
    settings = settings or Settings.from_env()
    orders = read_table(settings, "analytics", "fact_orders", parse_dates=ORDER_DATES)
    items = read_table(settings, "analytics", "fact_order_items", parse_dates=["order_purchase_timestamp"])
    states = read_table(settings, "analytics", "state_metrics")
    for df in (orders, items):
        df["purchase_month"] = df["purchase_month"].astype(str)
    return Facts(orders=orders, items=items, states=states)


# ------------------------------------------------------------------ filtros
def filter_orders(
    orders: pd.DataFrame,
    start: str | None = None,
    end: str | None = None,
    states: Iterable[str] | None = None,
    categories: Iterable[str] | None = None,
    revenue_only: bool = True,
) -> pd.DataFrame:
    """Filtra por mês de compra (YYYY-MM, inclusivo), UF do cliente e categoria principal."""
    mask = pd.Series(True, index=orders.index)
    if revenue_only:
        mask &= orders["is_revenue"].astype(bool)
    if start:
        mask &= orders["purchase_month"] >= start
    if end:
        mask &= orders["purchase_month"] <= end
    states = list(states or [])
    if states:
        mask &= orders["customer_state"].isin(states)
    categories = list(categories or [])
    if categories:
        mask &= orders["main_category"].isin(categories)
    return orders[mask]


def items_for(items: pd.DataFrame, orders: pd.DataFrame, categories: Iterable[str] | None = None) -> pd.DataFrame:
    out = items[items["order_id"].isin(orders["order_id"])]
    categories = list(categories or [])
    if categories:
        out = out[out["category_pt"].isin(categories)]
    return out


def previous_period(start: str, end: str) -> tuple[str, str]:
    """Período imediatamente anterior, com o mesmo número de meses."""
    s, e = pd.Period(start, "M"), pd.Period(end, "M")
    n = (e - s).n + 1
    return str(s - n), str(s - 1)


# ------------------------------------------------------------------ indicadores
def _safe(x) -> float | None:
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else float(x)


def kpis(orders: pd.DataFrame) -> dict:
    delivered = orders[orders["is_delivered"].astype(bool)]
    revenue = orders["order_value"].sum()
    return {
        "revenue": _safe(revenue),
        "orders": int(orders["order_id"].nunique()),
        "customers": int(orders["customer_unique_id"].nunique()),
        "avg_ticket": _safe(orders["order_value"].mean()) if len(orders) else None,
        "avg_review": _safe(orders["review_score"].mean()) if len(orders) else None,
        "on_time_rate": _safe(pd.to_numeric(delivered["on_time"], errors="coerce").mean()) if len(delivered) else None,
        "avg_delivery_days": _safe(delivered["delivery_days"].mean()) if len(delivered) else None,
        "freight_share": _safe(orders["freight_value"].sum() / revenue) if revenue else None,
    }


def kpis_with_delta(all_orders: pd.DataFrame, start: str, end: str, states=None, categories=None) -> dict:
    """KPIs do período + variação percentual em relação ao período anterior de mesmo tamanho."""
    current = kpis(filter_orders(all_orders, start, end, states, categories))
    ps, pe = previous_period(start, end)
    prev = kpis(filter_orders(all_orders, ps, pe, states, categories))
    # sem base de comparação confiável (ex.: período anterior fora do dataset) → sem variação
    comparable = prev["orders"] >= max(30, 0.05 * current["orders"])
    delta = {}
    for k, v in current.items():
        p = prev.get(k)
        delta[k] = None if not comparable or v is None or not p else (v - p) / abs(p)
    return {"current": current, "previous": prev, "delta": delta, "previous_period": [ps, pe]}


# ------------------------------------------------------------------ séries e rankings
def monthly(orders: pd.DataFrame) -> pd.DataFrame:
    return monthly_sales(orders)


def top_categories(items: pd.DataFrame, orders: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return category_metrics(items, orders).head(n)


def top_sellers(items: pd.DataFrame, orders: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return seller_metrics(items, orders).head(n)


def states_summary(orders: pd.DataFrame, centroids: pd.DataFrame) -> pd.DataFrame:
    out = orders.groupby("customer_state").agg(
        orders=("order_id", "nunique"),
        revenue=("order_value", "sum"),
        avg_ticket=("order_value", "mean"),
        avg_delivery_days=("delivery_days", "mean"),
        on_time_rate=("on_time", lambda s: pd.to_numeric(s, errors="coerce").mean()),
        avg_review=("review_score", "mean"),
    ).reset_index()
    return (
        out.merge(centroids[["customer_state", "lat", "lng"]], on="customer_state", how="left")
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )


def payment_mix(orders: pd.DataFrame) -> pd.DataFrame:
    out = orders.groupby("main_payment_type").agg(
        orders=("order_id", "nunique"),
        value=("payment_value", "sum"),
        avg_installments=("installments", "mean"),
    ).reset_index()
    out["label"] = out["main_payment_type"].map(PAYMENT_LABELS).fillna(out["main_payment_type"])
    out["share"] = out["orders"] / out["orders"].sum() if len(out) else 0
    return out.sort_values("orders", ascending=False).reset_index(drop=True)


def delivery_vs_review(orders: pd.DataFrame) -> pd.DataFrame:
    return delivery_review(orders)


def review_distribution(orders: pd.DataFrame) -> pd.DataFrame:
    s = orders["review_score"].dropna().round().astype(int)
    out = s.value_counts().reindex(range(1, 6), fill_value=0).rename_axis("score").reset_index(name="orders")
    out["share"] = out["orders"] / out["orders"].sum() if out["orders"].sum() else 0
    return out


def customer_recurrence(orders: pd.DataFrame) -> dict:
    per_customer = orders.groupby("customer_unique_id")["order_id"].nunique()
    total = len(per_customer)
    repeat = int((per_customer >= 2).sum())
    return {"customers": total, "repeat_customers": repeat, "repeat_rate": repeat / total if total else None}


def months_available(orders: pd.DataFrame) -> list[str]:
    return sorted(orders["purchase_month"].dropna().unique().tolist())


def default_period(orders: pd.DataFrame, min_orders: int = 100) -> tuple[str, str]:
    """Maior sequência contínua de meses com pelo menos `min_orders` pedidos.
    Ignora as pontas quase vazias do dataset (fim de 2016 e set-out/2018)."""
    counts = orders[orders["is_revenue"].astype(bool)].groupby("purchase_month")["order_id"].nunique()
    months = months_available(orders)
    if not months:
        return "", ""
    best, run = [], []
    for p in pd.period_range(months[0], months[-1], freq="M"):
        if counts.get(str(p), 0) >= min_orders:
            run.append(str(p))
            if len(run) > len(best):
                best = run[:]
        else:
            run = []
    best = best or months
    return best[0], best[-1]
