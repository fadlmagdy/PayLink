# PayLink Architecture Evolution

## Initial Architecture
The initial design focused on a simple backend containing customer accounts, wallets, and bill payments.

## Evolution During Implementation

### 1. Accounts and Wallet
The Accounts module manages users and wallets. Ledger entries record wallet credits and debits, while wallet holds reserve funds during payment processing.

### 2. Biller Catalog
The Biller Catalog stores billers and their available services. This separates biller information from payment execution.

### 3. Biller Integration
Different billers require different communication formats. The Adapter pattern provides a common interface, and the Factory pattern selects the correct adapter.

### 4. Payment Processing
Payment Processing coordinates payment creation, wallet operations, biller communication, and payment status transitions. Idempotency is used to reduce duplicate processing.

### 5. Notifications
Notifications are stored in an outbox-style table and processed separately from the payment workflow. Provider interfaces allow different SMS and Push implementations.

### 6. Audit Logging
Audit logs were added to record important wallet operations, including top-ups, holds, captures, and releases.

## Current Architecture
The implemented backend is organized into modules:
- Accounts and Wallet
- Biller Catalog
- Payment Processing
- Biller Integration
- Fees and Commissions
- Notifications
- Audit Logging

The application uses FastAPI, PostgreSQL, SQLAlchemy, Alembic, and Docker.

## Known Limitations
- Real SMS and Push providers are not connected; logging providers are used.
- Full payment reconciliation for Unknown results is not implemented.
- External biller contracts require verification against the instructor's mock server.
- Fraud checks and payment limits are not claimed as fully implemented by every module.
