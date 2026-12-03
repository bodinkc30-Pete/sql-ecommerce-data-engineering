# TikTok Shop sales and order ingestion extension (P01)

This module demonstrates spreadsheet/CSV source integration, monthly file-based incremental loading, order snapshot history, grain-safe financial aggregation, audit and privacy controls. It uses Python standard library + SQLite and stays separate from the existing public Demo/Hybrid pipeline and its private influencer-payment workbook.

## Run the synthetic tests

From the repository root:

    python -m unittest discover -s labs/pawchoice -p "test_*.py" -v

Tests create disposable, fictional CSV and minimal OOXML report fixtures; no real company data is required. The parser targets the observed single-sheet report layout: analysis period in A1, matching metric headers in rows 3 and 9, monthly totals in row 4, daily data starting at row 10. It is not a general Excel reader.

## Authorized local ingestion

Keep the source files, private database, key and manifests outside Git. Example paths are placeholders:

    python labs/pawchoice/ingest.py D:/private/pawchoice D:/private/input/month.xlsx sales
    python labs/pawchoice/ingest.py D:/private/pawchoice D:/private/input/orders.csv orders --as-of 2026-12-03

The as-of date identifies the export snapshot, not an ingestion-time watermark. Keep one immutable source per month or snapshot date; changed content in an already loaded scope fails closed for human review. New order snapshots preserve history; current views select latest observed snapshot per order. Absence from a later export is not interpreted as deletion. Input sources need to contain the complete SKU set for each included order. Never reuse the same private DB with a different HMAC key; back up and protect the key separately, restrict OS access, and use encrypted storage where required.

## Contracts and grain

| Object | Grain and purpose |
|---|---|
| sources | source SHA-256, kind, scope, schema fingerprint, counts |
| runs | run ID, timestamps, PASS/SKIP/FAIL, sanitized error code |
| sales_daily | one shop/report day; 28 source metrics retained with explicit units |
| sales_monthly | one report month; exact GMV control total |
| order_snapshot | one pseudonymized order per snapshot |
| order_item_snapshot | one pseudonymized order/SKU pair per snapshot |
| latest_orders, latest_items | current observed state, no cross-snapshot duplication |
| daily_comparison | compare source daily GMV and created-date order aggregate; not proof of financial equivalence |

Money is stored as integer satang. Distinct order and SKU identifiers are HMAC-tokenized; names, phones, addresses, tax data, tracking IDs and unneeded free text are excluded from the database. The original input files remain sensitive and must not enter Git, CI artifacts, or public screenshots. Pseudonymization is not anonymization or encryption.

Repeated order amounts are stored once at order grain. Conflicting refund fields across item rows are flagged, not silently summed or resolved. Blank refund is unknown, not zero. Percentage-formatted text is preserved as explicit fraction; unformatted numeric metrics retain source numeric unit pending semantic verification. Timestamp fields preserve source-local wall time; timezone is not inferred. GMV daily/monthly reconciliation is exact; GMV versus order amount is only a comparison until discount, cancellation, refund, tax, shipping, event date and reporting definitions are aligned.

## Reliability and boundaries

Hash replay skips previously ingested content. Schema drift, missing files, ambiguous duplicate order/SKU, invalid amount, invalid quantity and conflicting order attributes block the transaction and leave a failure audit. Tests also cover snapshot updates, token key changes, same-scope conflicts and privacy. Source byte reads, file hash, accepted rows and audit are linked; no automatic replacement of revised historical source.

Local SQLite extension only: not an existing Airflow DAG or distributed deployment. No external alerting, raw PII export, company authorization for public disclosure, refund reconciliation, or influencer attribution is claimed. The original demo pipeline, its data contracts and existing database remain unchanged.

[SQL practice queries](queries.sql) | [Synthetic acceptance evidence](../../docs/evidence/pawchoice-extension-20261203/ACCEPTANCE.md)
