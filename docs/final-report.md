# PayLink - Phase 2 Project Report

## 1. Project Overview
PayLink is a bill-payment and digital-wallet backend. Customers can use their wallets to pay services provided by different billers. The system is designed with separate modules to make development and maintenance easier.

## 2. Technology Stack
- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Docker and Docker Compose
- Pytest
- GitHub Actions

## 3. System Modules
### Accounts and Wallet
Manages users, wallets, wallet balances, ledger entries, and wallet holds.

### Biller Catalog
Stores billers and their available services.

### Payment Processing
Coordinates payment requests, wallet operations, biller communication, and payment status transitions.

### Biller Integration
Contains adapters for ElectroCo, AquaCo, and TopUpNet.

### Fees and Commissions
Contains fee and commission calculation logic.

### Notifications
Stores notification requests and processes pending SMS and Push notifications through provider interfaces.

### Audit Logging
Records important wallet operations for traceability.

## 4. Design Patterns
The project uses the following patterns and architectural approaches:

1. Factory Pattern: BillerFactory selects a biller adapter.
2. Adapter Pattern: Each adapter translates the common biller interface into a biller-specific protocol.
3. Strategy Pattern: Notification providers can be exchanged through a common provider interface.
4. State Machine: Payment transitions are validated using allowed state transitions.
5. Outbox Pattern: Notifications are stored and processed separately from payment execution.

## 5. Database
The database uses PostgreSQL and SQLAlchemy. Alembic manages schema migrations.

The implemented model tables include:
- users
- wallets
- ledger_entries
- wallet_holds
- billers
- biller_services
- payments
- payment_callback_receipts
- notifications
- audit_logs

Ledger entries record wallet movements. Wallet holds represent reserved funds during payment processing.

## 6. Testing
The current test suite contains 56 tests. The latest local test run completed successfully:

`56 passed`

The measured overall test coverage was 77%. This is the total application coverage and should not be interpreted as proof that every domain module individually exceeds 70%.

## 7. Deployment and CI
The application can be started locally using Docker Compose. The repository includes a Dockerfile and a GitHub Actions workflow that installs dependencies, runs Ruff, runs tests, and builds the Docker image.

## 8. Architecture and Reliability
The system separates biller-specific communication from payment processing. Payment state transitions are validated, and idempotency keys help prevent duplicate payment requests. Wallet operations use database transactions.

## 9. Known Limitations
- SMS and Push providers are logging/mock implementations.
- Full scheduled reconciliation and retry processing for Unknown payments is not implemented.
- ElectroCo API v2 integration assumptions must be checked against the instructor's mock server.
- Full fraud prevention, payment-limit enforcement, and administrative audit coverage are not claimed unless verified in the corresponding implementation.
- Overall coverage is 77%; domain-only coverage has not been separately verified.

## 10. Conclusion
PayLink provides a modular backend foundation for wallet-based bill payments. It includes database migrations, payment processing, biller adapters, notification processing, audit logging, automated tests, Docker deployment, and CI. The modular design allows individual parts of the system to be developed and extended separately.
