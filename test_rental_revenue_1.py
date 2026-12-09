

"""Check both rental revenue repairs against the transaction reference."""

import csv
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path

from reconciliation import process_after_combining, process_during_import

PROJECT_DIR = Path(__file__).resolve().parent
BOOKING_CSV = PROJECT_DIR / "booking_transactions.csv"
EXPECTED_CSV = PROJECT_DIR / "expected_transactions.csv"


def read_expected_transactions():
    with EXPECTED_CSV.open(newline="", encoding="utf-8") as source:
        return Counter(
            (
                row["transaction_id"].strip(),
                row["property_id"].strip(),
                row["reporting_month"].strip(),
                Decimal(row["amount"].strip()),
            )
            for row in csv.DictReader(source)
        )


class RentalRevenueTransactionsTest(unittest.TestCase):
    def check_transactions(self, process):
        actual = Counter(
            (txn.transaction_id, txn.property_id, txn.reporting_month, txn.amount)
            for txn in process(BOOKING_CSV)
        )
        expected = read_expected_transactions()

        self.assertEqual(
            actual,
            expected,
            f"\nMissing or undercounted: {dict(expected - actual)}"
            f"\nExtra or overcounted: {dict(actual - expected)}",
        )

    def test_candidate_a_during_import(self):
        self.check_transactions(process_during_import)

    def test_candidate_b_after_combining(self):
        self.check_transactions(process_after_combining)


if __name__ == "__main__":
    unittest.main()
