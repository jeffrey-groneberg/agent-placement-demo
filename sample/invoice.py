"""Net totals for customer invoices, a tiny order-to-cash example.

Amounts are Decimal values. Commercial rounding (half up) to whole cents.
Business rule: the invoice total is the sum of the exact line amounts,
rounded once to cents.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


@dataclass(frozen=True)
class InvoiceLine:
    item: str
    quantity: int
    unit_price: Decimal  # net price per piece, up to three decimals

    @property
    def amount(self) -> Decimal:
        return self.quantity * self.unit_price


def to_cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def invoice_total(lines: list[InvoiceLine]) -> Decimal:
    return sum(to_cents(line.amount) for line in lines)
