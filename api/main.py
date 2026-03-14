from fastapi import FastAPI
from api.routes import router

app = FastAPI(title="API Projetodados")

# Inclui as rotas
app.include_router(router)

@app.get("/")
def root():
    return {"message": "API Projetodados funcionando!"}


