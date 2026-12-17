
from fastapi import FastAPI

from app.billers.routes import router as billers_router

app = FastAPI(title="PayLink API")


app.include_router(billers_router)


@app.get("/")
def home():
    return {"message": "Welcome to PayLink API"}


@app.get("/health")
def health():
    return {"status": "healthy"}
