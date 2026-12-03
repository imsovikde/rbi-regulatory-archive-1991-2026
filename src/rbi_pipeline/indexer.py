"""Rebuild every agent-first index for the RBI Regulatory Archive.

Reads the conversion ledger (what has been converted) plus the full
inventory (what exists) and writes, deterministically:

- llms.txt and llms-full.txt (repository root)
- INDEX.md (repository root, master table of contents)
- index/agent_router/ (TRIAGE_GUIDE.md, active_master_directions_by_entity.md & .json,
  circular_ref_to_path.json, citation_and_consequence_graph.jsonl)
- index/url_shards/<00..ff>.json (256 compact shards for agent context safety)
- index/by_category/<Folder>.md (one per HF folder)
- index/by_year/<YYYY>.md and index/by_year/<YYYY>.json (1991-2026)
- data/<Folder>/<Year>/INDEX.md (per-directory local index for all 161 directories)
- index/url_to_path_map.json (any RBI or HF URL -> data/<path>.md)
- manifest/catalog/<YYYY>.jsonl (one JSON object per inventory row, one shard per year)
- README.md progress section (between markers, updated in place)
- PROGRESS.md (append-only batch log)

Determinism: every output is written from sorted inputs with sorted keys
and stable ordering, so repeated runs over unchanged inputs produce
identical bytes. No timestamps are embedded in rebuilt files.
"""

from __future__ import annotations

import csv
import json
import os
from collections import Counter, defaultdict
from urllib.parse import quote

__all__ = [
    "append_progress_log",
    "build_all",
    "encoded_md_link",
    "folder_of",
    "md_path_for",
    "progress_bar",
    "update_readme_progress",
]

PROGRESS_START = "<!-- PROGRESS-START -->"
PROGRESS_END = "<!-- PROGRESS-END -->"

HF_FOLDERS = [
    "Master-Directions",
    "Notifications",
    "Master-Circulars",
    "Draft-Notifications-Guidelines",
    "Circulars",
    "Press-Releases",
]

REPO_URL = "https://github.com/imsovikde/rbi-regulatory-archive-1991-2026"
HF_DATASET_URL = (
    "https://huggingface.co/datasets/"
    "imsovikde/rbi-regulatory-archive-1991-2026"
)


def md_path_for(file_path: str) -> str:
    """Map a PDF path like ``Press-Releases/2002/x.pdf`` to its .md path.

    Returns ``data/Press-Releases/2002/x.md``. The stem is never renamed.
    """
    stem = file_path[:-4] if file_path.lower().endswith(".pdf") else file_path
    return "data/" + stem + ".md"


def encoded_md_link(prefix: str, md_path: str) -> str:
    """Return a Markdown link URL with URL-encoded path segments."""
    segments = md_path.strip().split("/")
    encoded = "/".join(quote(seg, safe="") for seg in segments)
    return f"{prefix}{encoded}"


def progress_bar(pct: float, width: int = 40) -> str:
    """ASCII progress bar, e.g. ``[####------] 12.3400%``."""
    filled = int(round(width * max(0.0, min(100.0, pct)) / 100.0))
    return "[" + ("#" * filled) + ("-" * (width - filled)) + "]"


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _read_ledger_rows(ledger_path: str) -> dict:
    """Read ledger CSV rows into a dict keyed by file_path."""
    rows = {}
    if not ledger_path or not os.path.exists(ledger_path):
        return rows
    with open(ledger_path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row.get("file_path") or "").strip()
            if key:
                rows[key] = row
    return rows


def folder_of(row: dict) -> str:
    """Return the HF folder name for an inventory row."""
    from .hf_enumerator import CATEGORY_TO_FOLDER

    path = (row.get("file_path") or "").strip()
    if "/" in path:
        return path.split("/")[0]
    category = (row.get("category") or "").strip()
    return CATEGORY_TO_FOLDER.get(category, category)


