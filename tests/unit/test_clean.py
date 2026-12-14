import pandas as pd

from processing.clean import (
    clean_customers, clean_geolocation, clean_payments, clean_products, clean_reviews,
    normalize_city, normalize_zip, pretty_category,
)


def test_normalize_zip_keeps_leading_zero():
    assert normalize_zip(pd.Series([1310, "01310", "1310"])).tolist() == ["01310"] * 3


def test_normalize_city_removes_accents_and_spaces():
    assert normalize_city(pd.Series(["  São   Paulo ", None])).tolist() == ["sao paulo", "desconhecida"]


def test_pretty_category():
    assert pretty_category("cama_mesa_banho") == "Cama mesa banho"


def test_customers_dedup_and_lineage_dropped():
    raw = pd.DataFrame({
        "customer_id": ["a", "a", "b"], "customer_unique_id": ["u", "u", "v"],
        "customer_zip_code_prefix": [1310, 1310, 20040], "customer_city": ["SÃO PAULO"] * 3,
        "customer_state": ["sp", "sp", "rj"], "_source_file": ["x"] * 3, "_ingested_at": ["t"] * 3,
    })
    out = clean_customers(raw)
    assert len(out) == 2
    assert "_source_file" not in out.columns
    assert out["customer_state"].tolist() == ["SP", "RJ"]
    assert out["customer_zip_code_prefix"].iloc[0] == "01310"


def test_payments_keep_split_payments():
    """Cartão + 2 vouchers no mesmo pedido são 3 pagamentos válidos (a versão antiga perdia vouchers)."""
    raw = pd.DataFrame({
        "order_id": ["o1"] * 3, "payment_sequential": [1, 2, 3],
        "payment_type": ["credit_card", "voucher", "voucher"], "payment_installments": [2, 1, 1],
        "payment_value": [100, 10, 15],
    })
    assert clean_payments(raw)["payment_value"].sum() == 125


def test_products_translation_and_misspelling():
    raw = pd.DataFrame({"product_id": ["p1", "p2", "p3"], "product_category_name": ["beleza_saude", None, "pc_gamer"],
                        "product_name_lenght": [10, 20, 30]})
    tr = pd.DataFrame({"product_category_name": ["beleza_saude"], "product_category_name_english": ["health_beauty"]})
    out = clean_products(raw, tr)
    assert "product_name_length" in out.columns
    assert out["category_en"].tolist() == ["health_beauty", "uncategorized", "pc_gamer"]
    assert out["category_pt"].tolist() == ["Beleza saude", "Sem categoria", "Pc gamer"]


def test_reviews_keep_latest_answer():
    raw = pd.DataFrame({
        "review_id": ["r1", "r1"], "order_id": ["o1", "o1"], "review_score": [3, 4],
        "review_comment_title": [None, None], "review_comment_message": [None, "ok"],
        "review_creation_date": ["2018-01-01", "2018-01-01"],
        "review_answer_timestamp": ["2018-01-02", "2018-01-05"],
    })
    out = clean_reviews(raw)
    assert len(out) == 1 and out["review_score"].iloc[0] == 4


def test_geolocation_one_row_per_zip_and_outliers_removed():
    raw = pd.DataFrame({
        "geolocation_zip_code_prefix": [1310, 1310, 1310, 20040],
        "geolocation_lat": [-23.5, -23.6, 40.0, -22.9],  # 40.0 está fora do Brasil
        "geolocation_lng": [-46.6, -46.7, -3.0, -43.2],
        "geolocation_city": ["sp"] * 4, "geolocation_state": ["SP", "SP", "SP", "RJ"],
    })
    out = clean_geolocation(raw).set_index("zip_code_prefix")
    assert len(out) == 2
    assert round(out.loc["01310", "lat"], 2) == -23.55
