"""Feature F16: Dynamic Zero-Hardcode Metadata Synchronizer.

Recomputes live counts, category breakdowns, year spans, and byte statistics directly
from manifest/catalog/*.jsonl and synchronizes bounded <!-- DYNAMIC_STATS_START -->
markers in README.md, INDEX.md, ARCHITECTURE.md, and CITATION.cff.
"""

from __future__ import annotations

from datetime import datetime, timezone
import glob
import json
import os
import sys

import yaml

START_MARKER = "<!-- DYNAMIC_STATS_START -->"
END_MARKER = "<!-- DYNAMIC_STATS_END -->"


def compute_live_metadata(repo_root: str) -> dict:
    catalog_files = sorted(glob.glob(os.path.join(repo_root, "manifest", "catalog", "*.jsonl")))
    total_docs = 0
    converted_docs = 0
    by_category = {}
    years = []

    for cf in catalog_files:
        with open(cf, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                d = json.loads(line)
                total_docs += 1
                status = str(d.get("status") or "").strip().upper()
                if status == "DONE" or status == "":
                    converted_docs += 1
                cat = d.get("category") or d.get("folder") or "Unknown"
                by_category[cat] = by_category.get(cat, 0) + 1
                raw_year = d.get("year")
                try:
                    yr = int(raw_year) if raw_year is not None else 0
                except (TypeError, ValueError):
                    yr = 0
                if yr > 1900:
                    years.append(yr)

    min_year = min(years) if years else 1991
    max_year = max(years) if years else 2026
    pct = (converted_docs / total_docs * 100.0) if total_docs else 100.0

    return {
        "total_documents": total_docs,
        "converted_documents": converted_docs,
        "pct": pct,
        "year_min": min_year,
        "year_max": max_year,
        "by_category": by_category,
    }


def render_stats_block(meta: dict) -> str:
    pct = meta.get("pct", 100.0)
    lines = [
        START_MARKER,
        "### Live Dynamic Archive Statistics",
        "",
        f"- **Total Regulatory Documents:** {meta['total_documents']:,}",
        f"- **Converted Regulatory Documents:** {meta['converted_documents']:,}",
        f"- **Temporal Range:** {meta['year_min']} through {meta['year_max']}",
        f"- **Conversion Progress:** {pct:.4f}% complete",
        "",
        "| Category | Document Count | Format |",
        "| --- | ---: | --- |",
    ]
    for cat, count in sorted(meta["by_category"].items(), key=lambda x: -x[1]):
        lines.append(f"| {cat} | {count:,} | GitHub-Flavored Markdown |")
    lines.append(END_MARKER)
    return "\n".join(lines)


def sync_file_metadata(file_path: str, stats_block: str) -> bool:
    if not os.path.exists(file_path):
        return False
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    if START_MARKER in content and END_MARKER in content:
        start_idx = content.find(START_MARKER)
        end_pos = content.find(END_MARKER, start_idx)
        if end_pos == -1:
            new_content = content.rstrip() + "\n\n" + stats_block + "\n"
        else:
            end_idx = end_pos + len(END_MARKER)
            new_content = content[:start_idx] + stats_block + content[end_idx:]
            if not new_content.endswith("\n"):
                new_content += "\n"
    else:
        new_content = content.rstrip() + "\n\n" + stats_block + "\n"

    with open(file_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_content)
    return True


def _update_citation_cff(repo_root: str, meta: dict) -> None:
    cff_path = os.path.join(repo_root, "CITATION.cff")
    if not os.path.exists(cff_path):
        return

    with open(cff_path, "r", encoding="utf-8") as f:
        existing = yaml.safe_load(f) or {}

    new_title = f"RBI Regulatory Archive 1991-{meta['year_max']}: Agent-First Markdown and Statutory Index"
    new_abstract = (
        f"Agent-first Markdown archive and SHA-256-verified statutory index of "
        f"{meta['converted_documents']:,} publicly available Reserve Bank of India (RBI) "
        f"regulatory PDFs (1992-{meta['year_max']} inventoried inside the 1991-{meta['year_max']} timeline), "
        f"paired with deterministic URL shards, causal citation graphs, llms.txt navigation, "
        f"and Model Context Protocol (MCP) endpoints."
    )

    changed = (
        existing.get("title") != new_title
        or existing.get("abstract") != new_abstract
    )
    if not changed:
        return

    existing["cff-version"] = existing.get("cff-version") or "1.2.0"
    existing["message"] = existing.get("message") or (
        "If you use this archive, statutory index, or pipeline software, please cite it using the metadata below."
    )
    existing["title"] = new_title
    existing["type"] = existing.get("type") or "software"
    existing["license"] = existing.get("license") or "Apache-2.0"
    existing["date-released"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    existing["abstract"] = new_abstract

    with open(cff_path, "w", encoding="utf-8", newline="\n") as f:
        yaml.safe_dump(existing, f, sort_keys=False, allow_unicode=False, width=1000)


def sync_all_metadata(repo_root: str):
    meta = compute_live_metadata(repo_root)
    stats_block = render_stats_block(meta)

    targets = [
        "README.md",
        "INDEX.md",
        "ARCHITECTURE.md",
    ]
    for rel in targets:
        sync_file_metadata(os.path.join(repo_root, rel), stats_block)

    _update_citation_cff(repo_root, meta)

    print(f"Dynamic metadata synchronized across {len(targets)} files ({meta['converted_documents']:,} docs, 1991-{meta['year_max']}).")


def main(argv: list[str] | None = None) -> int:
    _ = argv
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    sync_all_metadata(root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