def _counts(inventory_rows: list[dict], ledger_by_path: dict):
    """Per-folder and per-year (total, done) counts from inventory + ledger."""
    by_folder = Counter()
    by_folder_done = Counter()
    by_year = Counter()
    by_year_done = Counter()
    for row in inventory_rows:
        folder = folder_of(row)
        year = row.get("year") or 0
        by_folder[folder] += 1
        by_year[year] += 1
        status = (ledger_by_path.get(row["file_path"], {}).get("status") or "")
        if status == "DONE":
            by_folder_done[folder] += 1
            by_year_done[year] += 1
    return by_folder, by_folder_done, by_year, by_year_done


def _summary_block(total: int, done: int, by_folder: Counter, by_folder_done: Counter):
    """Shared Markdown progress summary used by README and INDEX."""
    pct = (done / total * 100.0) if total else 0.0
    lines = [
        "## Conversion progress",
        "",
        f"- **Total PDFs:** {total}",
        f"- **Converted to Markdown:** {done}",
        f"- **Remaining:** {total - done}",
        f"- **Progress:** {progress_bar(pct)} {pct:.4f}%",
        "",
        "| Category | Total | Converted | Progress |",
        "| --- | ---: | ---: | ---: |",
    ]
    for folder in HF_FOLDERS:
        total_f = by_folder.get(folder, 0)
        done_f = by_folder_done.get(folder, 0)
        pct_f = (done_f / total_f * 100.0) if total_f else 0.0
        lines.append(
            f"| {folder} | {total_f} | {done_f} | {pct_f:.4f}% |"
        )
    lines.append("")
    return "\n".join(lines), pct


def update_readme_progress(repo_root: str, total: int, done: int, by_folder: Counter, by_folder_done: Counter) -> str:
    """Replace the README.md section between the PROGRESS markers."""
    summary, _pct = _summary_block(total, done, by_folder, by_folder_done)
    section = f"{PROGRESS_START}\n{summary}{PROGRESS_END}\n"
    readme_path = os.path.join(repo_root, "README.md")
    if os.path.exists(readme_path):
        with open(readme_path, encoding="utf-8") as handle:
            text = handle.read()
        if PROGRESS_START in text and PROGRESS_END in text:
            before, rest = text.split(PROGRESS_START, 1)
            _middle, after = rest.split(PROGRESS_END, 1)
            text = before + section + "\n" + after.lstrip("\n")
            if not text.endswith("\n"):
                text += "\n"
        else:
            if text and not text.endswith("\n"):
                text += "\n"
            text += "\n" + section
    else:
        text = (
            "# RBI Regulatory Archive 1991-2026\n\n"
            "Agent-first Markdown conversion of every Reserve Bank of India "
            "regulatory PDF, 1991-2026. Source PDFs live on Hugging Face; "
            "this repository holds the converted Markdown and the indexes.\n\n"
            + section
        )

    # Dynamic count synchronization across entire README.md prose
    import re

    urls_path = os.path.join(repo_root, "manifest", "pdf_final_direct_urls.txt")
    direct_urls_count = None
    if os.path.exists(urls_path):
        with open(urls_path, encoding="utf-8") as uhandle:
            direct_urls_count = sum(1 for ln in uhandle if ln.strip())

    text = re.sub(
        r"-\s+\*\*[\d,]+\s+RBI\s+PDFs\*\*",
        f"- **{done:,} RBI PDFs**",
        text,
    )
    census_total = total + 3864
    text = re.sub(
        r"-\s+\*\*[\d,]+-entry\s+census\*\*:\s+[\d,]+\s+PDFs\s+plus\s+[\d,]+\s+BLOCKED\s+entries",
        f"- **{census_total:,}-entry census**: {total:,} PDFs plus 3,864 BLOCKED entries",
        text,
    )
    if direct_urls_count is not None:
        text = re.sub(
            r"(pdf_final_direct_urls\.txt\s+)[\d,]+(\s+direct\s+RBI\s+PDF\s+URLs)",
            rf"\g<1>{direct_urls_count:,}\2",
            text,
        )
    text = re.sub(
        r"(hf_\d+_inventory\.jsonl\s+)[\d,]+(-file\s+inventory)",
        rf"\g<1>{total:,}\2",
        text,
    )
    text = re.sub(
        r"Source\s+of\s+truth:\s+[\d,]+\s+untouched\s+RBI\s+PDFs",
        f"Source of truth: {total:,} untouched RBI PDFs",
        text,
    )
    text = re.sub(
        r"[\d,]+(\s+Untouched\s+PDFs)",
        rf"{total:,}\1",
        text,
    )
    text = re.sub(
        r"(complete\s+)[\d,]+(-document\s+Reserve\s+Bank)",
        rf"\g<1>{total:,}\2",
        text,
    )
    text = re.sub(
        r"(Query\s+the\s+)[\d,]+(-document\s+archive)",
        rf"\g<1>{total:,}\2",
        text,
    )
    text = re.sub(
        r"(across\s+all\s+)[\d,]+(\s+(?:RBI\s+)?documents)",
        rf"\g<1>{total:,}\2",
        text,
    )
    text = re.sub(
        r"(holds\s+)[\d,]+(\s+Markdown\s+documents)",
        rf"\g<1>{done:,}\2",
        text,
    )

    _write(readme_path, text)
    return readme_path


