# Contributing to RBI Regulatory Archive 1991-2026

Contributions to the Python conversion pipeline (`src/rbi_pipeline/`), index builders (`scripts/`), mathematical kernels (`src/rbi_pipeline/math_kernel/`), tests (`tests/`), and documentation are welcome.

## Ground rules

- Preserve source parity: never manually edit or fabricate regulatory files under `data/`. Every Markdown file under `data/` must match its upstream Reserve Bank of India (RBI) PDF (`manifest/sha256_conversion_ledger.csv`) with intact `pdf_sha256` and `md_sha256` verification.
- Sign every commit: commits merged into `main` require verified GPG or SSH signatures (`required_signatures` is active on `main`).
- Pass the prose linter: documentation and index prose must pass `python -m src.rbi_pipeline.human_style_linter` (no em dashes, no en dashes, no spaced double hyphens, no "not X, but Y" contrasts, and no promotional filler).
- Keep files below 95 MiB: shard large catalogs and indexes by year or hash prefix so every tracked file remains strictly under GitHub's 100 MB push limit.
- Keep secrets and local paths out of git: never commit `.env` files, tokens, private keys, or local machine filesystem paths.

## Local setup

Requires Python 3.11 or newer and Git.

```bash
git clone https://github.com/imsovikde/rbi-regulatory-archive-1991-2026.git
cd rbi-regulatory-archive-1991-2026
pip install zstandard pyyaml
```

Optional packages for running full PDF conversion and OCR locally (matching `src/rbi_pipeline/converter.py` and `src/rbi_pipeline/verifier.py`):

```bash
pip install firecrawl-anydoc pymupdf huggingface_hub httpx tenacity tqdm rapidocr-onnxruntime onnxruntime sympy
```

## Verification commands

Run every check before opening a pull request:

```bash
# 1. Unit tests for crawler, dedup, math kernel, and AEO FAQ links
python -m unittest discover -s tests -v

# 2. Human style and prose lint
python -m src.rbi_pipeline.human_style_linter

# 3. Zero-404 relative link check across README, INDEX, and index/**/*.md
python scripts/verify_links.py

# 4. Full 12-gate archive parity audit in read-only PR preview mode
python scripts/audit_parity.py --pr-mode --no-write-audit
```

## Finding Issues and Submitting Pull Requests

1. Browse open [good first issue](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/labels/good%20first%20issue) and [help wanted](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/labels/help%20wanted) tickets or propose an idea in [GitHub Discussions](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/discussions).
2. Fork the repository and create a branch from `main` (for example `feat/your-change` or `fix/your-fix`).
3. Run the verification suite above and confirm all checks pass.
4. Commit your changes with a verified signature (`git commit -S`) and open a Pull Request using the PR template.
