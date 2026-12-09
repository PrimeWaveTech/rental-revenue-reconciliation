
import csv
import unittest
from collections import Counter
from decimal import Decimal
import reconciliation as r


def expected():
    path = r.DEFAULT_INPUT.parent / "expected_transactions.csv"
    with path.open() as f:
        return Counter(
            (x["transaction_id"], x["property_id"],
             x["reporting_month"], Decimal(x["amount"]))
            for x in csv.DictReader(f))


def actual(fn):
    return Counter(
        (t.transaction_id, t.property_id,
         t.reporting_month, t.amount)
        for t in fn(r.DEFAULT_INPUT))
class TestRevenue(unittest.TestCase):
    def test_a(self):
        self.assertEqual(expected(), actual(r.process_during_import))

    def test_b(self):
        self.assertEqual(expected(), actual(r.process_after_combining))