def append_progress_log(repo_root: str, line: str) -> str:
    """Append one line to PROGRESS.md (append-only batch log)."""
    path = os.path.join(repo_root, "PROGRESS.md")
    if not os.path.exists(path):
        _write(
            path,
            "# Conversion progress log\n\n"
            "One line per committed batch, newest at the end.\n\n",
        )
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(line.rstrip("\n") + "\n")
    return path


def _build_llms_txt(repo_root: str, total: int, done: int, by_folder: Counter, by_folder_done: Counter) -> None:
    _summary, pct = _summary_block(total, done, by_folder, by_folder_done)
    lines = [
        "# RBI Regulatory Archive 1991-2026",
        "",
        f"> Agent-first GitHub-Flavored Markdown archive and SHA-256-verified statutory index of {done:,} of {total:,} Reserve Bank of India (RBI) regulatory PDFs (1991-2026, {pct:.4f}% converted).",
        "",
        "Each PDF from the upstream Hugging Face dataset maps 1:1 to `data/<Category>/<Year>/<exact-stem>.md` with SHA-256 checksums in YAML frontmatter. For hosted and local query tooling, connect to `https://rbi-archive.pages.dev/mcp` or run `npx rbi-doc-mcp --local`.",
        "",
        "## Agent Navigation and Triage",
        "",
        "- [AI Agent Triage Guide](index/agent_router/TRIAGE_GUIDE.md): Statutory hierarchy across 5 regulatory tiers and lookup protocol in 3 or fewer tool calls.",
        "- [AEO Statutory Regulatory FAQ](index/agent_router/AEO_REGULATORY_FAQ.md): Standalone question-and-answer guidance on Master Directions, KYC, NBFCs, CICRA, UCBs, and FEMA.",
        "- [Active Master Directions by Entity (Markdown)](index/agent_router/active_master_directions_by_entity.md): Tier 1 controlling law grouped by Commercial Banks, NBFCs, UCBs, Payment Systems, and FEMA.",
        "- [Active Master Directions by Entity (JSON)](index/agent_router/active_master_directions_by_entity.json): Machine-readable Master Direction index grouped by entity class.",
        "- [Circular Reference Map](index/agent_router/circular_ref_to_path.json): Direct mapping from RBI circular reference numbers (`RBI/YYYY-YY/NNN`) to Markdown file paths.",
        "- [Causal Citation and Consequence Graph](index/agent_router/citation_and_consequence_graph.jsonl): Directed `AMENDS`, `REPEALS`, `CITES`, and `PENALIZES_UNDER` records.",
        "",
        "## Indexes and Machine Catalogs",
        "",
        "- [Master Table of Contents](INDEX.md): Category and per-year conversion counts with index links.",
        "- [Sample URL Lookup Shard (`00.json`)](index/url_shards/00.json): First of 256 shards (`00.json` to `ff.json`) keyed by `sha256(url.lower())[:2]` for O(1) lookup.",
        "- [URL Lookup Master Map](index/url_to_path_map.json): Combined map from RBI direct URLs and Hugging Face URLs to `data/` Markdown paths.",
        "- [SHA-256 Conversion Ledger](manifest/sha256_conversion_ledger.csv): Master verification ledger mapping every source PDF hash to its Markdown hash.",
        "- [Sample Yearly Catalog (`2026.jsonl`)](manifest/catalog/2026.jsonl): Yearly JSONL metadata shards (`manifest/catalog/<YYYY>.jsonl`, `1992` through `2026`).",
        "- [Schema.org Dataset JSON-LD](seo/schema_org_dataset.jsonld): Structured Dataset metadata for search and answer engines.",
        "",
        "## Regulatory Categories",
        "",
    ]
    for folder in HF_FOLDERS:
        lines.append(
            f"- [{folder}](index/by_category/{folder}.md): "
            f"{by_folder_done.get(folder, 0)}/{by_folder.get(folder, 0)} converted to Markdown."
        )
    lines += [
        "",
        "## Optional",
        "",
        "- [Full Directory Map](llms-full.txt): Complete list of agent routers, category indexes, per-category `llms-*.txt` maps, and yearly indexes (1991-2026).",
        "- [MCP Connection and Tool Guide](mcp-guide.md): Setup instructions for Claude, Cursor, VS Code, Windsurf, `https://rbi-archive.pages.dev/mcp`, and `npx rbi-doc-mcp --local`.",
        "- [Architecture Specification](ARCHITECTURE.md): 5-stage PDF-to-Markdown conversion pipeline, self-chaining workflow design, and failure recovery.",
        "- [Mathematical Kernel Architecture](docs/MATHEMATICAL_KERNEL_ARCHITECTURE.md): Formal specification of MPHF, Elias-Fano, Neumann DAG, Gear CDC, and BM25F kernels.",
        "- [Citation Metadata](CITATION.cff): Standard CFF 1.2.0 bibliographic record for software and dataset citation.",
        f"- [Upstream Hugging Face PDF Dataset]({HF_DATASET_URL}): Byte-identical source PDFs mirrored from Reserve Bank of India publications.",
        "",
    ]
    _write(os.path.join(repo_root, "llms.txt"), "\n".join(lines))


