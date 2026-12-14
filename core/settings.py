"""Configuração central: onde ficam os dados de origem e as camadas do pipeline.

Os caminhos podem ser trocados por variáveis de ambiente, o que permite rodar
os testes numa pasta temporária e o Docker com volumes:

    MDP_SOURCE_DIR   arquivos de origem (padrão: ./archive)
    MDP_STORAGE_DIR  camadas raw / trusted / analytics (padrão: ./storage)
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

LAYERS = ("raw", "trusted", "analytics")

# Pedidos que não geram receita (excluídos das métricas de venda)
NON_REVENUE_STATUSES = ("canceled", "unavailable")


@dataclass(frozen=True)
class Settings:
    source_dir: Path
    storage_dir: Path

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            source_dir=Path(os.getenv("MDP_SOURCE_DIR", PROJECT_ROOT / "archive")),
            storage_dir=Path(os.getenv("MDP_STORAGE_DIR", PROJECT_ROOT / "storage")),
        )

    def layer_dir(self, layer: str) -> Path:
        if layer not in LAYERS:
            raise ValueError(f"Camada desconhecida: {layer}")
        return self.storage_dir / layer

    @property
    def metadata_dir(self) -> Path:
        return self.storage_dir / "metadata"

    @property
    def warehouse_file(self) -> Path:
        return self.storage_dir / "warehouse.duckdb"
