# P01 — Fresh native SQL evidence, 4 December 2026

## Result and scope

Fresh run of the repository TikTok adapter with fictional two-month reports and three order-item rows. 61 daily rows, two orders, three items, one refund conflict, three PASS, two SKIP and one deliberate SOURCE_MISSING failure. Monthly GMV reconciled, integrity_check ok, zero foreign-key violations. Amounts are synthetic satang. Missing-source audit is shown; a linked recovery of that missing file was not asserted in this run.

Runtime: isolated local synthetic lab, Windows, Python SQLite CLI or actual PostgreSQL psql. Captured the dedicated native console window itself; no reconstructed log viewer. AI-assisted execution and collection at the repository owner's request; not an independently completed candidate test.

Source commit: 9b7c7514bc9aef406b4c29d3948591e0d42500de. No raw company data, private database or secret keys published. No new paid cloud resource.

## Reproduce

Use labs/pawchoice/test_ingest.py fixture helpers sales(), row() and csvfile(); run the adapter ingest.load() with two different months, replay one month, attempt a missing file, load a synthetic order CSV and replay it. Query a disposable SQLite database with python -m sqlite3. The original automated suite remains available via python -m unittest discover -s labs/pawchoice -p test_*.py -v.

[Machine-readable run result](result.json)

## Schema and composite primary key

![Schema and composite primary key](schema-keys.png)

## Order grain, refund validation and integrity

![Order grain, refund validation and integrity](quality.png)

## Monthly GMV reconciliation across 61 synthetic days

![Monthly GMV reconciliation across 61 synthetic days](reconciliation.png)

## Run audit: replay and deliberate missing-source failure

![Run audit: replay and deliberate missing-source failure](audit-error.png)

## Integrity

| File | SHA-256 |
|---|---|
| schema-keys.png | 65842f9031453c4b0ef46272ddd211f23d6cc87c9ea665789f4a8a347531bdc5 |
| quality.png | 0df5aeb40bcf69ae116f9260d8b793bf775708784e798fb137790c3fe72deed3 |
| reconciliation.png | 28488c7acd477d92ffc4a2ff15f87ae945ae7de8f215b0a28f6fe8a3d4b83b3d |
| audit-error.png | e69c2dda22dbdfdcd1cf8d555f787fde29b8d3be916bb0d5e337823955aa631e |
| result.json | 9482ba1f1c88d4ceca43199def0ad34ddd5222c334be1aa32ccf853d828e62a4 |