def _build_llms_full_txt(repo_root: str, by_year: Counter, by_year_done: Counter) -> None:
    lines = [
        "# RBI Regulatory Archive 1991-2026 (Full Directory)",
        "",
        "> Complete LLM navigation map listing every agent router, category index, per-category llms file, and yearly index from 1991 through 2026.",
        "",
        "## Agent Navigation and Triage",
        "",
        "- [AI Agent Triage Guide](index/agent_router/TRIAGE_GUIDE.md): 5-tier statutory hierarchy and 3-call retrieval protocol.",
        "- [AEO Statutory Regulatory FAQ](index/agent_router/AEO_REGULATORY_FAQ.md): Standalone regulatory Q&A with controlling Master Direction citations.",
        "- [Active Master Directions by Entity](index/agent_router/active_master_directions_by_entity.md): Controlling law organized by regulated entity.",
        "- [Circular Reference Map](index/agent_router/circular_ref_to_path.json): Official circular numbers mapped to Markdown paths.",
        "- [Causal Citation and Consequence Graph](index/agent_router/citation_and_consequence_graph.jsonl): Supersession, amendment, and penalty edges.",
        "- [Schema.org Dataset JSON-LD](seo/schema_org_dataset.jsonld): Dataset structured metadata.",
        "- [URL Lookup Master Map](index/url_to_path_map.json): Full direct-URL to Markdown path lookup table.",
        "- [Sample URL Lookup Shard (`00.json`)](index/url_shards/00.json): Example prefix shard from the 256-shard `index/url_shards/<00..ff>.json` directory.",
        "- [SHA-256 Conversion Ledger](manifest/sha256_conversion_ledger.csv): Master PDF and Markdown SHA-256 checksum ledger.",
        "- [Latest Yearly Catalog (`2026.jsonl`)](manifest/catalog/2026.jsonl): Example shard from `manifest/catalog/<YYYY>.jsonl` (`1992` through `2026`).",
        "",
        "## Category Indexes",
        "",
    ]
    for folder in HF_FOLDERS:
        cat_llms = f"llms-{folder.lower().replace('-', '_')}.txt"
        lines.append(
            f"- [{folder}](index/by_category/{folder}.md): All converted Markdown documents in `{folder}` "
            f"(category feed: [`{cat_llms}`]({cat_llms}))."
        )
    lines += ["", "## Yearly Indexes", ""]
    if os.path.exists(os.path.join(repo_root, "index", "by_year", "1991.md")) and 1991 not in by_year:
        lines.append("- [1991](index/by_year/1991.md): 0/0 inventoried PDFs (stub year index; JSON shards begin in 1992).")
    for year in sorted(by_year):
        lines.append(
            f"- [{year}](index/by_year/{year}.md): {by_year_done.get(year, 0)}/{by_year[year]} converted; JSON shard at `index/by_year/{year}.json`."
        )
    lines += [
        "",
        "## Optional",
        "",
        "- [README](README.md): Project overview, quickstart, workflows, and verification invariants.",
        "- [Architecture Specification](ARCHITECTURE.md): Conversion pipeline stages and index synchronization layout.",
        "- [Mathematical Kernel Architecture](docs/MATHEMATICAL_KERNEL_ARCHITECTURE.md): Formal specification of MPHF, Elias-Fano, and DAG kernels.",
        "- [MCP Connection Guide](mcp-guide.md): Remote HTTP (`https://rbi-archive.pages.dev/mcp`) and local stdio (`npx rbi-doc-mcp --local`) setup.",
        "- [Citation Metadata](CITATION.cff): Standard CFF 1.2.0 bibliographic citation metadata.",
        "- [Integrity Audit Report](AUDIT.md): Latest 12-gate verification status.",
        "",
    ]
    _write(os.path.join(repo_root, "llms-full.txt"), "\n".join(lines))


