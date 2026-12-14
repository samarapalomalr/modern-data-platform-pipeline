"""Leitura e escrita das tabelas de cada camada.

Usa Parquet (colunar, tipado e comprimido) quando o `pyarrow` está instalado
e cai para CSV caso contrário. A leitura procura os dois formatos.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from core.settings import Settings

try:  # pragma: no cover - depende do ambiente
    import pyarrow  # noqa: F401

    PARQUET = True
except ImportError:  # pragma: no cover
    PARQUET = False


def table_path(settings: Settings, layer: str, name: str) -> Path:
    ext = "parquet" if PARQUET else "csv"
    return settings.layer_dir(layer) / f"{name}.{ext}"


def write_table(df: pd.DataFrame, settings: Settings, layer: str, name: str) -> Path:
    folder = settings.layer_dir(layer)
    folder.mkdir(parents=True, exist_ok=True)
    path = table_path(settings, layer, name)
    if PARQUET:
        df.to_parquet(path, index=False)
    else:
        df.to_csv(path, index=False)
    return path


def _find(settings: Settings, layer: str, name: str) -> Path | None:
    for ext in ("parquet", "csv"):
        p = settings.layer_dir(layer) / f"{name}.{ext}"
        if p.exists():
            return p
    return None


def table_exists(settings: Settings, layer: str, name: str) -> bool:
    return _find(settings, layer, name) is not None


def read_table(settings: Settings, layer: str, name: str, parse_dates: list[str] | None = None) -> pd.DataFrame:
    path = _find(settings, layer, name)
    if path is None:
        raise FileNotFoundError(
            f"Tabela '{name}' não encontrada na camada '{layer}'. Rode antes: python -m pipeline.run_pipeline"
        )
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    df = pd.read_csv(path, low_memory=False)
    for col in parse_dates or []:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def write_json(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))
