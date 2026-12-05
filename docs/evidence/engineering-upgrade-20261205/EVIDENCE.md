# P01 engineering upgrade — 5 December 2026

## Scope
Baseline cac4a136e60ecce9b62f2a5cd5018447855ba61d. Isolated worktree, public synthetic Demo only; no private workbook, actual TikTok export, token key or business database accessed. Existing SQL schema, incremental pipeline, FastAPI, Docker/Airflow wrapper and distinct standard-library Pawchoice adapter retained. AI-assisted engineering lab, not independent candidate performance or production certification.

| Check | Before | After |
|---|---|---|
| Core test cases | 189 passed, 4 expected private-workbook skips | 189 passed, 4 expected skips |
| Pawchoice adapter | 13 passed | 20 passed, 4 subtests |
| Total passed (excluding skips and subtests) | 202 | 209 |
| Core lint E7/E9/F | PASS | PASS |
| Pawchoice lint E7/E9/F | 89 findings | PASS with one documented F401 file exception |
| Original tracked Python ASTs | 49 files | 49 equivalent |
| Dependency lock | None | uv.lock |
| Demo DQ | 0 critical/error/warning | same |
| Four stable business report hashes | baseline | byte-identical |

Python 3.12.10; exact direct dependency versions from baseline: {"python": "3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 12:21:36) [MSC v.1943 64 bit (AMD64)]", "openpyxl": "3.1.5", "fastapi": "0.165.1", "uvicorn": "0.55.0", "httpx2": "2.18.0"}. Old requirements and Docker build retained. Format scoped to Pawchoice, not the entire repo; one unused test import preserved to maintain AST. Core pytest produced one warning; see raw log. Runtime-sensitive run summary and data quality report hashes were not required to match because timestamps and runtime vary. The four exact matches cover campaign payment, daily sales, payment status and rejection summary. Fresh DB, Demo pipeline, export and original unittest suites passed in both environments; new pytest suites pass in locked environment.

## Source contracts
Seven additional unittest cases exercise missing vs zero refund, absent order in later snapshot, four invalid monetary subcases, excessive return quantity, future creation date, monthly mismatch and corrected source replay, and order vs SKU aggregation. Existing behavior retained; no automatic revised historical scope replacement, no inference of refund or settlement equivalence. Synthetic tests use a fictional key only; no key files published. No linked recovery ID claim for this adapter, which records separate FAIL/PASS runs.

## Query performance
Existing scripts/08_performance_benchmark.py executed with 100,000 fictional orders and 100,000 payments, 20 timed repetitions per query per condition, warm query cache. Existing single-column vs already-defined composite indexes:
- Daily sales 12.821 -> 10.490 ms (1.22x).
- Payment daily 75.956 -> 36.777 ms (2.07x).
- Result parity independently verified by temporarily dropping candidate indexes inside a rollback transaction in the disposable benchmark database; group keys/counts identical, totals within absolute 1e-6; both indexes restored.
This verifies pre-existing indexing behavior; no new production index, no performance gain attributed to uv/Ruff or claim of cold-cache, CPU/RSS or production throughput. No Polars: the adapter uses standard library and SQLite with exact integer satang and no demonstrated need for engine replacement.

## Reproduce
```bash
uv sync --locked --python 3.12
uv run --locked ruff check scripts api airflow tests labs/pawchoice
uv run --locked ruff format --check labs/pawchoice
uv run --locked python scripts/05_run_pipeline.py
uv run --locked python scripts/06_export_portfolio_outputs.py
uv run --locked pytest -q tests
uv run --locked pytest -q labs/pawchoice
uv run --locked python scripts/08_performance_benchmark.py
```
Use a disposable checkout in Demo mode only. Rollback: revert scoped upgrade commit; no schema/data migration or cloud changes.

## Evidence
The screenshots below show actual selected logs in a browser viewer, not native terminal UI.

![before](before-log-view.png)

![after](after-log-view.png)

![benchmark](benchmark-log-view.png)

[Baseline](baseline.json) | [Phase 1](phase1.json) | [Core tests](final-core.txt) | [Adapter tests](final-pawchoice.txt) | [SQL benchmark](sql-benchmark.txt) | [Query parity](benchmark-parity.json)

## SHA-256
- after-format.txt: 81e0708af79a682467b0ecbd3453a0a33cfcbbe2812201b4d4f405f78ded2976
- after-log-view.png: 9ada78dd6b5cd8a6ef5f119df6198342316c34681095eaf62e9b7072c49d30de
- after-ruff.txt: a4443afdcfb6d7363adb285762515ccf7cf50473b1a05c20c1a50f6bed4d26b0
- baseline.json: 71e709f9f41d9f2de09b7500a8af5da4ed44a4e49ae366f4a5dd5e9fe8fb21c8
- before-core-lint.txt: a4443afdcfb6d7363adb285762515ccf7cf50473b1a05c20c1a50f6bed4d26b0
- before-log-view.png: 008453167d41019f221f581ccb02c74171dbaffa588086eff25f9c8972a68d58
- before-pawchoice.txt: cc1091aaf3c6f9b7337cdcea3304c402fcce0535c47cfe65c0a86686f56e4ef3
- before-ruff.txt: d227b422a30882206e6715c16c8d5d8dc93ede7804505c6533256b7ecb30e0c4
- benchmark-log-view.png: d886ce7f7184e8865f9a485c5a82f6ce10acba0938e0548b342a562674888e27
- benchmark-parity.json: a3fe49052981d9b76e39f1111673066fb397cb23cac001a7ee5b06c0502ee8aa
- final-core.txt: e4cf465e4dd8e32ff41cb54d302c9377f70da698cbd48a84b4858811eab72770
- final-pawchoice.txt: 9f38c3a20e8374e0735daf5603ad251e77d872d5de2f66d834f724eb2bb88876
- new-format-check.txt: 55b5a2cb0bdd55641f1b6dad60805a4c29520e41d507781e75aa8ec8d6ed9a10
- new-lint.txt: a4443afdcfb6d7363adb285762515ccf7cf50473b1a05c20c1a50f6bed4d26b0
- phase1.json: 7345baf058b1c64f303ae7d5b7c361b2cf23fa5fb2078c0330f3ab108b862313
- sql-benchmark.txt: 973efdfefe0a1f0f9a672b3c2a9c361e27a3ac263b68b9bd52c714f3c23e4e4e