def _build_root_index(repo_root: str, total: int, done: int, by_folder: Counter, by_folder_done: Counter,
                      by_year: Counter, by_year_done: Counter) -> None:
    summary, _pct = _summary_block(total, done, by_folder, by_folder_done)
    existing_path = os.path.join(repo_root, "INDEX.md")
    preserved_dynamic = ""
    if os.path.exists(existing_path):
        with open(existing_path, encoding="utf-8") as ef:
            existing_text = ef.read()
        start_m = "<!-- DYNAMIC_STATS_START -->"
        end_m = "<!-- DYNAMIC_STATS_END -->"
        if start_m in existing_text and end_m in existing_text:
            s_i = existing_text.find(start_m)
            e_i = existing_text.find(end_m, s_i)
            if e_i != -1:
                preserved_dynamic = "\n" + existing_text[s_i:e_i + len(end_m)] + "\n"
    lines = [
        "# RBI Regulatory Archive 1991-2026 - Index",
        "",
        summary,
        "## Agent Navigation & Triage",
        "",
        "- [AI Agent Triage & Statutory Hierarchy Guide](index/agent_router/TRIAGE_GUIDE.md)",
        "- [Statutory Answer Engine & Direct Citation FAQ](index/agent_router/AEO_REGULATORY_FAQ.md)",
        "- [Active Master Directions by Regulated Entity](index/agent_router/active_master_directions_by_entity.md)",
        "- [Circular Reference Lookup](index/agent_router/circular_ref_to_path.json)",
        "- [Causal Citation & Consequence Graph](index/agent_router/citation_and_consequence_graph.jsonl)",
        "- [URL Lookup Shards (256 Shards)](index/url_shards/)",
        "- [Yearly Sharded Catalogs](manifest/catalog/)",
        "- [Schema.org Dataset JSON-LD](seo/schema_org_dataset.jsonld)",
        "- [XML Sitemap Index](seo/sitemap_index.xml)",
        "",
        "## Categories",
        "",
        "| Category | Index |",
        "| --- | --- |",
    ]
    for folder in HF_FOLDERS:
        lines.append(f"| {folder} | [index](index/by_category/{folder}.md) |")
    lines += ["", "## Years", "", "| Year | Total | Converted | Index |",
              "| ---: | ---: | ---: | --- |"]
    for year in sorted(by_year):
        lines.append(
            f"| {year} | {by_year[year]} | {by_year_done.get(year, 0)} | "
            f"[index](index/by_year/{year}.md) |"
        )
    lines.append("")
    content = "\n".join(lines) + preserved_dynamic
    _write(existing_path, content)


