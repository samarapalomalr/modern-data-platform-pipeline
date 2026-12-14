"""Orquestrador do pipeline.

    python -m pipeline.run_pipeline                  # pipeline completo
    python -m pipeline.run_pipeline --sample 5000    # rápido, com 5 mil pedidos
    python -m pipeline.run_pipeline --steps transform warehouse

Etapas: extract → clean → validate → transform → warehouse.
Cada execução grava metadados (duração e linhas por etapa) em
storage/metadata/last_run.json e no histórico runs.jsonl.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.log import get_logger  # noqa: E402
from core.settings import Settings  # noqa: E402
from core.storage import write_json  # noqa: E402
from ingestion.extract import extract_all  # noqa: E402
from processing.clean import clean_all  # noqa: E402
from processing.transform import transform_all  # noqa: E402
from processing.validation import validate  # noqa: E402
from processing.warehouse import load_warehouse  # noqa: E402

log = get_logger()

STEPS = ["extract", "clean", "validate", "transform", "warehouse"]


def build_steps(settings: Settings, sample: int | None) -> dict[str, Callable[[], object]]:
    return {
        "extract": lambda: extract_all(settings, sample=sample),
        "clean": lambda: clean_all(settings),
        "validate": lambda: validate(settings)["summary"],
        "transform": lambda: transform_all(settings),
        "warehouse": lambda: load_warehouse(settings),
    }


def run(settings: Settings | None = None, steps: list[str] | None = None, sample: int | None = None) -> dict:
    settings = settings or Settings.from_env()
    selected = steps or STEPS
    unknown = set(selected) - set(STEPS)
    if unknown:
        raise ValueError(f"Etapas desconhecidas: {sorted(unknown)}. Use: {STEPS}")

    run_meta = {
        "run_id": uuid.uuid4().hex[:8],
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sample": sample,
        "status": "running",
        "steps": [],
    }
    log.info("🚀 Pipeline %s iniciado (%s)", run_meta["run_id"], " → ".join(selected))
    started = time.perf_counter()
    actions = build_steps(settings, sample)
    try:
        for name in STEPS:
            if name not in selected:
                continue
            log.info("▶ %s", name)
            t0 = time.perf_counter()
            result = actions[name]()
            run_meta["steps"].append({
                "step": name,
                "seconds": round(time.perf_counter() - t0, 2),
                "output": result,
            })
        run_meta["status"] = "success"
    except Exception as exc:
        run_meta["status"] = "failed"
        run_meta["error"] = f"{type(exc).__name__}: {exc}"
        log.error("❌ Falhou: %s", run_meta["error"])
        raise
    finally:
        run_meta["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        run_meta["seconds"] = round(time.perf_counter() - started, 2)
        write_json(run_meta, settings.metadata_dir / "last_run.json")
        settings.metadata_dir.mkdir(parents=True, exist_ok=True)
        with open(settings.metadata_dir / "runs.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(run_meta, ensure_ascii=False, default=str) + "\n")

    log.info("🎉 Pipeline concluído em %.1fs", run_meta["seconds"])
    return run_meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Modern Data Platform: pipeline Olist")
    parser.add_argument("--steps", nargs="+", choices=STEPS, help="executa só algumas etapas")
    parser.add_argument("--sample", type=int, help="usa só N pedidos sorteados (execução rápida)")
    args = parser.parse_args(argv)
    try:
        run(steps=args.steps, sample=args.sample)
    except Exception:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
