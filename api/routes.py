"""Endpoints v1. Toda a lógica de negócio está em core/queries.py (a mesma usada pelo dashboard)."""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from core import queries as q
from core.settings import Settings
from core.storage import read_json

router = APIRouter()

MONTH = r"^\d{4}-\d{2}$"


@lru_cache(maxsize=1)
def facts() -> q.Facts:
    try:
        return q.load_facts(Settings.from_env())
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def records(df: pd.DataFrame) -> list[dict]:
    """DataFrame → JSON seguro (NaN vira null, datas em ISO)."""
    return json.loads(df.to_json(orient="records", date_format="iso", force_ascii=False))


def parse_list(value: Optional[str]) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()] if value else []


def filtered(start, end, state, category, revenue_only=True) -> pd.DataFrame:
    f = facts()
    s, e = q.default_period(f.orders)
    return q.filter_orders(
        f.orders, start or s, end or e,
        [x.upper() for x in parse_list(state)], parse_list(category), revenue_only=revenue_only,
    )


def Start():  # noqa: N802 - fábricas de parâmetros reutilizáveis
    return Query(None, pattern=MONTH, description="Mês inicial (YYYY-MM)", examples=["2018-01"])


def End():  # noqa: N802
    return Query(None, pattern=MONTH, description="Mês final (YYYY-MM)", examples=["2018-06"])


def State():  # noqa: N802
    return Query(None, description="UF(s) do cliente, separadas por vírgula", examples=["SP,RJ"])


def Category():  # noqa: N802
    return Query(None, description="Categoria(s) principal(is), separadas por vírgula")


@router.get("/health", tags=["status"])
def health():
    settings = Settings.from_env()
    last_run = read_json(settings.metadata_dir / "last_run.json")
    try:
        f = facts()
        ready, orders = True, len(f.orders)
    except HTTPException:
        ready, orders = False, 0
    return {
        "status": "ok" if ready else "sem dados",
        "data_ready": ready,
        "orders_loaded": orders,
        "last_pipeline_run": {k: last_run.get(k) for k in ("run_id", "status", "finished_at", "seconds")} if last_run else None,
    }


@router.get("/kpis", tags=["indicadores"])
def get_kpis(start: Optional[str] = Start(), end: Optional[str] = End(),
             state: Optional[str] = State(), category: Optional[str] = Category()):
    """KPIs do período e variação em relação ao período anterior de mesma duração."""
    f = facts()
    s, e = q.default_period(f.orders)
    return q.kpis_with_delta(f.orders, start or s, end or e, [x.upper() for x in parse_list(state)], parse_list(category))


@router.get("/sales/monthly", tags=["indicadores"])
def get_monthly(start: Optional[str] = Start(), end: Optional[str] = End(),
                state: Optional[str] = State(), category: Optional[str] = Category()):
    return records(q.monthly(filtered(start, end, state, category)))


@router.get("/categories", tags=["rankings"])
def get_categories(start: Optional[str] = Start(), end: Optional[str] = End(), state: Optional[str] = State(),
                   limit: int = Query(10, ge=1, le=100)):
    orders = filtered(start, end, state, None)
    return records(q.top_categories(q.items_for(facts().items, orders), orders, limit))


@router.get("/sellers/top", tags=["rankings"])
def get_top_sellers(start: Optional[str] = Start(), end: Optional[str] = End(), state: Optional[str] = State(),
                    category: Optional[str] = Category(), limit: int = Query(10, ge=1, le=100)):
    orders = filtered(start, end, state, category)
    return records(q.top_sellers(q.items_for(facts().items, orders, parse_list(category)), orders, limit))


@router.get("/states", tags=["rankings"])
def get_states(start: Optional[str] = Start(), end: Optional[str] = End(), category: Optional[str] = Category()):
    return records(q.states_summary(filtered(start, end, None, category), facts().states))


@router.get("/payments", tags=["indicadores"])
def get_payments(start: Optional[str] = Start(), end: Optional[str] = End(),
                 state: Optional[str] = State(), category: Optional[str] = Category()):
    return records(q.payment_mix(filtered(start, end, state, category)))


@router.get("/delivery/reviews", tags=["indicadores"])
def get_delivery_reviews(start: Optional[str] = Start(), end: Optional[str] = End(),
                         state: Optional[str] = State(), category: Optional[str] = Category()):
    """Nota média por faixa de atraso na entrega."""
    return records(q.delivery_vs_review(filtered(start, end, state, category)))


@router.get("/orders", tags=["dados"])
def get_orders(start: Optional[str] = Start(), end: Optional[str] = End(), state: Optional[str] = State(),
               category: Optional[str] = Category(),
               status: Optional[str] = Query(None, description="Status do pedido (ex.: delivered)"),
               limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0)):
    """Pedidos paginados (inclui cancelados quando `status` é informado)."""
    orders = filtered(start, end, state, category, revenue_only=status is None)
    if status:
        orders = orders[orders["order_status"] == status.lower()]
    cols = ["order_id", "customer_unique_id", "customer_state", "order_status", "order_purchase_timestamp",
            "items_count", "main_category", "order_value", "main_payment_type", "delivery_days",
            "delay_days", "review_score"]
    page = orders.sort_values("order_purchase_timestamp", ascending=False).iloc[offset: offset + limit][cols]
    return {"total": int(len(orders)), "limit": limit, "offset": offset, "items": records(page)}


@router.get("/orders/{order_id}", tags=["dados"])
def get_order(order_id: str):
    f = facts()
    order = f.orders[f.orders["order_id"] == order_id]
    if order.empty:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    items = f.items[f.items["order_id"] == order_id]
    return {"order": records(order)[0], "items": records(items)}


@router.get("/customers/{customer_unique_id}", tags=["dados"])
def get_customer(customer_unique_id: str):
    orders = facts().orders
    c = orders[orders["customer_unique_id"] == customer_unique_id]
    if c.empty:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")
    return {
        "customer_unique_id": customer_unique_id,
        "state": c["customer_state"].iloc[-1],
        "city": c["customer_city"].iloc[-1],
        "kpis": q.kpis(c[c["is_revenue"].astype(bool)]),
        "orders": records(c.sort_values("order_purchase_timestamp")[
            ["order_id", "order_status", "order_purchase_timestamp", "order_value", "review_score"]]),
    }


@router.get("/quality", tags=["status"])
def get_quality():
    """Relatório das regras de qualidade de dados da última execução."""
    report = read_json(Settings.from_env().metadata_dir / "quality_report.json")
    if report is None:
        raise HTTPException(status_code=404, detail="Relatório ainda não gerado. Rode o pipeline.")
    return report


@router.get("/pipeline/runs", tags=["status"])
def get_runs(limit: int = Query(10, ge=1, le=100)):
    """Histórico das execuções do pipeline (mais recente primeiro)."""
    path = Settings.from_env().metadata_dir / "runs.jsonl"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    return [json.loads(line) for line in reversed(lines[-limit:])]