def _build_category_indexes(repo_root: str, inventory_rows: list[dict], ledger_by_path: dict) -> None:
    from .hf_enumerator import hf_resolve_url

    by_folder_rows = defaultdict(list)
    for row in inventory_rows:
        by_folder_rows[folder_of(row)].append(row)
    for folder in HF_FOLDERS:
        rows = sorted(
            by_folder_rows.get(folder, []),
            key=lambda r: (r["year"], r["file_name"]),
        )
        done = sum(
            1
            for r in rows
            if (ledger_by_path.get(r["file_path"], {}).get("status") or "")
            == "DONE"
        )
        lines = [
            f"# {folder}",
            "",
            f"Total: {len(rows)}. Converted: {done}.",
            "",
            "Converted documents link to their Markdown file under "
            "data/. Pending documents link to the source PDF on Hugging "
            "Face.",
            "",
            "| Year | Headline | Document | Status |",
            "| ---: | --- | --- | --- |",
        ]
        for row in rows:
            md_path = md_path_for(row["file_path"])
            status = (
                ledger_by_path.get(row["file_path"], {}).get("status") or ""
            )
            if status == "DONE":
                link = f"[Markdown]({encoded_md_link('../../', md_path)})"
                status_text = "DONE"
            else:
                link = f"[PDF]({hf_resolve_url(row['file_path'])})"
                status_text = "PENDING"
            headline = (row.get("headline") or "").replace("|", "\\|")
            lines.append(
                f"| {row['year']} | {headline} | {link} | {status_text} |"
            )
        lines.append("")
        _write(
            os.path.join(repo_root, "index", "by_category", folder + ".md"),
            "\n".join(lines),
        )


def _build_year_indexes(repo_root: str, inventory_rows: list[dict], ledger_by_path: dict) -> None:
    from .hf_enumerator import hf_resolve_url

    by_year_rows = defaultdict(list)
    for row in inventory_rows:
        by_year_rows[row.get("year") or 0].append(row)
    for year in sorted(by_year_rows):
        rows = sorted(
            by_year_rows[year], key=lambda r: (folder_of(r), r["file_name"])
        )
        lines = [
            f"# RBI Regulatory Archive - {year}",
            "",
            f"Total: {len(rows)} documents.",
            "",
            "| Category | Headline | Document | Status |",
            "| --- | --- | --- | --- |",
        ]
        json_docs = []
        for row in rows:
            status = (
                ledger_by_path.get(row["file_path"], {}).get("status") or ""
            )
            is_done = status == "DONE"
            md_path = md_path_for(row["file_path"])
            if is_done:
                link = f"[Markdown]({encoded_md_link('../../', md_path)})"
                status_text = "DONE"
            else:
                link = f"[PDF]({hf_resolve_url(row['file_path'])})"
                status_text = "PENDING"
            headline = (row.get("headline") or "").replace("|", "\\|")
            lines.append(
                f"| {folder_of(row)} | {headline} | {link} | "
                f"{status_text} |"
            )
            json_docs.append({
                "category": row.get("category") or "",
                "folder": folder_of(row),
                "year": year,
                "listing_date": row.get("listing_date") or "",
                "headline": row.get("headline") or "",
                "document_id": row.get("document_id") or "",
                "listing_url": row.get("listing_url") or "",
                "pdf_url": row.get("pdf_url") or "",
                "file_path": row["file_path"],
                "md_path": md_path if is_done else None,
                "pdf_sha256": row.get("sha256") or "",
                "status": status if status else "PENDING",
            })
        lines.append("")
        _write(
            os.path.join(repo_root, "index", "by_year", f"{year}.md"),
            "\n".join(lines),
        )
        _write(
            os.path.join(repo_root, "index", "by_year", f"{year}.json"),
            json.dumps(
                {"year": year, "total": len(rows), "documents": json_docs},
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
            )
            + "\n",
        )


