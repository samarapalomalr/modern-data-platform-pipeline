import pandas as pd

from processing.validation import accepted_values, between, foreign_key, run_checks, summarize, unique


def tables():
    return {
        "orders": pd.DataFrame({"order_id": ["o1", "o2", "o2"], "customer_id": ["c1", "c9", "c1"],
                                "order_status": ["delivered", "lost", "delivered"]}),
        "customers": pd.DataFrame({"customer_id": ["c1"]}),
        "reviews": pd.DataFrame({"review_score": [1, 5, 7]}),
    }


def test_rules_find_problems():
    res = run_checks(tables(), [
        unique("orders", ["order_id"]),
        foreign_key("orders", "customer_id", "customers"),
        accepted_values("orders", "order_status", {"delivered"}),
        between("reviews", "review_score", 1, 5, severity="warning"),
    ])
    by = {r["check"]: r for r in res}
    assert by["orders.unique(order_id)"]["failing_rows"] == 1
    assert by["orders.customer_id → customers.customer_id"]["failing_rows"] == 1
    assert by["orders.order_status ∈ valores aceitos"]["failing_rows"] == 1
    assert res[-1]["status"] == "warning"
    assert summarize(res) == {"checks": 4, "passed": 0, "warnings": 1, "failed": 3}


def test_broken_rule_is_reported_not_raised():
    res = run_checks(tables(), [unique("orders", ["coluna_que_nao_existe"])])
    assert res[0]["status"] == "failed" and "error" in res[0]
