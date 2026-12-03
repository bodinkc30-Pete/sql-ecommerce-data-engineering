# P01 — Evidence audit, 4 December 2026

## What, why, who, where, when and how

- **What:** Order/SKU grain, GMV control, replay, schema drift, privacy and recovery.
- **Why:** let technical reviewers verify the data-engineering behavior rather than relying on a skill list.
- **Who:** evidence collected and documented with AI assistance at the repository owner's request. No independent candidate assessment is asserted.
- **Where:** existing GitHub-hosted CI; screenshots captured from a clean browser session on the owner's Windows workstation.
- **When:** source run and timestamps are linked below; evidence collection UTC: 2026-12-03T17:28:19+00:00.
- **How:** opened the original public Actions run page, captured its actual UI, verified run ID and source commit in the page, and selected relevant actual job-log excerpts. No fresh runtime or cloud deployment was triggered by the collection itself.

## Result

Hosted regression ran 193 existing tests and 13 synthetic TikTok adapter tests; order/SKU grain, schema drift, replay, missing-file recovery, and privacy checks passed. Selected demo metrics show 10 read, 9 written, 1 rejected.

- [Original workflow run 47139668405](https://github.com/bodinkc30-Pete/sql-ecommerce-data-engineering/actions/runs/47139668405)
- [Original job 144371357550](https://github.com/bodinkc30-Pete/sql-ecommerce-data-engineering/actions/runs/47139668405/job/144371357550)
- Tested source commit: 33b403861eec7613b6d1db94d478f516d95f479e.
- Repository HEAD at evidence collection: 33b403861eec7613b6d1db94d478f516d95f479e. A subsequent evidence-only commit is not the source commit of the pictured run.

## Direct screenshot — actual GitHub Actions UI

![Direct GitHub Actions run screenshot](ci-direct.png)

The capture shows the actual public workflow overview, not a reconstructed UI. Workflow success is not proof that every possible production failure was tested.

## Selected execution output — browser log viewer

![Browser capture of selected actual execution output](execution-log-view.png)

[Selected timestamped execution log](selected-execution-log.txt). Only relevant public-safe log excerpts were retained; the complete log remains on the original CI job. P02's long E2E JSON is parsed to selected fields for readability. This is not a direct application or terminal screenshot.

## Scope and remaining evidence gaps

Hosted synthetic Demo and TikTok adapter tests. Private Pawchoice data is excluded.

**Next evidence:** Direct SQL client schema/query screenshot with synthetic inputs; fulfillment and cross-source financial reconciliation require business definitions.

Existing architecture diagrams and historical evidence remain unchanged. This audit does not certify production readiness or the candidate's independent competence. No private business data, raw customer files, credentials or new cloud resources were used.

## Integrity

| File | SHA-256 |
|---|---|
| ci-direct.png | c5ca7d6021f122110c74e898608fc4ebbc1517092edcdeb47a76ed12d51f90e2 |
| execution-log-view.png | bff1183287af494402d98d6ba3e3603b4e888daacb5d66ad8077d90dce52acf9 |
| selected-execution-log.txt | 55105013ab34f9b5d91c1649c30127c8e286ff893216b85fba95ae12f1daacdc |
