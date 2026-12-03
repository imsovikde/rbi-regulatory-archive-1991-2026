# Changelog

All notable repository, pipeline, index, and governance changes are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and release tags use calendar versioning (`vYYYY.MM.0`; pre-tag archive milestones list commit dates).

## [2026.12.0] - 2026-12-03

### Added
- `LICENSE` (Apache-2.0) and `NOTICE` clarifying Apache-2.0 scope for code and indexes alongside public-publication status for RBI source documents.
- `CITATION.cff` (`1.2.0`) enabling GitHub Cite this repository (APA and BibTeX).
- `.github/FUNDING.yml` enabling GitHub Sponsors (`imsovikde`).
- `.gitattributes` and `.editorconfig` for Linguist classification and consistent line endings.
- `AGENTS.md`, `.github/copilot-instructions.md`, `.github/instructions/*.instructions.md`, `.github/agents/*.agent.md`, and `.github/workflows/copilot-setup-steps.yml`.
- `.github/workflows/ci.yml`, `.github/workflows/codeql.yml`, `.github/workflows/dependency-review.yml`, `.github/workflows/release.yml` (with `actions/attest@v4`), and `.github/release.yml`.
- `.github/DISCUSSION_TEMPLATE/` forms (`q-a.yml`, `ideas.yml`, `show-and-tell.yml`).

### Changed
- Rewrote `README.md`, `llms.txt`, `llms-full.txt`, and `src/rbi_pipeline/indexer.py` for Answer Engine Optimization (AEO) and `llmstxt.org` structure while keeping automated progress markers intact.
- Updated `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, `.github/PULL_REQUEST_TEMPLATE.md`, and `.github/ISSUE_TEMPLATE/*.yml` with Python pipeline verification instructions.
- Added `--pr-mode` and `--no-write-audit` CLI flags and NUL-safe commit parsing to `scripts/audit_parity.py` Gate C while preserving strict signed-commit verification on `main`.
- Updated `src/rbi_pipeline/dynamic_meta.py` and `src/rbi_pipeline/metadata_sync.py` to preserve the 146-character About description, 20 Topics, and Apache-2.0 `CITATION.cff` fields across weekly syncs.

## [2026-11-30] - 2026-11-30

### Changed
- Autonomous weekly RBI and Hugging Face delta sync reached `88,368/88,368` converted Markdown documents (`100.0000%`, commit `456675150`) with `12/12` audit gates passing.

## [2026-11-22] - 2026-11-22

### Fixed
- Resolved GPG keyring verification in `scripts/audit_parity.py` via `.github/allowed_gpg_signers`.
- Resolved `rbi_crawler.py` WAF header triggers, footer PDF exclusion, and HTTP/HTTPS deduplication.
- Fixed `mphf_arena.py` prime-padded slot overflow and added `tests/test_sync_pipeline.py` (10 unit tests).

## [2026-11-15] - 2026-11-15

### Added
- Built `index/agent_router/` (`TRIAGE_GUIDE.md`, `AEO_REGULATORY_FAQ.md`, `active_master_directions_by_entity`, `circular_ref_to_path.json`, `citation_and_consequence_graph.jsonl`), 256 URL shards, `seo/schema_org_dataset.jsonld`, and `seo/sitemap_index.xml`.
- Enabled branch protection and repository Ruleset on `main`.
