"""API de dados (FastAPI).

    uvicorn api.main:app --reload
    Documentação interativa: http://localhost:8000/docs
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from api.routes import router

app = FastAPI(
    title="Modern Data Platform API",
    description=(
        "Dados de e-commerce (Olist) servidos a partir da camada **analytics** do pipeline: "
        "KPIs, séries mensais, rankings, qualidade de dados e metadados de execução."
    ),
    version="2.0.0",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])
app.include_router(router, prefix="/api/v1")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")
