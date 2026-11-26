import unittest
from decimal import Decimal

from invoice import InvoiceLine, invoice_total


class InvoiceTotalTest(unittest.TestCase):
    def test_line_amount_is_exact(self):
        line = InvoiceLine("Hex bolt M8", 3, Decimal("0.445"))
        self.assertEqual(line.amount, Decimal("1.335"))

    def test_single_line_rounds_half_up(self):
        lines = [InvoiceLine("Hex bolt M8", 3, Decimal("0.445"))]
        self.assertEqual(invoice_total(lines), Decimal("1.34"))

    def test_total_rounds_once_after_summing(self):
        lines = [
            InvoiceLine("Hex bolt M8", 3, Decimal("0.445")),  # 1.335
            InvoiceLine("Washer M8", 7, Decimal("0.115")),  # 0.805
            InvoiceLine("Hex nut M8", 5, Decimal("0.067")),  # 0.335
        ]
        # Exact sum 2.475, rounded once: 2.48
        self.assertEqual(invoice_total(lines), Decimal("2.48"))


if __name__ == "__main__":
    unittest.main()
