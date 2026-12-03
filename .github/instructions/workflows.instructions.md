---
applyTo: ".github/workflows/**/*.yml"
---

# GitHub Actions Workflow Standards

- Declare explicit minimal `permissions` on every workflow or job (`contents: read` by default; `security-events: write` scoped strictly to CodeQL `analyze`; `id-token: write` and `attestations: write` scoped strictly to release attestation jobs).
- Set `timeout-minutes` on every job (`<= 59` on `copilot-setup-steps`).
- All workflows that push to `main` (`00_bootstrap.yml`, `01_continuous_conversion.yml`, `02_weekly_rbi_hf_github_sync.yml`, `03_integrity_audit.yml`) must share the single concurrency group `rbi-markdown-conversion-pipeline` with `cancel-in-progress: false` and check out `ref: main`.
- Never use `cache: "pip"` in `actions/setup-python` unless a root dependency manifest (`requirements.txt` or `pyproject.toml`) is added.
- Do not modify `.github/workflows/` from workflows authenticated with `GH_PAT` (which carries Contents scope only).
