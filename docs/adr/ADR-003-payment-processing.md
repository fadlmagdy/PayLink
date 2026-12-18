# ADR-003: Payment Processing and State Management

- Status: Accepted
- Project: PayLink

## Context
A bill payment involves multiple steps: creating a payment, reserving wallet funds, contacting a biller, and recording the result. Failures and timeouts must not cause invalid state transitions or duplicate processing.

## Decision
Payment Processing uses a defined payment lifecycle and validates transitions through a centralized transition function.

Supported states:
- Initiated
- FundsHeld
- SentToBiller
- Completed
- Failed
- Rejected
- Unknown

The payment service coordinates the workflow and wallet operations. Idempotency keys are used to prevent duplicate payment requests.

## Consequences
- Invalid payment transitions are rejected.
- Payment state changes are easier to test.
- Unknown represents a result that cannot yet be confirmed.
- Wallet operations and payment processing use database transactions.

## Limitations
The current implementation supports the Unknown state and later transitions to Completed or Failed. A complete scheduled reconciliation and retry mechanism is not claimed.
