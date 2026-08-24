import argparse
import json
import random
from datetime import datetime
from pathlib import Path

import pandas as pd


DEFAULT_SOURCE = Path("datasets/bootstrap")
DEFAULT_OUTPUT = Path("datasets/training/matching_pairs.csv")
DEFAULT_REPORT = Path("reports/matching-dataset-report.json")


def parse_date(value: str) -> datetime:
    text = str(value).strip()
    for pattern in ("%m/%d/%y", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, pattern)
        except ValueError:
            continue
    raise ValueError(f"Unsupported transaction date: {value}")


def split_records(records: list[dict], seed: int) -> dict[str, list[dict]]:
    shuffled = list(records)
    random.Random(seed).shuffle(shuffled)
    train_end = int(len(shuffled) * 0.70)
    validation_end = train_end + int(len(shuffled) * 0.15)
    return {
        "train": shuffled[:train_end],
        "validation": shuffled[train_end:validation_end],
        "test": shuffled[validation_end:],
    }


def pair_row(invoice_record: dict, transaction_record: dict, split: str, label: int) -> dict:
    transaction_text = (
        transaction_record["expected_ocr_result"]
        or f'{transaction_record["subject"]} {transaction_record["email_body"]}'
    )
    return {
        "split": split,
        "label": label,
        "data_source": "GROUND_TRUTH" if label == 1 else "GENERATED_NEGATIVE",
        "invoice_data_source": "PAYMENT_GROUND_TRUTH_PROXY",
        "invoice_id": invoice_record["invoice_id"],
        "invoice_number": invoice_record["invoice_id"],
        "invoice_date": invoice_record["transaction_date"].isoformat(),
        "invoice_amount": invoice_record["amount"],
        "invoice_party_name": invoice_record["recipient_name"],
        "invoice_description": f'Payment invoice for {invoice_record["recipient_name"]}',
        "transaction_id": transaction_record["transaction_id"],
        "transaction_date": transaction_record["transaction_date"].isoformat(),
        "transaction_amount": transaction_record["amount"],
        "transaction_description": transaction_text,
        "transaction_reference": transaction_record["transaction_id"],
        "transaction_bank_name": transaction_record["bank_name"],
        "transaction_sender_name": transaction_record["sender_name"],
        "transaction_recipient_name": transaction_record["recipient_name"],
    }


def hardness(invoice_record: dict, transaction_record: dict) -> tuple[float, float, str]:
    amount_base = max(
        float(invoice_record["amount"]), float(transaction_record["amount"]), 1.0
    )
    amount_distance = abs(
        float(invoice_record["amount"]) - float(transaction_record["amount"])
    ) / amount_base
    date_distance = abs(
        (invoice_record["transaction_date"] - transaction_record["transaction_date"]).days
    )
    return (
        round(amount_distance + min(date_distance, 60) / 120.0, 8),
        float(date_distance),
        transaction_record["transaction_id"],
    )


