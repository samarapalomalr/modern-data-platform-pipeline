"""Carga no data warehouse local (DuckDB).

Cria storage/warehouse.duckdb com um schema por camada (raw, trusted,
analytics), para explorar tudo com SQL:

    duckdb storage/warehouse.duckdb
    SELECT * FROM analytics.monthly_sales ORDER BY purchase_month;

Consultas prontas em sql/analytics_queries.sql. Se o pacote duckdb não estiver
instalado, a etapa é pulada sem quebrar o pipeline.
"""
from __future__ import annotations

from core.log import get_logger
from core.settings import LAYERS, Settings
from core.storage import read_table

log = get_logger()


def load_warehouse(settings: Settings) -> dict[str, int]:
    try:
        import duckdb
    except ImportError:
        log.warning("  duckdb não instalado: etapa de warehouse pulada")
        return {}

    counts: dict[str, int] = {}
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(settings.warehouse_file))
    try:
        for layer in LAYERS:
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {layer}")
            folder = settings.layer_dir(layer)
            names = sorted({p.stem for p in folder.glob("*") if p.suffix in (".parquet", ".csv")})
            for name in names:
                df = read_table(settings, layer, name)
                con.register("_df", df)
                con.execute(f'CREATE OR REPLACE TABLE {layer}."{name}" AS SELECT * FROM _df')
                con.unregister("_df")
                counts[f"{layer}.{name}"] = len(df)
        log.info("  %d tabelas carregadas em %s", len(counts), settings.warehouse_file.name)
    finally:
        con.close()
    return counts
