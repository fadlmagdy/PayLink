# ADR-001: Database and Ledger Design

- Status: Accepted
- Project: PayLink

## Context
PayLink handles customer wallets and bill payments. Financial operations must be stored persistently and must be traceable. The system needs relational data and database migrations.

## Decision
We use PostgreSQL with SQLAlchemy ORM and Alembic migrations.

Wallet operations use ledger entries to record credits and debits. Wallet holds are stored separately to represent funds reserved during payment processing. Audit logs record important wallet operations.

## Consequences
- Relational constraints help maintain data consistency.
- Alembic provides version-controlled database migrations.
- Ledger entries provide a history of wallet movements.
- Wallet holds separate reserved funds from completed debits.
- Database transactions are important to prevent inconsistent financial operations.

## Limitations
The current audit implementation covers the wallet operations implemented in the Accounts and Payment Processing modules. It does not claim complete auditing of every administrative action.
