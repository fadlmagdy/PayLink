from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Mock TopUpNet Biller")

class InquiryReq(BaseModel):
    phone_number: str | None = None

class PayReq(BaseModel):
    amount: float
    account_reference: str

@app.get("/health")
def health():
    return {"status": "ok", "biller": "topupnet-mock"}

@app.post("/api/inquiries")
def inquire(req: InquiryReq):
    return {"amount": "100.00", "currency": "EGP"}

@app.post("/api/payments")
def pay(req: PayReq):
    if req.account_reference.startswith("FAIL"):
        return {"status": "failed", "biller_reference": "ERR-MOCK-001"}
    return {"status": "success", "biller_reference": "TOPUP-MOCK-12345"}