def _build_directory_indexes(repo_root: str, inventory_rows: list[dict], ledger_by_path: dict) -> None:
    """Write data/<Folder>/<Year>/INDEX.md for every directory in the archive."""
    from .hf_enumerator import hf_resolve_url

    by_dir = defaultdict(list)
    for row in inventory_rows:
        folder = folder_of(row)
        year = str(row.get("year") or 0)
        by_dir[(folder, year)].append(row)

    for (folder, year), rows in sorted(by_dir.items()):
        dir_path = os.path.join(repo_root, "data", folder, year)
        if not os.path.exists(dir_path):
            continue

        rows.sort(key=lambda r: r.get("file_name", ""))
        done = sum(
            1
            for r in rows
            if (ledger_by_path.get(r["file_path"], {}).get("status") or "") == "DONE"
        )
        total = len(rows)
        pct = (done / total * 100.0) if total else 0.0

        lines = [
            f"# {folder}  -  {year}",
            "",
            f"- **Folder:** `{folder}`",
            f"- **Year:** `{year}`",
            f"- **Total Documents:** {total}",
            f"- **Converted to Markdown:** {done} ({pct:.4f}%)",
            f"- **Navigation:** [Root Index](../../../INDEX.md) | [Category Index](../../../index/by_category/{folder}.md) | [Year Index](../../../index/by_year/{year}.md)",
            "",
            "| Filename | Markdown | Source PDF | Status |",
            "| --- | --- | --- | --- |",
        ]

        for row in rows:
            stem = row["file_name"][:-4] if row["file_name"].lower().endswith(".pdf") else row["file_name"]
            md_name = f"{stem}.md"
            status = ledger_by_path.get(row["file_path"], {}).get("status") or ""
            is_done = status == "DONE"
            quoted_md_name = quote(md_name, safe="")
            link = f"[Markdown](./{quoted_md_name})" if is_done else "-"
            status_text = "DONE" if is_done else "PENDING"
            pdf_link = f"[Source PDF]({hf_resolve_url(row['file_path'])})"
            safe_stem = stem.replace("|", "\\|")
            lines.append(f"| {safe_stem} | {link} | {pdf_link} | {status_text} |")

        lines.append("")
        _write(os.path.join(dir_path, "INDEX.md"), "\n".join(lines))


def _build_url_map(repo_root: str, inventory_rows: list[dict]) -> dict:
    from .hf_enumerator import hf_resolve_url

    mapping = {}
    for row in inventory_rows:
        md_path = md_path_for(row["file_path"])
        pdf_url = (row.get("pdf_url") or "").strip()
        if pdf_url:
            mapping[pdf_url] = md_path
        mapping[hf_resolve_url(row["file_path"])] = md_path
    _write(
        os.path.join(repo_root, "index", "url_to_path_map.json"),
        json.dumps(mapping, indent=2, sort_keys=True, ensure_ascii=False)
        + "\n",
    )
    return mapping


