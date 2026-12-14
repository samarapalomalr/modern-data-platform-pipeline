"""Executa o pipeline completo com 300 pedidos reais e confere cada camada."""
from core.settings import LAYERS
from core.storage import read_json, read_table
from processing.transform import transform_all  # noqa: F401  (garante import)


def test_all_layers_written(sample_settings):
    for layer in LAYERS:
        assert any(sample_settings.layer_dir(layer).iterdir()), f"camada {layer} vazia"


def test_quality_report_has_no_errors(sample_settings):
    report = read_json(sample_settings.metadata_dir / "quality_report.json")
    assert report["summary"]["failed"] == 0
    assert report["summary"]["checks"] >= 25


def test_run_metadata(sample_settings):
    run = read_json(sample_settings.metadata_dir / "last_run.json")
    assert run["status"] == "success"
    assert [s["step"] for s in run["steps"]] == ["extract", "clean", "validate", "transform", "warehouse"]


def test_fact_orders_consistent_with_trusted(sample_settings):
    fo = read_table(sample_settings, "analytics", "fact_orders")
    orders = read_table(sample_settings, "trusted", "orders")
    items = read_table(sample_settings, "trusted", "order_items")
    assert len(fo) == len(orders) == 300
    assert fo["order_id"].is_unique
    # a receita do fato bate exatamente com itens + frete da camada trusted
    assert abs(fo["order_value"].sum() - (items["price"] + items["freight_value"]).sum()) < 0.01


def test_monthly_sales_matches_fact(sample_settings):
    fo = read_table(sample_settings, "analytics", "fact_orders")
    ms = read_table(sample_settings, "analytics", "monthly_sales")
    assert abs(ms["revenue"].sum() - fo.loc[fo["is_revenue"].astype(bool), "order_value"].sum()) < 0.01
