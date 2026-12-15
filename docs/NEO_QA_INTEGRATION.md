# NEO QA integration candidate

Central reusable workflow and gate source pinned to b2e22066be52edfd3610a0cce9703a9dfca82e26. Existing CI jobs unchanged; final gate evaluates GitHub needs results for test, docker-test, locked-engineering. This is a CI aggregation check only. It is not a security scan, artifact provenance, runtime certification or deployment approval. Other workflows are outside this gate. No required status check configured. Pilot branch only; review before merge.
