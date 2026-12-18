
from fastapi import FastAPI

from app.accounts.routes import router as accounts_router
from app.billers.routes import router as billers_router
from app.payment_processing.routes import router as payments_router

app = FastAPI(title="PayLink API")

app.include_router(accounts_router)
app.include_router(billers_router)
app.include_router(payments_router)


@app.get("/")
def home():
    return {"message": "Welcome to PayLink API"}


@app.get("/health")
def health():
    return {"status": "healthy"}
