# P01 TikTok ingestion extension — synthetic acceptance (3 Dec 2026)

AI-assisted extension at the repository owner's request. Only generated fixtures were used for the public evidence. Real source data, file manifests, run IDs, business amounts, counts and private database remain on the workstation and are not published.

The local synthetic suite passed all 13 tests after correcting an initial test failure that exposed missing enforcement of the stable pseudonymization key contract. The key fingerprint is now checked before ingest or skip; the test verifies rejection when a different key is used. No test was disabled. Other tested controls include exact monthly GMV reconciliation, missing-file recovery, source hash replay, schema drift, order/SKU grain, conflicting refund fields, order snapshot updates, same-scope review, ambiguous duplicate rejection, source unit preservation and exclusion of unnecessary personal fields.

[Actual synthetic unittest output](synthetic-tests.txt) | [Browser log viewer screenshot](synthetic-tests.png)

The extension is separate from existing P01 Demo/Hybrid execution. It does not claim a new live cloud runtime, production certification, reconciliation of GMV against order settlement, or an independently completed candidate assessment. Source-local timestamps and non-explicit percentage units require business confirmation. See [module documentation](../../labs/pawchoice/README.md) and [SQL practice](../../labs/pawchoice/queries.sql).