def _build_url_shards(repo_root: str, url_map: dict) -> None:
    """Write 256 compact shards to index/url_shards/<00..ff>.json."""
    import hashlib

    shards = {f"{i:02x}": {} for i in range(256)}
    for url, md_path in url_map.items():
        key = hashlib.sha256(url.strip().lower().encode("utf-8")).hexdigest()[:2]
        shards[key][url] = md_path

    shard_dir = os.path.join(repo_root, "index", "url_shards")
    os.makedirs(shard_dir, exist_ok=True)
    for shard_key in sorted(shards.keys()):
        shard_path = os.path.join(shard_dir, f"{shard_key}.json")
        _write(
            shard_path,
            json.dumps(shards[shard_key], indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        )


def _build_master_catalog(repo_root: str, inventory_rows: list[dict], ledger_by_path: dict) -> None:
    """Write the machine-readable catalog, sharded one file per year."""
    from .hf_enumerator import hf_resolve_url

    by_year_rows = defaultdict(list)
    for row in inventory_rows:
        try:
            year = int(row.get("year") or 0)
        except (TypeError, ValueError):
            year = 0
        by_year_rows[year].append(row)
    catalog_dir = os.path.join(repo_root, "manifest", "catalog")
    os.makedirs(catalog_dir, exist_ok=True)
    for year in sorted(by_year_rows):
        path = os.path.join(catalog_dir, f"{year:04d}.jsonl")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            for row in by_year_rows[year]:
                ledger = ledger_by_path.get(row["file_path"], {})
                status = ledger.get("status") or ""
                record = {
                    "category": row.get("category") or "",
                    "folder": folder_of(row),
                    "year": row.get("year") or 0,
                    "listing_date": row.get("listing_date") or "",
                    "headline": row.get("headline") or "",
                    "document_id": row.get("document_id") or "",
                    "listing_url": row.get("listing_url") or "",
                    "pdf_url": row.get("pdf_url") or "",
                    "hf_url": hf_resolve_url(row["file_path"]),
                    "file_path": row["file_path"],
                    "md_path": md_path_for(row["file_path"]),
                    "pdf_sha256": row.get("sha256") or "",
                    "md_sha256": ledger.get("md_sha256") or None,
                    "status": status if status else "PENDING",
                    "engine": ledger.get("engine") or None,
                    "total_pages": ledger.get("total_pages") or None,
                    "native_pages": ledger.get("native_pages") or None,
                    "ocr_pages": ledger.get("ocr_pages") or None,
                    "converted_at_utc": ledger.get("converted_at_utc") or None,
                }
                handle.write(
                    json.dumps(record, sort_keys=True, ensure_ascii=False)
                    + "\n"
                )


def build_all(repo_root: str, ledger_rows: list[dict], inventory_rows: list[dict]) -> dict:
    """Rebuild every index from ledger rows and inventory rows.

    Returns a dict of counts: total, done, remaining, pct.
    """
    ledger_by_path = {}
    for row in ledger_rows:
        key = (row.get("file_path") or "").strip()
        if key:
            ledger_by_path[key] = row
    total = len(inventory_rows)
    done = sum(
        1
        for row in inventory_rows
        if (ledger_by_path.get(row["file_path"], {}).get("status") or "")
        == "DONE"
    )
    by_folder, by_folder_done, by_year, by_year_done = _counts(
        inventory_rows, ledger_by_path
    )
    _build_llms_txt(repo_root, total, done, by_folder, by_folder_done)
    _build_llms_full_txt(repo_root, by_year, by_year_done)
    _build_root_index(
        repo_root, total, done, by_folder, by_folder_done,
        by_year, by_year_done,
    )
    _build_category_indexes(repo_root, inventory_rows, ledger_by_path)
    _build_year_indexes(repo_root, inventory_rows, ledger_by_path)
    _build_directory_indexes(repo_root, inventory_rows, ledger_by_path)
    url_map = _build_url_map(repo_root, inventory_rows)
    _build_url_shards(repo_root, url_map)
    _build_master_catalog(repo_root, inventory_rows, ledger_by_path)

    # Agent router layer
    from .statutory_indexer import build_agent_router
    build_agent_router(repo_root, inventory_rows, ledger_rows)

    # SEO & AEO metadata generation (never mutates live GitHub repo settings during offline/PR runs)
    from .dynamic_meta import build_schema_org_jsonld, build_sitemap_index
    build_schema_org_jsonld(repo_root)
    build_sitemap_index(repo_root)

    update_readme_progress(repo_root, total, done, by_folder, by_folder_done)
    return {
        "total": total,
        "done": done,
        "remaining": total - done,
        "pct": (done / total * 100.0) if total else 0.0,
    }
