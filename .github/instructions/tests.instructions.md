---
applyTo: "tests/**/*.py"
---

# Test Suite Conventions

- Use Python's standard `unittest` framework so tests run without external test runner dependencies (`python -m unittest discover -s tests -v`).
- Never perform live network requests inside unit tests; mock `src.rbi_pipeline.rbi_crawler._http_get`, `download_new_pdf`, or `sync_new_to_hf`.
- Use `tempfile.TemporaryDirectory()` for all filesystem outputs, GNUPGHOME isolation tests, and index/MPHF fixtures.
- Preserve regression coverage for HTML footer PDF exclusion, HTTP/HTTPS URL normalization, `mphf_arena` prime-slot padding, `--fail-on-all-skipped`, and `AEO_REGULATORY_FAQ.md` zero-404 link and style compliance.
