from app.biller_integration.adapters.aquaco import AquaCoAdapter
from app.biller_integration.adapters.electroco import ElectroCoAdapter
from app.biller_integration.adapters.topupnet import TopUpNetAdapter


class BillerFactory:
    """Factory Pattern: centralizes adapter selection and hides protocol details."""

    @staticmethod
    def create(code: str):
        adapters = {
            "electroco": ElectroCoAdapter,
            "aquaco": AquaCoAdapter,
            "topupnet": TopUpNetAdapter,
        }
        try:
            return adapters[code.lower()]()
        except KeyError as exc:
            raise ValueError(f"Unsupported biller: {code}") from exc
