# AGENTS.md: Repository Instructions for AI Coding Agents

This repository hosts the Python conversion pipeline (`src/rbi_pipeline/`, `scripts/`, `tests/`), SHA-256 verification ledgers (`manifest/`), deterministic agent indexes (`index/`, `llms.txt`, `llms-full.txt`, `INDEX.md`), and 88,368 converted Reserve Bank of India (RBI) regulatory Markdown files (`data/`, synchronized via `STATE.json`).

## Repository Layout

- `src/rbi_pipeline/`: Core Python pipeline (`converter.py`, `rbi_crawler.py`, `hf_enumerator.py`, `verifier.py`, `indexer.py`, `statutory_indexer.py`, `metadata_sync.py`, `dynamic_meta.py`, `seo_aeo_engine.py`, `human_style_linter.py`, `git_committer.py`, `runner.py`, and `math_kernel/`).
- `scripts/`: Audit, link verification, registration, Hugging Face sync, and SQLite FTS5 compilation scripts.
- `tests/`: Unit test suite (`tests/test_sync_pipeline.py`).
- `data/<Category>/<Year>/`: Converted Markdown documents and per-directory `INDEX.md` files (1:1 parity with upstream Hugging Face PDFs).
- `index/`: `agent_router/`, 256 `url_shards/`, `by_category/`, `by_year/`, `url_to_path_map.json`, and `url_collisions.json`.
- `manifest/`: `sha256_conversion_ledger.csv`, `hf_88236_inventory.jsonl`, `pdf_final_direct_urls.txt`, `state_ef.bin`, and yearly `catalog/<YYYY>.jsonl` shards.
- `seo/`: `schema_org_dataset.jsonld` and `sitemap_index.xml`.
- `.github/`: Workflows, community templates, Copilot instructions, path instructions, and custom agent definitions.

## Environment Setup

Python 3.11 or newer is required for all pipeline, verification, and test commands:

```bash
pip install zstandard pyyaml
```

## Required Verification Commands

Run these commands after making changes to source files, indexers, scripts, or documentation:

```bash
python -m unittest discover -s tests -v
python -m src.rbi_pipeline.human_style_linter
python scripts/verify_links.py
python scripts/audit_parity.py --pr-mode --no-write-audit
```

## Non-negotiable invariants

1. Data immutability: never hand-edit, reformat, or invent regulatory files under `data/`. All documents under `data/` must preserve 1:1 parity and exact `md_sha256` / `pdf_sha256` frontmatter hashes matching `manifest/sha256_conversion_ledger.csv`.
2. Excluded PDF parsers: never introduce `Docling` or `MinerU` as ground-truth parsers in `src/rbi_pipeline/`.
3. File size limit: keep every tracked file strictly below 95 MiB. Large indexes and catalogs must remain sharded by year or hash prefix.
4. Prose and AEO sync: all documentation and generated index prose must pass `python -m src.rbi_pipeline.human_style_linter` (no em dashes, no en dashes, no spaced double hyphens, no "not X, but Y" contrasts, and no promotional adjectives). Keep `<!-- PROGRESS-START/END -->` intact in `README.md` and `<!-- DYNAMIC_STATS_START/END -->` intact in `README.md`, `INDEX.md`, and `ARCHITECTURE.md`.
5. Windows `MAX_PATH` safety: preserve `\\?\` prefix helpers (`_win_path`) and CRLF-to-LF normalization (`replace("\r\n", "\n")`) when reading files under `data/`.
6. Commit and secret hygiene: never commit `.env` files, API tokens, private keys, untracked R2/D1 ingest scripts, or local machine paths. Commits on `main` must be signed (`git commit -S`). Automated workflows using `GH_PAT` must never modify `.github/workflows/`.
