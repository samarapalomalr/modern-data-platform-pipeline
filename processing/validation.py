"""Qualidade de dados: regras declarativas executadas sobre a camada trusted.

Cada regra tem uma severidade:
- `error`: quebra o pipeline (ex.: chave primária duplicada, pedido sem cliente);
- `warning`: anomalia conhecida do dataset, registrada no relatório mas tolerada.

O relatório vai para storage/metadata/quality_report.json e aparece na API
(/api/v1/quality) e no dashboard (aba "Qualidade & pipeline").
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

import pandas as pd

from core.log import get_logger
from core.settings import Settings
from core.storage import read_table, write_json

log = get_logger()

Tables = dict[str, pd.DataFrame]

VALID_ORDER_STATUSES = {
    "created", "approved", "invoiced", "processing", "shipped", "delivered", "canceled", "unavailable",
}
VALID_PAYMENT_TYPES = {"credit_card", "boleto", "voucher", "debit_card", "not_defined"}


@dataclass(frozen=True)
class Check:
    name: str
    table: str
    description: str
    severity: str  # "error" | "warning"
    failing_rows: Callable[[Tables], int]


class DataQualityError(RuntimeError):
    pass


# ------------------------------------------------------------------ construtores de regras
def unique(table: str, cols: list[str]) -> Check:
    return Check(
        f"{table}.unique({', '.join(cols)})", table, f"Chave única: {', '.join(cols)}", "error",
        lambda t: int(t[table].duplicated(subset=cols).sum()),
    )


def not_null(table: str, col: str, severity: str = "error") -> Check:
    return Check(
        f"{table}.not_null({col})", table, f"'{col}' nunca vazio", severity,
        lambda t: int(t[table][col].isna().sum()),
    )


def foreign_key(child: str, col: str, parent: str, parent_col: str | None = None) -> Check:
    pcol = parent_col or col
    return Check(
        f"{child}.{col} → {parent}.{pcol}", child, f"Todo {col} de {child} existe em {parent}", "error",
        lambda t: int((~t[child][col].isin(t[parent][pcol])).sum()),
    )


def accepted_values(table: str, col: str, values: set[str]) -> Check:
    return Check(
        f"{table}.{col} ∈ valores aceitos", table, f"{col} ∈ {sorted(values)}", "error",
        lambda t: int((~t[table][col].isin(values)).sum()),
    )


def between(table: str, col: str, low: float, high: float | None = None, severity: str = "error") -> Check:
    desc = f"{col} ≥ {low}" if high is None else f"{low} ≤ {col} ≤ {high}"

    def failing(t: Tables) -> int:
        s = t[table][col].dropna()
        bad = s < low if high is None else ~s.between(low, high)
        return int(bad.sum())

    return Check(f"{table}.{col} ({desc})", table, desc, severity, failing)


def date_order(table: str, before: str, after: str, severity: str = "warning") -> Check:
    def failing(t: Tables) -> int:
        df = t[table]
        both = df[before].notna() & df[after].notna()
        return int((both & (df[after] < df[before])).sum())

    return Check(f"{table}: {before} ≤ {after}", table, f"{after} não pode ser antes de {before}", severity, failing)


def custom(name: str, table: str, description: str, severity: str, fn: Callable[[Tables], int]) -> Check:
    return Check(name, table, description, severity, fn)


CHECKS: list[Check] = [
    # chaves primárias
    unique("customers", ["customer_id"]),
    unique("orders", ["order_id"]),
    unique("order_items", ["order_id", "order_item_id"]),
    unique("products", ["product_id"]),
    unique("sellers", ["seller_id"]),
    unique("payments", ["order_id", "payment_sequential"]),
    unique("geolocation", ["zip_code_prefix"]),
    # obrigatórios
    not_null("orders", "order_purchase_timestamp"),
    not_null("customers", "customer_state"),
    not_null("products", "category_en"),
    # integridade referencial
    foreign_key("orders", "customer_id", "customers"),
    foreign_key("order_items", "order_id", "orders"),
    foreign_key("order_items", "product_id", "products"),
    foreign_key("order_items", "seller_id", "sellers"),
    foreign_key("payments", "order_id", "orders"),
    foreign_key("reviews", "order_id", "orders"),
    # domínios e faixas
    accepted_values("orders", "order_status", VALID_ORDER_STATUSES),
    accepted_values("payments", "payment_type", VALID_PAYMENT_TYPES),
    between("order_items", "price", 0),
    between("order_items", "freight_value", 0),
    between("payments", "payment_value", 0),
    between("reviews", "review_score", 1, 5),
    # anomalias conhecidas do Olist (registradas, mas não bloqueiam)
    date_order("orders", "order_purchase_timestamp", "order_approved_at"),
    date_order("orders", "order_purchase_timestamp", "order_delivered_customer_date"),
    date_order("orders", "order_purchase_timestamp", "order_delivered_carrier_date"),
    custom(
        "orders: entregue tem data de entrega", "orders",
        "Pedidos 'delivered' devem ter order_delivered_customer_date", "warning",
        lambda t: int(((t["orders"]["order_status"] == "delivered") & t["orders"]["order_delivered_customer_date"].isna()).sum()),
    ),
    custom(
        "orders: pedido com pagamento", "orders", "Todo pedido deveria ter ao menos um pagamento", "warning",
        lambda t: int((~t["orders"]["order_id"].isin(t["payments"]["order_id"])).sum()),
    ),
    custom(
        "payments: valor confere com itens", "payments",
        "Soma dos pagamentos ≈ soma de itens + frete (tolerância R$ 1)", "warning",
        lambda t: _payment_mismatches(t),
    ),
]


def _payment_mismatches(t: Tables) -> int:
    items = t["order_items"].assign(v=lambda d: d["price"] + d["freight_value"]).groupby("order_id")["v"].sum()
    paid = t["payments"].groupby("order_id")["payment_value"].sum()
    both = pd.concat([items.rename("items"), paid.rename("paid")], axis=1, join="inner")
    return int(((both["items"] - both["paid"]).abs() > 1.0).sum())


# ------------------------------------------------------------------ execução
def run_checks(tables: Tables, checks: list[Check] | None = None) -> list[dict]:
    results = []
    for check in checks or CHECKS:
        try:
            failing = check.failing_rows(tables)
            total = len(tables[check.table])
            error = None
        except Exception as exc:  # regra quebrada também é falha
            failing, total, error = -1, len(tables.get(check.table, [])), f"{type(exc).__name__}: {exc}"
        status = "passed" if failing == 0 else ("failed" if check.severity == "error" else "warning")
        results.append({
            "check": check.name,
            "table": check.table,
            "description": check.description,
            "severity": check.severity,
            "status": status,
            "failing_rows": failing,
            "total_rows": total,
            **({"error": error} if error else {}),
        })
    return results


def summarize(results: list[dict]) -> dict:
    return {
        "checks": len(results),
        "passed": sum(r["status"] == "passed" for r in results),
        "warnings": sum(r["status"] == "warning" for r in results),
        "failed": sum(r["status"] == "failed" for r in results),
    }


def load_trusted(settings: Settings) -> Tables:
    from processing.clean import ORDER_DATE_COLS

    dates = {"orders": ORDER_DATE_COLS, "reviews": ["review_creation_date", "review_answer_timestamp"]}
    names = ["customers", "orders", "order_items", "products", "sellers", "payments", "reviews", "geolocation"]
    return {n: read_table(settings, "trusted", n, parse_dates=dates.get(n)) for n in names}


def validate(settings: Settings, fail_on_error: bool = True) -> dict:
    results = run_checks(load_trusted(settings))
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": summarize(results),
        "results": results,
    }
    write_json(report, settings.metadata_dir / "quality_report.json")

    s = report["summary"]
    log.info("  %d regras · %d ok · %d avisos · %d falhas", s["checks"], s["passed"], s["warnings"], s["failed"])
    for r in results:
        if r["status"] != "passed":
            level = log.error if r["status"] == "failed" else log.warning
            level("  [%s] %s: %s linhas", r["status"], r["check"], r["failing_rows"])
    if fail_on_error and s["failed"]:
        raise DataQualityError(f"{s['failed']} regra(s) de qualidade com severidade 'error' falharam")
    return report
