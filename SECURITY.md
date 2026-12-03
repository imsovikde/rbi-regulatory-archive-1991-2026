# Security policy

## Authorized scope and intended use

The automated crawl and indexing utilities in this repository (`src/rbi_pipeline/rbi_crawler.py`, `src/rbi_pipeline/hf_enumerator.py`, `scripts/hf_scheduled_sync.py`, and GitHub Actions sync workflows) exist solely to mirror, verify checksums for, and index publicly accessible regulatory releases issued by the Reserve Bank of India (`rbi.org.in`, `www.rbi.org.in`, and `rbidocs.rbi.org.in`) alongside the paired Hugging Face dataset (`imsovikde/rbi-regulatory-archive-1991-2026`).

Collection scripts restrict RBI fetches to explicit `rbi.org.in` host checks (`_is_allowed_rbi_host`), apply standard HTTP client headers with exponential backoff and jitter, and only write mirror backfills to the owner's Hugging Face dataset when `HF_TOKEN` is configured. This repository must not be used for high-rate scraping, denial of service, authentication bypass, or automated probing of `rbi.org.in` or `rbi-archive.pages.dev`.

## Supported versions

| Release or branch | Supported | Notes |
| :--- | :--- | :--- |
| `main` (`2026.x`) | Yes | Active pipeline, weekly sync, and index builds |
| Earlier snapshots | No | Upgrade to `main` or the latest quarterly tag |

## Reporting a vulnerability

Do not open a public GitHub Issue for security vulnerabilities, exposed credentials, workflow permission issues, or XSS and injection defects in generated outputs or the companion portal (`https://rbi-archive.pages.dev`). Automated commit signatures on `main` can be verified against key ID `E3A0ABB6FBEC5840` stored in [.github/allowed_gpg_signers](.github/allowed_gpg_signers).

1. Preferred channel: submit a confidential report using [GitHub Private Vulnerability Reporting](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/security/advisories/new).
2. Fallback channel: email maintainer Souvik Dey directly at `imsovikde@gmail.com`.

Include the affected file path, workflow, or endpoint, clear reproduction steps or proof of concept, and estimated impact (such as secret exposure, workflow tampering, or corrupted statutory hash verification).

## Response expectations

Confirmed vulnerability reports are acknowledged within 48 hours of receipt and triaged within 7 days. Patches and SHA-256 verification checks are released before public advisory publication.
