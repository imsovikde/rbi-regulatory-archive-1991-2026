---
applyTo: "src/**/*.py,scripts/**/*.py"
---

# Python Pipeline Coding Standards

- Target Python 3.11+ with `from __future__ import annotations` and standard library preference (`urllib`, `html.parser`, `sqlite3`, `csv`, `json`, `hashlib`).
- Handle Windows `MAX_PATH` (260+ char filenames in legacy Circulars) by normalizing long paths with `\\?\` when `os.name == "nt"`, and normalize `\r\n` to `\n` before frontmatter or SHA-256 computation.
- Preserve 1:1 path parity between Hugging Face PDFs and `data/<Category>/<Year>/<exact-stem>.md`. Never alter document file stems or introduce `Docling` or `MinerU` as ground-truth extractors.
- Never write single tracked files larger than 95 MiB; shard outputs by year or hash prefix (`index/url_shards/<00..ff>.json`, `manifest/catalog/<YYYY>.jsonl`).
- Never embed API keys, Cloudflare account secrets, `.env` paths, or local user home-directory filesystem paths. Read optional tokens strictly from environment variables (`os.environ.get`).
- Keep `src/rbi_pipeline/git_committer.py` guards intact: never commit empty diffs, never force-push, and never modify `.github/workflows/` from automated runner commits.
