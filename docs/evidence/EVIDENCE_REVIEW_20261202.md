# P01 evidence review — 2026-12-02

## Scope and provenance
AI-assisted execution and review at repository owner's request, on an isolated Windows copy made with git archive at commit 912f1f8a62da2c37e7f7d6dab939956830238f44. Only tracked synthetic CSVs; no private Pawchoice workbook or original working database. A new Python virtual environment used the repository requirements; exact versions in environment.txt. No new Airflow or Docker execution in this audit. Candidate independent execution and explanation are not certified.

## Evidence index
| Item | Status | Evidence |
|---|---|---|
| Historical automated tests | 59 tests, superseded by fresh 193-test suite | ../images/automated_tests_passed.png |
| Historical quality screenshot | Six packs, superseded by current seven | ../images/quality_checks_passed.png |
| Historical pipeline screenshot | Withdrawn: local username/path visible; original in private archive | Git history may retain old image |
| Fresh demo, tests, quality | Actual log viewer capture; 189 passed, 4 expected skips, 0 failures | [Screenshot](2026-12-02/demo-tests-quality-log-view.png) |
| Missing-source incident and recovery | Actual log/SQL viewer capture, full linked run IDs | [Screenshot](2026-12-02/missing-source-recovery-log-view.png) |
| Machine-readable query results | Actual SQL and source count comparison | [JSON](2026-12-02/verification.json) |
| Dependencies | Installed version inventory | [Environment](2026-12-02/environment.txt) |

The two new PNGs are browser captures of curated, sanitized actual logs and SQL results, not direct terminal or DBeaver screenshots. Selected log lines omit local paths and non-ASCII output with encoding issues; original logs retained privately. No result metrics fabricated. Historical screenshots were visually reviewed, not independently authenticated.

## Execution and incident timeline (UTC)
- 10:25:42–10:25:43: baseline SUCCESS, run 60d36b03-e608-4ea7-9beb-3e05833ec152; CLI duration 1.43 seconds. Exported six CSV outputs (some empty in Demo).
- Local unittest discovery: 193 tests in 1.859 seconds; OK (skipped=4). 189 passed, 4 private-workbook expected skips. Test log includes controlled failures, not suite failures.
- 10:26:28–10:26:29: controlled missing payments.csv, run 9ef98a6f-5f16-4715-9afe-29c4a95fa837. LOAD_RAW_DATA failed, FileNotFoundError, non-retryable, exit 1. Root cause: source file temporarily moved within isolated lab. STEP_FAILURE alert 1, one occurrence.
- Restored source file and verified SHA-256 equality. Recovery invoked with --recovery-of and failed run ID, exit 0.
- 10:26:29–10:26:30: declared RECOVERY SUCCESS, run 04fdc33f-6b6d-4d21-9aa2-a6296888da45, 1.05 seconds CLI duration. SQLite pipeline_audit confirms durable recovery linkage.
- Verified source counts versus core: customers 5/5, products 5/5, orders 5/5, order_items 7/7, payments 5/5. PRAGMA foreign_key_check returned zero. Seven quality packs reported PASS; influencer payment pack evaluated zero rows.
- 10:27:18: after recovery verification, acknowledged then resolved alert via CLI. Acknowledgement was later than recovery in this drill; operational runbook recommends acknowledgement when investigation starts.
- SQLite inventory: 25 tables, 20 views, 57 named indexes, 32 assets, 34 lineage edges, 36 runtime lineage events across runs. Recovery lineage: 10 SUCCESS, 5 SKIPPED.

## Interview and role mapping
HR: explain business objective, actual contribution, synthetic scope and evidence.
DE: why a missing file is not blindly retried; how pipeline_audit and recovery_of_run_id preserve incident linkage; how incremental replay avoids duplication.
DA: how source counts, order/payment relationships and reconciliation support trusted data; row counts alone do not establish complete business correctness.
QA: expected vs actual failure, exit codes, seven quality packs, four skipped tests, and regression evidence.
Operations: use failed step, run ID and alert lifecycle; verify before resolving; use runbook and preserve audit trail.
Governance: asset registry, static lineage versus runtime events, and privacy-safe public evidence.
Exercise: reproduce missing-file drill in a fresh synthetic clone; identify failure using queries/05_incident_troubleshooting.sql, restore only the correct file, declare recovery and compare source/core counts. Explain the limits of count-only reconciliation.

## Remaining gaps
Direct terminal / SQL client screenshots, newly executed Docker and Airflow runtime, full private-mode test suite, alert acknowledgement before recovery, actual external alert delivery, manufacturing/MES-specific pipeline and independent candidate demonstration remain separate work. Git history was not rewritten; historical image may remain accessible.