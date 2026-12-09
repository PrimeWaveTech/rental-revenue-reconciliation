"""Baseline rental revenue reconciliation using fictional data."""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED_COLUMNS = (
    "export_batch_id", "transaction_id", "booking_id", "property_id",
    "posted_at", "transaction_type", "amount",
)
DEFAULT_INPUT = Path(__file__).resolve().parent / "booking_transactions.csv"
CENT = Decimal("0.01")


@dataclass(frozen=True)
class Transaction:
    export_batch_id: str
    transaction_id: str
    booking_id: str
    property_id: str
    posted_at: datetime
    transaction_type: str
    amount: Decimal

    @property
    def reporting_month(self) -> str:
        return f"{self.posted_at:%Y-%m}"

    @property
    def is_refund(self) -> bool:
        return self.transaction_type == "refund"


def parse_amount(raw: str) -> Decimal:
    try:
        value = Decimal(raw.strip())
    except InvalidOperation as exc:
        raise ValueError(f"invalid amount {raw!r}") from exc
    if not value.is_finite():
        raise ValueError(f"amount must be finite, got {raw!r}")
    if value.as_tuple().exponent < -2:
        raise ValueError(f"amount has more than 2 decimal places: {raw!r}")
    return value


def iter_transactions(path: Path) -> Iterator[Transaction]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [field for field in REQUIRED_COLUMNS if field not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name}: missing required columns {missing}")
        for line_number, row in enumerate(reader, start=2):
            try:
                yield Transaction(
                    export_batch_id=row["export_batch_id"].strip(),
                    transaction_id=row["transaction_id"].strip(),
                    booking_id=row["booking_id"].strip(),
                    property_id=row["property_id"].strip(),
                    posted_at=datetime.fromisoformat(row["posted_at"].strip()),
                    transaction_type=row["transaction_type"].strip().lower(),
                    amount=parse_amount(row["amount"]),
                )
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValueError(f"{path.name} line {line_number}: {exc}") from exc


def read_transactions(path: Path) -> list[Transaction]:
    return list(iter_transactions(path))


def combine_export_batches(transactions: list[Transaction]) -> list[Transaction]:
    return list(transactions)


def transaction_details(t):
    return (t.booking_id, t.property_id,
            t.posted_at, t.transaction_type, t.amount)


def resolve_duplicate_transactions(rows):
    seen = {}
    for t in rows:
        if not t.transaction_id:
            raise ValueError("Missing ID")

        old = seen.get(t.transaction_id)
        if old is None:
            seen[t.transaction_id] = t
            yield t
        elif transaction_details(old) != transaction_details(t):
            raise ValueError("Conflicting transaction")


def process_during_import(path):
    return list(resolve_duplicate_transactions(
        iter_transactions(path)))

def process_after_combining(path):
    rows = read_transactions(path)
    return list(resolve_duplicate_transactions(rows))

def run(input_path):
    transactions = process_after_combining(input_path)
    return net_revenue_by_property_month(transactions)


def net_revenue_by_property_month(
    transactions: Iterable[Transaction],
) -> dict[tuple[str, str], Decimal]:
    totals: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
    for txn in transactions:
        totals[txn.property_id, txn.reporting_month] += txn.amount
    return dict(sorted(totals.items()))


def write_csv(totals: dict[tuple[str, str], Decimal], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["property_id", "reporting_month", "net_revenue"])
        for (property_id, month), total in totals.items():
            writer.writerow([property_id, month, f"{total.quantize(CENT):.2f}"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report net revenue by property and month.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        totals = run(args.input)
        if args.output:
            write_csv(totals, args.output)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"{'property_id':<12}{'month':<10}{'net_revenue':>14}")
    for (property_id, month), total in totals.items():
        print(f"{property_id:<12}{month:<10}{total.quantize(CENT):>14,.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
