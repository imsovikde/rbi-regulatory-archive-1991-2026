# Copilot Repository Instructions

This repository (`imsovikde/rbi-regulatory-archive-1991-2026`) maintains a 1:1 SHA-256-verified Markdown mirror of Reserve Bank of India (RBI) regulatory PDFs (1991-2026) and an agent-first statutory indexing pipeline in Python 3.11+.

## Core Rules

1. **Read-Only `data/` Corpus**: Never modify files inside `data/` manually. Changes to regulatory content come only from `src/rbi_pipeline/runner.py` and `src/rbi_pipeline/converter.py`.
2. **Preserve Dynamic Sync Markers**: When editing `README.md`, `INDEX.md`, or `ARCHITECTURE.md`, keep `<!-- PROGRESS-START/END -->` (in `README.md`) and `<!-- DYNAMIC_STATS_START/END -->` (in `README.md`, `INDEX.md`, and `ARCHITECTURE.md`) intact, and update the generators in `src/rbi_pipeline/indexer.py`, `src/rbi_pipeline/dynamic_meta.py`, and `src/rbi_pipeline/metadata_sync.py` so weekly automated syncs do not overwrite documentation changes.
3. **Prose Standard**: Write plain, verifiable technical prose. Do not use em dashes, en dashes, spaced double hyphens, "not X, but Y" phrasing, or promotional buzzwords (see banned list in `src/rbi_pipeline/human_style_linter.py`). Verify with `python -m src.rbi_pipeline.human_style_linter`.
4. **Security and Scope**: Crawler logic in `src/rbi_pipeline/rbi_crawler.py` is restricted to public RBI hosts (`rbi.org.in`, `www.rbi.org.in`, `rbidocs.rbi.org.in`) and Hugging Face dataset `imsovikde/rbi-regulatory-archive-1991-2026`. Never hardcode credentials, tokens, or local user filesystem paths.
5. **Verification**: Run `python -m unittest discover -s tests -v`, `python -m src.rbi_pipeline.human_style_linter`, `python scripts/verify_links.py`, and `python scripts/audit_parity.py --pr-mode --no-write-audit` before proposing or merging changes.
