# ADR-002: Biller Integration Architecture

- Status: Accepted
- Project: PayLink

## Context
PayLink integrates with multiple billers. Each biller may use a different communication protocol and request/response format.

## Decision
We use the Adapter and Factory patterns.

The BillerAdapter protocol defines a common interface. Each biller has its own adapter implementation:
- ElectroCoAdapter
- AquaCoAdapter
- TopUpNetAdapter

BillerFactory selects the appropriate adapter using the biller code.

## Consequences
- Payment Processing uses a common interface.
- Biller-specific communication details stay inside adapters.
- Adding another biller mainly requires a new adapter and factory registration.
- Different protocols do not need to be handled directly by Payment Processing.

## Limitations
The adapters are tested using mock HTTP transports. The ElectroCo API v2 request contract and callback authentication must be verified against the instructor's mock server before claiming full external integration.
