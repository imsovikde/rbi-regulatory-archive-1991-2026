# RBI Regulatory Archive 1991-2026

RBI Regulatory Archive 1991-2026 is an agent-first GitHub-Flavored Markdown archive and SHA-256-verified statutory index of every publicly available Reserve Bank of India (RBI) regulatory PDF (1991-2026), built for AI agents, RAG pipelines, and legal compliance workflows.

[![Index Integrity](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/actions/workflows/verify_index_integrity.yml/badge.svg)](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/actions/workflows/verify_index_integrity.yml)
[![CodeQL](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/actions/workflows/codeql.yml/badge.svg)](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/actions/workflows/codeql.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Latest Release](https://img.shields.io/github/v/release/imsovikde/rbi-regulatory-archive-1991-2026?include_prereleases&label=Release)](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/releases)
[![npm CLI Package](https://img.shields.io/npm/v/rbi-doc-mcp.svg?label=npx%20rbi-doc-mcp%20--local)](https://www.npmjs.com/package/rbi-doc-mcp)
[![Sponsor](https://img.shields.io/badge/Sponsor-%40imsovikde-ea4aaa.svg?logo=github)](https://github.com/sponsors/imsovikde)

[Quickstart](#how-do-i-install-and-run-the-archive-or-mcp-server) | [Docs (llms.txt)](llms.txt) | [Wiki](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/wiki) | [MCP Guide](mcp-guide.md) | [Discussions](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/discussions) | [Releases](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/releases) | [Sponsor](https://github.com/sponsors/imsovikde) | [Security](SECURITY.md)

> **Authorized Scope and Intended Use:** This repository mirrors and indexes publicly accessible regulatory publications issued by the Reserve Bank of India (`rbi.org.in` and `rbidocs.rbi.org.in`) alongside the upstream Hugging Face dataset (`imsovikde/rbi-regulatory-archive-1991-2026`). Automated crawl scripts enforce strict host allowlists, backoff with jitter, and read-only public endpoint access. This project is independent and is not affiliated with or endorsed by the Reserve Bank of India.

```mermaid
flowchart LR
  RBI["RBI Official Portal\n(rbi.org.in / rbidocs)"] --> Sync["Weekly Crawler & HF Sync\n(rbi_crawler.py)"]
  HF["Hugging Face Dataset\n(88,368 Untouched PDFs)"] --> Sync
  Sync --> Conv["5-Stage Hybrid Converter\n(AnyDoc + RapidOCR / Tesseract)"]
  Conv --> Data["data/<Category>/<Year>/*.md\n(1:1 Parity + YAML SHA-256)"]
  Data --> Idx["llms.txt, URL Shards,\nCitation DAG & FTS5 Bundle"]
  Idx --> MCP["Remote MCP (rbi-archive.pages.dev/mcp)\n& Local CLI (npx rbi-doc-mcp --local)"]
```

## What does the RBI Regulatory Archive do?

The RBI Regulatory Archive converts every publicly downloadable Reserve Bank of India regulatory document from 1991 through 2026 into structured GitHub-Flavored Markdown with deterministic indexes and cryptographic hash verification. Each Markdown file retains 1:1 path parity with the byte-identical upstream PDF on [Hugging Face](https://huggingface.co/datasets/imsovikde/rbi-regulatory-archive-1991-2026) and records both `pdf_sha256` and `md_sha256` inside its YAML frontmatter. AI assistants and compliance teams can resolve any circular by official reference number, URL hash shard, regulated entity, or causal citation graph without downloading thousands of PDFs.

- **88,368 RBI PDFs** (1992-2026 inventoried; the archive spans 1991-2026 and 1991 has no inventoried PDFs) converted to Markdown, one `.md` file per PDF, at `data/<Category>/<Year>/<exact PDF stem>.md`, in the exact same folder and year hierarchy as the Hugging Face dataset. File stems are never renamed or truncated.
- **92,232-entry census**: 88,368 PDFs plus 3,864 BLOCKED entries excluded during portal URL discovery (non-PDF HTML pages or empty links; `manifest/catalog/<YYYY>.jsonl` catalogs only the 88,368 converted documents without fabricating blocked stubs).
- Agent-first indexing: [llms.txt](llms.txt), [llms-full.txt](llms-full.txt), [INDEX.md](INDEX.md), per-year and per-category indexes, `index/url_shards/<00..ff>.json`, and [index/url_to_path_map.json](index/url_to_path_map.json) for O(1) lookup from any RBI or Hugging Face URL to its Markdown file.
- Verified provenance: automated pipeline commits on `main` are authored by Souvik Dey (`imsovikde@gmail.com`) and GPG-signed, while merged pull requests pass repository Ruleset signature checks.

<!-- PROGRESS-START -->
## Conversion progress

- **Total PDFs:** 88368
- **Converted to Markdown:** 88368
- **Remaining:** 0
- **Progress:** [########################################] 100.0000%

| Category | Total | Converted | Progress |
| --- | ---: | ---: | ---: |
| Master-Directions | 401 | 401 | 100.0000% |
| Notifications | 10541 | 10541 | 100.0000% |
| Master-Circulars | 1013 | 1013 | 100.0000% |
| Draft-Notifications-Guidelines | 547 | 547 | 100.0000% |
| Circulars | 11690 | 11690 | 100.0000% |
| Press-Releases | 64176 | 64176 | 100.0000% |
<!-- PROGRESS-END -->

## How does this archive compare to raw RBI PDF scraping?

Direct queries against RBI index pages require scraping legacy `.aspx` tables, parsing mixed born-digital and scanned PDFs, and manually tracing whether a 2016 Master Direction superseded an earlier circular. This archive pre-computes verified Markdown text, hash ledgers, causal edges, and sharded indexes once a week so agents and compliance pipelines read clean text directly.

| Capability | Raw RBI Portal | Raw PDF Mirror (Hugging Face) | This Markdown & Index Repo | Hosted / Local MCP (`rbi-doc-mcp`) |
| --- | --- | --- | --- | --- |
| Format | HTML + raw PDFs | Raw PDFs only | GitHub-Flavored Markdown + YAML | JSON-RPC 2.0 / `stdio` / Web UI |
| Cryptographic hash ledger | None | PDF SHA-256 manifest | `pdf_sha256` + `md_sha256` per file | Verified SHA-256 citation output |
| Circular ref & URL O(1) lookup | Manual web search | Path browse only | `circular_ref_to_path.json` + 256 URL shards | `resolve_rbi_doc` tool & `--resolve` CLI |
| Supersession & validity DAG | Manual reading | None | `citation_and_consequence_graph.jsonl` | `verify_circular_validity` & `trace_statutory_consequences` |
| LLM discovery | None | Dataset card | `llms.txt`, `llms-full.txt`, [AEO_REGULATORY_FAQ.md](index/agent_router/AEO_REGULATORY_FAQ.md) | 8 MCP tools including `rbi_doc_execute_code` |

## How do I install and run the archive or MCP server?

You can query all 88,368 documents using the hosted Streamable HTTP MCP server (`https://rbi-archive.pages.dev/mcp`) or the standalone npm CLI (`npx rbi-doc-mcp --local`). Clone this repository when you need offline Markdown access or want to run the Python conversion, indexing, link verification, and parity audit scripts locally.

```bash
# Option A: Connect Claude Code to the hosted Streamable HTTP MCP endpoint
claude mcp add --transport http rbi-archive https://rbi-archive.pages.dev/mcp

# Option B: Run the local stdio MCP server or CLI without rate limits (Node.js >= 18)
npx rbi-doc-mcp --local
npx rbi-doc-mcp --search "Know Your Customer Master Direction"
npx rbi-doc-mcp --resolve "RBI/2017-18/15"
npx rbi-doc-mcp --validity "rbi_081878" 2026-01-01
```

Ready-to-use companion Gists provide standalone helpers outside a full repository clone: [Python URL-shard and circular-reference lookup helper (`rbi_archive_lookup.py`)](https://gist.github.com/imsovikde/02ddfa13fc1e20d2701d909b35893398) and [MCP client JSON configs for Claude Desktop, Cursor, VS Code, and Windsurf (`rbi_mcp_clients.json`)](https://gist.github.com/imsovikde/941086d5423be658a98407aa6a526732).

For Python development and local verification on this repository (Python 3.11 or newer):

```bash
git clone https://github.com/imsovikde/rbi-regulatory-archive-1991-2026.git
cd rbi-regulatory-archive-1991-2026
pip install zstandard pyyaml
python -m unittest discover -s tests -v
python -m src.rbi_pipeline.human_style_linter
python scripts/verify_links.py
python scripts/audit_parity.py --pr-mode --no-write-audit
```

## How do AI agents resolve any RBI circular in 3 or fewer calls?

Autonomous agents follow the static routing files in `index/agent_router/` and `index/url_shards/` so context windows stay small and file paths stay deterministic. Every Markdown target under `data/<Category>/<Year>/<stem>.md` carries `doc_id`, `title`, `pdf_sha256`, `md_sha256`, `total_pages`, `native_pages`, `ocr_pages`, `conversion_engine`, and `verification_status` in YAML frontmatter.

1. Read [llms.txt](llms.txt), [index/agent_router/TRIAGE_GUIDE.md](index/agent_router/TRIAGE_GUIDE.md), and [index/agent_router/AEO_REGULATORY_FAQ.md](index/agent_router/AEO_REGULATORY_FAQ.md) first to follow the 5-tier statutory hierarchy in 3 or fewer tool calls.
2. For controlling law by regulated entity (Commercial Banks, NBFCs, UCBs, Payment Systems, FEMA), read [index/agent_router/active_master_directions_by_entity.md](index/agent_router/active_master_directions_by_entity.md) or [index/agent_router/active_master_directions_by_entity.json](index/agent_router/active_master_directions_by_entity.json).
3. To look up a circular by official reference number (such as `RBI/2024-25/123`), query [index/agent_router/circular_ref_to_path.json](index/agent_router/circular_ref_to_path.json).
4. To trace supersessions, amendments, or statutory penalties, inspect [index/agent_router/citation_and_consequence_graph.jsonl](index/agent_router/citation_and_consequence_graph.jsonl).
5. To resolve an RBI or Hugging Face URL without loading large files, compute `sha256(url.lower())[:2]` and read `index/url_shards/<hex>.json` (or the combined [index/url_to_path_map.json](index/url_to_path_map.json)).
6. Use [INDEX.md](INDEX.md) for category and year counts, [llms-full.txt](llms-full.txt) for the full yearly directory, and [manifest/catalog/](manifest/catalog/) for per-year JSONL metadata shards.

## Repository layout

```text
README.md, PROGRESS.md, STATE.json, llms.txt, llms-full.txt, INDEX.md, ARCHITECTURE.md, CITATION.cff
manifest/
  pdf_final_direct_urls.txt      81,960 direct RBI PDF URLs (canonical endpoint list)
  hf_88236_inventory.jsonl       88,368-file inventory synced from Hugging Face
  sha256_conversion_ledger.csv   PDF SHA-256, MD SHA-256, engine, pages, status per file
  catalog/<YYYY>.jsonl           Machine-readable metadata catalog for agents, one shard per year
index/
  agent_router/                  Agent routing engine and statutory hierarchy
    TRIAGE_GUIDE.md              Statutory hierarchy and <= 3 tool call retrieval protocol
    active_master_directions_by_entity.md / .json Controlling Master Directions by entity
    circular_ref_to_path.json    Circular reference number -> .md file mapping
    citation_and_consequence_graph.jsonl Causal citations, amendments, supersessions and penalties
  url_shards/                    256 compact URL shards (00.json..ff.json) for agent context safety
  by_year/                       1991.md (stub), plus 1992-2026 Markdown and JSON year indexes
  by_category/                   One Markdown index per category (Master-Directions, Notifications, etc.)
  url_to_path_map.json           O(1) URL -> .md path master lookup
  url_collisions.json            RBI URLs that map to more than one document
data/                            Converted Markdown, with per-directory INDEX.md for all 161 folders
src/rbi_pipeline/                converter, crawler, indexer, statutory_indexer, runner, verifier, math_kernel
.github/                         workflows, CODEOWNERS, FUNDING.yml, release.yml, agents, instructions, templates
scripts/                         audit_parity.py, register_new_documents.py, hf_scheduled_sync.py, verify_links.py
tests/                           test_sync_pipeline.py unit suite
```

## Conversion stack

| Layer | Component | Canonical link | Role |
| --- | --- | --- | --- |
| Upstream archive | RBI Regulatory Archive (HF) | https://huggingface.co/datasets/imsovikde/rbi-regulatory-archive-1991-2026 | Source of truth: 88,368 untouched RBI PDFs |
| Stage 1: PDF repair | Ghostscript | https://github.com/ArtifexSoftware/ghostpdl | Repairs corrupted PDF streams to a temporary buffer before extraction |
| Stage 1-2: PDF engine | PyMuPDF | https://github.com/pymupdf/PyMuPDF | Page count inspection, fallback text extraction, and 300 DPI page rasterization |
| Stage 2: native PDF to Markdown | Firecrawl AnyDoc | https://github.com/firecrawl/anydoc | Primary structural converter per page (`ocr='reject'`); raises `NeedsOcrError` on scanned pages |
| Stage 3A: primary OCR | RapidOCR | https://github.com/RapidAI/RapidOCR | PP-OCRv5 ONNX text detection and recognition on `NEEDS_OCR` pages |
| Stage 3B: ONNX backend | ONNX Runtime | https://github.com/microsoft/onnxruntime | CPU execution backend for RapidOCR |
| Stage 3C: secondary OCR | Tesseract OCR | https://github.com/tesseract-ocr/tesseract | Fallback OCR engine on scanned pages and bilingual headers |
| Stage 3D: language data | Tesseract tessdata | https://github.com/tesseract-ocr/tessdata | Installed `eng` and `hin` language traineddata |
| Stage 4: math verification | SymPy | https://github.com/sympy/sympy | Optional formula parse verification inside `src/rbi_pipeline/verifier.py` |

Excluded parsers (never used as a truth source):

- Docling (https://github.com/docling-project/docling): excluded as a ground-truth text source because of layout-induced text mutation risks on statutory documents.
- MinerU (https://github.com/opendatalab/MinerU): excluded from truth parsing; the pipeline relies on `firecrawl/anydoc` plus RapidOCR and Tesseract.

## Verified commit identity and workflows

Every automated commit on `main` is authored by **Souvik Dey `<imsovikde@gmail.com>`** (`imsovikde`) and signed with RSA-4096 GPG key `E3A0ABB6FBEC5840` (fingerprint `6AD3CFAE64F0C29C79EB4094E3A0ABB6FBEC5840`, expires `2028-11-12`). `GH_PAT` holds repository Contents read/write scope only, so workflow files under `.github/workflows/` are maintained directly by the owner while `GITHUB_TOKEN` handles dispatch steps.

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| `00_bootstrap.yml` | Manual dispatch | Lands pipeline bootstrap files from Hugging Face and triggers pilot conversion |
| `01_continuous_conversion.yml` | Manual dispatch + 6h watchdog | Self-chaining batch conversion until `remaining_count == 0` |
| `02_weekly_rbi_hf_github_sync.yml` | Mondays 02:30 UTC + manual | Weekly RBI crawl, HF backfill, conversion, FTS5 build, and single signed commit |
| `02_hf_fallback_sync.yml` | Thursdays 02:30 UTC + manual | Secondary weekly fallback delegating to `02_weekly_rbi_hf_github_sync.yml` |
| `03_integrity_audit.yml` | Sundays 03:00 UTC + manual | Runs the 12-gate parity audit and updates `AUDIT.md` when changed |
| `verify_index_integrity.yml` | Push / PR to `main` + manual | Checks zero broken links, human style lint, and parity audit gates |
| `ci.yml` | Push / PR to `main` + manual | Runs Python unit tests, YAML/`CITATION.cff` validation, style lint, and hygiene checks |
| `codeql.yml` | Push / PR to `main` + weekly | Runs GitHub CodeQL static analysis across `actions` and `python` |
| `dependency-review.yml` | Pull requests to `main` | Checks PR dependency diffs against known vulnerabilities |
| `release.yml` / `quarterly_release.yml` | Tag push / Quarterly cron | Publishes signed Releases with `.github/release.yml` notes and `actions/attest@v4` provenance |
| `copilot-setup-steps.yml` | Manual / workflow file push | Deterministic Python environment setup for Copilot Cloud Agent |

## Web portal, Model Context Protocol (MCP) server, and local CLI

AI agents, code editors (Claude, Cursor, VS Code, Windsurf), legal research pipelines, and developer terminals can query the complete 88,368-document Reserve Bank of India regulatory corpus over the official Streamable HTTP MCP server, the interactive web portal, or the local `npx` CLI:

| Surface | Canonical Endpoint / Command | Description |
| :--- | :--- | :--- |
| Public Web Portal and Terminal | [https://rbi-archive.pages.dev](https://rbi-archive.pages.dev) | Browser BM25F search, statutory graph explorer, point-in-time validity checker, and court citation formatter |
| Official Streamable HTTP MCP | `https://rbi-archive.pages.dev/mcp` | Remote MCP 2025-06-18 endpoint exposing all 8 tools, Code Mode (`rbi_doc_execute_code`), and OAuth 2.1 + PKCE |
| Local Stdio MCP and CLI (`npm`) | `npx rbi-doc-mcp --local` | Offline-capable local `stdio` MCP server and terminal CLI using cached static BM25F shards and GitHub/HF mirrors |
| Account and Usage Dashboard | [https://rbi-archive.pages.dev/account](https://rbi-archive.pages.dev/account) | Usage analytics, active OAuth client sessions, and one-click revocation |
| Complete MCP Setup Guide | [mcp-guide.md](mcp-guide.md) | Configuration examples for Claude, Cursor, VS Code, Windsurf, access tiers, and all 8 tool schemas |

### Public MCP tool suite

Both the hosted Streamable HTTP server (`https://rbi-archive.pages.dev/mcp`) and the local CLI (`npx rbi-doc-mcp --local`) expose regulatory search, canonical lookup, validity checking, and judicial citation formatting. Registered accounts on the remote HTTP server also enable multi-tool sandboxed queries through `rbi_doc_execute_code`.

| Tool Name | Primary Regulatory Capability |
| :--- | :--- |
| `search_rbi_regulations` | Hybrid BM25F (`k1 = 1.2`, `b = 0.75`) and 128-dim semantic search across all 88,368 RBI documents (1991-2026) with category, year, and statute filters |
| `fetch_rbi_markdown` | Full-text retrieval of SHA-256-verified GitHub-Flavored Markdown for any RBI Master Direction, Circular, or Notification |
| `resolve_rbi_doc` | O(1) resolution of official RBI circular reference numbers (`RBI/2024-25/...`, `DOR.No...`, `DBOD.No...`), numeric IDs, or URLs into canonical metadata |
| `trace_statutory_consequences` | Causal DAG traversal of `SUPERSEDES`, `AMENDS`, `REPEALS`, and `CITES` edges, linked statutory penalties, and compliance turnaround times (TATs) |
| `verify_circular_validity` | Point-in-time legal validity verification (`ACTIVE`, `SUPERSEDED`, or `REPEALED`) on any `YYYY-MM-DD` calendar date |
| `format_court_citation` | Formal Indian judicial citation formatting with official RBI reference number, date, statutory authority, and SHA-256 digest |
| `rag_query_rbi_provisions` | Clause-level RAG over Content-Defined Chunked (CDC) statutory provisions with exact section provenance |
| `rbi_doc_execute_code` | Single-turn sandboxed JavaScript execution (`sdk.search`, `sdk.resolve`, `sdk.checkValidity`, `sdk.traceConsequences`, `sdk.cite`, `sdk.ragQuery`) |

Query the 88,368-document archive through `https://rbi-archive.pages.dev/mcp` (`30 req/min` anonymous, `120 req/min` free registered account) or `npx rbi-doc-mcp --local` with zero remote rate limits.

## Frequently asked questions

### Why are there zero PDFs listed for 1991?

The Reserve Bank of India digital archive inventory contains no downloadable PDFs dated 1991; the earliest inventoried documents start in 1992. An empty 1991 Markdown stub (`index/by_year/1991.md`) exists intentionally so year-range lookups starting at 1991 resolve cleanly, while per-year JSON shards cover `1992.json` through `2026.json`.

### How does the archive handle duplicate RBI PDF URLs?

Exactly 5,951 direct RBI PDF URLs appear under multiple regulatory categories, such as when the same PDF is cross-posted as both a Master Direction and a Notification. [index/url_to_path_map.json](index/url_to_path_map.json) maps each URL to its first sorted path, while [index/url_collisions.json](index/url_collisions.json) preserves every colliding path.

### How can I verify that a Markdown document matches the original RBI PDF?

Each file under `data/` stores `pdf_sha256`, `md_sha256`, `source_rbi_url`, and `source_hf_url` in its YAML frontmatter, matching the master ledger in [manifest/sha256_conversion_ledger.csv](manifest/sha256_conversion_ledger.csv). Computing SHA-256 on the Markdown body (normalized to LF line endings after the closing frontmatter delimiter) reproduces `md_sha256`, and running `python scripts/audit_parity.py --pr-mode --no-write-audit` verifies parity across all 12 audit gates.

### How often are new RBI circulars added?

Workflows `02_weekly_rbi_hf_github_sync.yml` (Mondays 02:30 UTC) and `02_hf_fallback_sync.yml` (Thursdays 02:30 UTC) crawl live RBI endpoints and check Hugging Face for newly published PDFs. Any fresh PDF is converted to verified Markdown, indexed across `llms.txt`, URL shards, catalog shards, and the SQLite FTS5 archive, and committed in one GPG-signed snapshot. When no new PDFs appear, the downstream index and database rebuild step exits early without touching files.

## Known limits

| Constraint | Current Behavior | Mitigation |
| :--- | :--- | :--- |
| Repository size | A full git clone holds 88,368 Markdown documents, sharded catalogs, and precompiled binary indexes | Use sparse checkout, `llms.txt` + `index/url_shards/`, or `npx rbi-doc-mcp --local` on constrained disks |
| GitHub 100 MB file limit | Large flat JSON/JSONL files exceed GitHub push thresholds | Catalogs (`manifest/catalog/<YYYY>.jsonl`) and URL maps (`index/url_shards/<00..ff>.json`) remain sharded below 95 MiB |
| Runner time limit | Continuous conversion jobs cap at 290 minutes (4h 50m) inside GitHub's 6-hour limit | `01_continuous_conversion.yml` checks `STATE.json` and self-chains cleanly if pending work reappears |
| Hugging Face backfill secret | If `HF_TOKEN` is unset on a runner, Hugging Face backfill logs a warning and skips | GitHub Markdown conversion continues directly from RBI PDFs |

## Contributing, sponsorship, security, and license

| Area | Guide or Endpoint |
| :--- | :--- |
| Contributing | Read [CONTRIBUTING.md](CONTRIBUTING.md) and browse [good first issue](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/labels/good%20first%20issue) or [help wanted](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/labels/help%20wanted) issues |
| Community and support | Ask usage questions in [GitHub Discussions](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/discussions) or read [SUPPORT.md](SUPPORT.md) |
| Sponsor | Support maintenance and open legal tooling via [GitHub Sponsors](https://github.com/sponsors/imsovikde) |
| Security | Report vulnerabilities privately through [GitHub Security Advisories](https://github.com/imsovikde/rbi-regulatory-archive-1991-2026/security/advisories/new) or follow [SECURITY.md](SECURITY.md) |
| License and attribution | Pipeline source code, mathematical kernels, scripts, and generated index schemas are licensed under [Apache-2.0](LICENSE) (see [NOTICE](NOTICE)); regulatory texts under `data/` are public publications of the Reserve Bank of India over which no copyright is claimed |

<!-- DYNAMIC_STATS_START -->
### Live Dynamic Archive Statistics

- **Total Regulatory Documents:** 88,368
- **Converted Regulatory Documents:** 88,368
- **Temporal Range:** 1992 through 2026
- **Conversion Progress:** 100.0000% complete

| Category | Document Count | Format |
| --- | ---: | --- |
| Press-Releases | 64,176 | GitHub-Flavored Markdown |
| Circulars | 11,690 | GitHub-Flavored Markdown |
| Notifications | 10,541 | GitHub-Flavored Markdown |
| Master-Circulars | 1,013 | GitHub-Flavored Markdown |
| Draft-Notifications-Guidelines | 547 | GitHub-Flavored Markdown |
| Master-Directions | 401 | GitHub-Flavored Markdown |
<!-- DYNAMIC_STATS_END -->