def load_records(source: Path) -> list[dict]:
    ground_truth = pd.read_csv(source / "ground_truth.csv", dtype=str).fillna("")
    transactions = pd.read_csv(source / "transactions.csv", dtype=str).fillna("")
    emails = pd.read_csv(source / "emails.csv", dtype=str).fillna("")

    for name, frame, key in (
        ("ground_truth", ground_truth, "transaction_id"),
        ("transactions", transactions, "transaction_id"),
        ("ground_truth", ground_truth, "email_id"),
        ("emails", emails, "email_id"),
    ):
        if frame[key].duplicated().any():
            raise ValueError(f"{name}.{key} must be unique")

    joined = ground_truth.merge(
        transactions[["transaction_id", "invoice_id"]],
        on="transaction_id",
        how="left",
        validate="one_to_one",
        suffixes=("", "_transaction"),
    ).merge(
        emails[["email_id", "subject", "email_body"]],
        on="email_id",
        how="left",
        validate="one_to_one",
        suffixes=("", "_email"),
    )
    if joined["invoice_id_transaction"].isna().any():
        raise ValueError("Every ground-truth transaction must exist in transactions.csv")
    if (joined["invoice_id"] != joined["invoice_id_transaction"]).any():
        raise ValueError("Ground-truth and transaction invoice identifiers disagree")
    if joined["subject_email"].isna().any():
        raise ValueError("Every ground-truth email must exist in emails.csv")

    records: list[dict] = []
    for row in joined.to_dict(orient="records"):
        amount = float(row["amount"])
        if amount <= 0:
            raise ValueError("Matching amounts must be greater than zero")
        records.append(
            {
                "invoice_id": str(row["invoice_id"]).strip(),
                "transaction_id": str(row["transaction_id"]).strip(),
                "transaction_date": parse_date(row["transaction_date"]),
                "amount": amount,
                "bank_name": str(row["bank_name"]).strip(),
                "sender_name": str(row["sender_name"]).strip(),
                "recipient_name": str(row["recipient_name"]).strip(),
                "subject": str(row["subject_email"] or row["subject"]).strip(),
                "email_body": str(row["email_body_email"] or row["email_body"]).strip(),
                "expected_ocr_result": str(row["expected_ocr_result"]).strip(),
            }
        )
    if len({record["invoice_id"] for record in records}) != len(records):
        raise ValueError("Each bootstrap invoice_id must occur exactly once")
    return records


def build_dataset(
    source: Path,
    output: Path,
    report_path: Path,
    negatives_per_positive: int,
    seed: int,
) -> dict:
    records = load_records(source)
    splits = split_records(records, seed)
    pairs: list[dict] = []

    for split_name, split_records_value in splits.items():
        for invoice_record in split_records_value:
            pairs.append(pair_row(invoice_record, invoice_record, split_name, 1))
            candidates = [
                candidate
                for candidate in split_records_value
                if candidate["transaction_id"] != invoice_record["transaction_id"]
            ]
            candidates.sort(key=lambda candidate: hardness(invoice_record, candidate))
            for candidate in candidates[:negatives_per_positive]:
                pairs.append(pair_row(invoice_record, candidate, split_name, 0))

    frame = pd.DataFrame(pairs)
    duplicate_pair = frame.duplicated(["invoice_id", "transaction_id"]).any()
    if duplicate_pair:
        raise ValueError("Generated matching pairs must be unique")
    for invoice_id, group in frame.groupby("invoice_id"):
        if group["split"].nunique() != 1:
            raise ValueError(f"Invoice {invoice_id} leaked across data splits")

    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    split_counts = {
        split: {
            "records": int(len(group)),
            "positive": int((group["label"] == 1).sum()),
            "negative": int((group["label"] == 0).sum()),
        }
        for split, group in frame.groupby("split")
    }
    report = {
        "datasetVersion": "matching-bootstrap-2026-08",
        "sourceDirectory": str(source),
        "output": str(output),
        "seed": seed,
        "negativeStrategy": "four nearest amount/date candidates within split",
        "negativesPerPositive": negatives_per_positive,
        "sourceGroundTruthRecords": len(records),
        "pairRecords": len(frame),
        "uniqueInvoices": int(frame["invoice_id"].nunique()),
        "uniqueTransactions": int(frame["transaction_id"].nunique()),
        "splitCounts": split_counts,
        "limitations": [
            "Invoice fields are payment-ground-truth proxies, not real invoice documents",
            "Negative labels are generated and must not be represented as user review",
            "Email and OCR text frequently contain the invoice identifier explicitly",
            "The bootstrap data is synthetic and uses one recipient",
        ],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build bootstrap matching pairs")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--negatives-per-positive", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    arguments = parser.parse_args()
    if arguments.negatives_per_positive <= 0:
        raise ValueError("negatives-per-positive must be greater than zero")
    report = build_dataset(
        arguments.source,
        arguments.output,
        arguments.report,
        arguments.negatives_per_positive,
        arguments.seed,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
