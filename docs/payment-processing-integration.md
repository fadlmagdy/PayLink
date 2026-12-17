# Payment Processing, Biller Integration and Notifications

## Scope implemented
- Payment lifecycle with guarded transitions: Initiated, FundsHeld, SentToBiller,
  Completed, Failed, Rejected and Unknown.
- Idempotency scoped to `(wallet_id, idempotency_key)` and request fingerprint validation.
- Wallet port backed by the existing Wallet, LedgerEntry and WalletHold tables.
- ElectroCo API v2 REST/JSON adapter with HMAC-SHA256 request signature and integer piasters.
- AquaCo SOAP-style XML adapter and error-code mapping.
- TopUpNet asynchronous REST adapter and duplicate-safe callback receipt.
- Notification outbox for SMS and push with a maximum of three delivery attempts.

## Important integration contract with Accounts & Wallet
`SQLAlchemyWalletPort` expects ledger entry types:
- `credit`, `top_up`, `deposit`: positive credits.
- `debit`, `payment`: positive debit amounts subtracted from credits.
`WalletHold.status` is `held`, `captured`, or `released`.
The wallet row is selected `FOR UPDATE` during reservation so concurrent payment
requests against the same wallet are serialized on PostgreSQL. The Accounts owner
must confirm this ledger convention before merging. If their implementation uses
different entry type names/sign conventions, change only `payment_processing/wallet.py`.

## ElectroCo API v2 contract assumption
The student brief requires API v2 field-name changes, amounts in piasters and a
signed request, but does not define literal field names or the signing canonicalization.
This implementation uses:
- `account_reference`
- `amount_piasters` (integer; EGP x 100)
- `client_reference`
- `X-Signature: HMAC-SHA256(raw_request_body, ELECTROCO_SIGNING_SECRET)`

Confirm these names and signature rule against the instructor-provided mock server.
The change is isolated to `biller_integration/adapters/electroco.py`.

## Mock biller servers
Adapters target configurable URLs:
- `ELECTROCO_URL` (default `http://electroco-mock:8101`)
- `AQUACO_URL` (default `http://aquaco-mock:8102`)
- `TOPUPNET_URL` (default `http://topupnet-mock:8103`)
Configure these environment variables to point at instructor-provided mock servers.
The project ZIP supplied did not include mock-server implementations; these adapters
are real HTTP clients and are tested with deterministic HTTP mock transports.

## API
- `POST /payments` with `Idempotency-Key` header.
- `GET /payments/{reference}`
- `POST /payments/callbacks/topupnet`
- `POST /payments/notifications/process` (runs pending outbox deliveries)

## Database
A new Alembic migration creates `payments`, `payment_callback_receipts`, and
`notifications`. The existing Accounts migration is left unchanged.
Run `alembic upgrade head` before starting the API.

## Local test commands
```bash
pip install -r requirements.txt
pytest -q
pytest --cov=app/payment_processing --cov=app/biller_integration --cov=app/notifications --cov-report=term-missing
ruff check app tests test_main.py
```

## Limitations before production
- SMS and push providers are logging/mock providers; connect real provider credentials
  through environment-backed adapters before production.
- TopUpNet callback authentication/signature must be aligned with its mock-server contract.
- Payment retries/reconciliation for Unknown payments require the biller's inquiry/status
  endpoint or settlement process; this slice deliberately does not resend a payment blindly.
- Daily/single payment limits and fraud rules are owned by the Fraud Checks/Accounts workstream.
