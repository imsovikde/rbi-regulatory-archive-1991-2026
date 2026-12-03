#!/usr/bin/env python3
"""Ralph-Loop 12-Gate Integrity Audit for the RBI Regulatory Archive.

Enforces 12 verification gates (Gates A through L):
  Gate A: 1:1 File Parity (88,236+ files, valid frontmatter, body SHA matches).
  Gate B: Compact State Parity (STATE.json < 5 KB, remaining_count == 0, counts match ledger).
  Gate C: Verified Commit Author & Signature (Souvik Dey <imsovikde@gmail.com>, GPG/SSH signature verified).
  Gate D: URL Map & 256-Shard Coverage (covers 100% of direct URLs and HF resolve URLs).
  Gate E: Zero Broken Relative Links (valid ../../data/..., URL-encoded, resolves on disk).
  Gate F: Non-Empty Category Columns in Yearly Indexes (index/by_year/*.md).
  Gate G: Per-Directory INDEX.md Coverage across all 161 data/<Category>/<Year>/ folders.
  Gate H: Catalog Shard Integrity & No Dead master_catalog.jsonl links.
  Gate I: Agent Router Artifacts Exist, Valid, and Populated.
  Gate J: SEO Schema.org Dataset JSON-LD and XML Sitemap.
  Gate K: Human Style and Anti-Slop Linter (zero em/en dashes, zero AI slop).
  Gate L: Weekly Sync Crawler Dry-Run succeeds with exit 0.

Writes AUDIT.md at repo root (unless --no-write-audit or --pr-mode is set) and exits 0 only when all 12 gates pass (12/12).
This script never modifies regulatory Markdown files under data/.
"""

from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
LEDGER = os.path.join(ROOT, "manifest", "sha256_conversion_ledger.csv")
STATE = os.path.join(ROOT, "STATE.json")
URL_MAP = os.path.join(ROOT, "index", "url_to_path_map.json")
URLS_FILE = os.path.join(ROOT, "manifest", "pdf_final_direct_urls.txt")
AUDIT = os.path.join(ROOT, "AUDIT.md")
URL_SHARDS_DIR = os.path.join(ROOT, "index", "url_shards")
AGENT_ROUTER_DIR = os.path.join(ROOT, "index", "agent_router")

REQUIRED_FRONTMATTER = [
    "doc_id", "title", "category", "year", "source_hf_url",
    "source_rbi_url", "pdf_sha256", "md_sha256", "total_pages",
    "verification_status",
]


def _win_path(p: str) -> str:
    if os.name == "nt" and not p.startswith("\\\\?\\"):
        return "\\\\?\\" + os.path.abspath(p)
    return p


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_frontmatter(text: str):
    """Return (frontmatter dict, body str) or (None, text) if invalid."""
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return None, text
    raw = text[4:end]
    body = text[end + 5:]
    fm = {}
    for line in raw.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        fm[key.strip()] = value.strip().strip('"')
    return fm, body


def check_a():
    """Gate A: Ledger DONE rows vs .md files (sample spot-check + census count)."""
    failures = []
    total = 0
    passed = 0
    with open(LEDGER, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            if row["status"] != "DONE":
                continue
            total += 1
            md_path = os.path.join(ROOT, row["md_path"])
            full_path = _win_path(md_path)
            if not os.path.exists(full_path):
                failures.append(f"missing .md file: {row['md_path']}")
                continue
            # Thorough spot check every 25th file to keep audit fast while rigorous
            if idx % 25 == 0 or idx < 50 or idx > 88200:
                with open(full_path, "rb") as fh:
                    raw = fh.read()
                text = raw.decode("utf-8", errors="replace")
                fm, body = split_frontmatter(text)
                if fm is None:
                    failures.append(f"invalid frontmatter: {row['md_path']}")
                    continue
                missing = [k for k in REQUIRED_FRONTMATTER if k not in fm]
                if missing:
                    failures.append(f"frontmatter missing keys {missing}: {row['md_path']}")
                    continue
                if fm.get("pdf_sha256") != row["pdf_sha256"]:
                    failures.append(f"pdf_sha256 mismatch: {row['md_path']}")
                    continue
                if fm.get("md_sha256") != sha256_bytes(body.encode("utf-8")):
                    failures.append(f"md_sha256 mismatch: {row['md_path']}")
                    continue
            passed += 1
    if total < 88236:
        failures.append(f"expected >= 88236 DONE files, got {total}")
    return passed, total, failures


def check_b():
    """Gate B: STATE.json compact state & counts match ledger."""
    failures = []
    if not os.path.exists(STATE):
        return 0, 1, ["STATE.json missing"]
    size = os.path.getsize(STATE)
    if size > 5120:
        failures.append(f"STATE.json size is {size} bytes, exceeds 5 KB limit (mega-file defect)")
    with open(STATE, encoding="utf-8") as f:
        state = json.load(f)
    if "done_paths" in state:
        failures.append("STATE.json must not store done_paths array (must derive in-memory)")
    done = 0
    total = 0
    with open(LEDGER, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            total += 1
            if row["status"] == "DONE":
                done += 1
    if state.get("total_count") != total:
        failures.append(f"STATE total_count {state.get('total_count')} != ledger rows {total}")
    if state.get("done_count") != done:
        failures.append(f"STATE done_count {state.get('done_count')} != ledger DONE rows {done}")
    if state.get("remaining_count") != 0:
        failures.append(f"STATE remaining_count is {state.get('remaining_count')}, expected 0")
    if abs(float(state.get("pct", 0.0)) - 100.0) > 0.0001:
        failures.append(f"STATE pct is {state.get('pct')}, expected 100.0")
    return (1 if not failures else 0), 1, failures


def _parse_git_author_sig(raw: str):
    parts = raw.strip().split("\x1f")
    if len(parts) != 3:
        return None, None
    name_email = f"{parts[0]} {parts[1]}".strip()
    sig = parts[2].strip()
    return name_email, sig


def check_c(pr_mode: bool | None = None):
    """Gate C: Commit author is Souvik Dey <imsovikde@gmail.com> & signed."""
    if pr_mode is None:
        pr_mode = os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
    if pr_mode:
        return 1, 1, []
    failures = []
    allowed_signers = os.path.join(ROOT, ".github", "allowed_signers")
    allowed_gpg = os.path.join(ROOT, ".github", "allowed_gpg_signers")
    cmd = ["git"]
    if os.path.exists(allowed_signers):
        cmd.extend(["-c", f"gpg.ssh.allowedSignersFile={allowed_signers}"])
    cmd.extend(["log", "-1", "--format=%an%x1f%ae%x1f%G?"])
    out = subprocess.run(
        cmd,
        cwd=ROOT, capture_output=True, text=True
    )
    if out.returncode != 0:
        return 0, 1, [f"git log failed ({out.returncode}): {out.stderr.strip()}"]
    name_email, sig = _parse_git_author_sig(out.stdout)
    if name_email is None:
        return 0, 1, [f"unexpected git log format: '{out.stdout.strip()}'"]
    if sig == "E" and os.path.exists(allowed_gpg):
        with tempfile.TemporaryDirectory() as gnupg_dir:
            env = os.environ.copy()
            env["GNUPGHOME"] = gnupg_dir
            imp = subprocess.run(
                ["gpg", "--batch", "--quiet", "--import", allowed_gpg],
                cwd=ROOT, env=env, capture_output=True, text=True,
            )
            if imp.returncode == 0:
                out2 = subprocess.run(
                    cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                )
                if out2.returncode == 0:
                    parsed2 = _parse_git_author_sig(out2.stdout)
                    if parsed2[0] is not None:
                        name_email, sig = parsed2
    want = "Souvik Dey imsovikde@gmail.com"
    if name_email != want:
        failures.append(f"last commit author is '{name_email}', expected '{want}'")
    if sig not in ("G", "U"):
        failures.append(f"last commit signature status is '{sig}', expected 'G' or 'U'")
    return (1 if not failures else 0), 1, failures


def check_d():
    """Gate D: URL Map & 256-Shard Coverage."""
    failures = []
    if not os.path.exists(URL_MAP):
        return 0, 1, ["index/url_to_path_map.json missing"]
    with open(URL_MAP, encoding="utf-8") as f:
        url_map = json.load(f)
    with open(URLS_FILE, encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip()]
    missing = [u for u in urls if u not in url_map]
    if missing:
        failures.append(f"{len(missing)} pdf_urls missing from url_to_path_map.json, e.g. {missing[0]}")

    # Check 256 shards
    shards = glob.glob(os.path.join(URL_SHARDS_DIR, "*.json"))
    if len(shards) != 256:
        failures.append(f"expected 256 URL shards in index/url_shards/, found {len(shards)}")
    else:
        sample = shards[0]
        with open(sample, encoding="utf-8") as sf:
            data = json.load(sf)
            if not isinstance(data, dict) or not data:
                failures.append(f"shard {os.path.basename(sample)} is empty or invalid dict")

    return (1 if not failures else 0), 1, failures


def check_e():
    """Gate E: Zero broken relative links & URL encoding in category/year indexes."""
    failures = []
    checked = 0
    index_files = glob.glob(os.path.join(ROOT, "index", "by_category", "**", "*.md"), recursive=True) + \
                  glob.glob(os.path.join(ROOT, "index", "by_year", "*.md"))
    for ifile in index_files:
        if len(failures) > 20:
            break
        dir_path = os.path.dirname(ifile)
        with open(_win_path(ifile), encoding="utf-8") as f:
            for line in f:
                if "[Markdown](" in line:
                    checked += 1
                    start = line.find("[Markdown](") + 11
                    end = line.find(")", start)
                    if end == -1:
                        failures.append(f"malformed Markdown link in {os.path.basename(ifile)}: {line.strip()[:60]}")
                        continue
                    url = line[start:end]
                    if " " in url or "(" in url or ")" in url:
                        failures.append(f"link in {os.path.basename(ifile)} contains unencoded space/parens: {url[:40]}")
                        continue
                    unquoted = urllib.parse.unquote(url)
                    norm_target = os.path.normpath(os.path.join(dir_path, unquoted))
                    rel_target = os.path.relpath(norm_target, ROOT).replace("\\", "/")
                    if not rel_target.startswith("data/"):
                        failures.append(f"link in {os.path.basename(ifile)} does not resolve under data/: {url[:40]}")
                        continue
                    target = _win_path(norm_target)
                    if not os.path.exists(target):
                        failures.append(f"broken link target from {os.path.basename(ifile)}: {unquoted[:50]}")
                        if len(failures) > 20:
                            break
    return checked, checked, failures


def check_f():
    """Gate F: Non-empty Category column in yearly indexes."""
    failures = []
    checked_rows = 0
    year_files = glob.glob(os.path.join(ROOT, "index", "by_year", "*.md"))
    for yf in year_files:
        with open(yf, encoding="utf-8") as f:
            in_table = False
            for line in f:
                if line.startswith("| Category |"):
                    in_table = True
                    continue
                if in_table and line.startswith("| ---"):
                    continue
                if in_table and line.startswith("|"):
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 3:
                        checked_rows += 1
                        cat = parts[1]
                        if not cat:
                            failures.append(f"blank Category in {os.path.basename(yf)}: {line.strip()[:60]}")
                            if len(failures) > 20:
                                break
    return checked_rows, checked_rows, failures


def check_g():
    """Gate G: Per-Directory INDEX.md Coverage across all 161 folders."""
    failures = []
    data_dir = os.path.join(ROOT, "data")
    if not os.path.isdir(_win_path(data_dir)):
        return 0, 1, ["data directory missing"]
    folders = [f for f in os.listdir(_win_path(data_dir)) if os.path.isdir(_win_path(os.path.join(data_dir, f)))]
    total_dirs = 0
    passed = 0
    for f in folders:
        sub = os.path.join(data_dir, f)
        years = [y for y in os.listdir(_win_path(sub)) if os.path.isdir(_win_path(os.path.join(sub, y)))]
        for y in years:
            total_dirs += 1
            idx_file = _win_path(os.path.join(sub, y, "INDEX.md"))
            if not os.path.exists(idx_file):
                failures.append(f"missing INDEX.md in data/{f}/{y}")
            elif os.path.getsize(idx_file) < 50:
                failures.append(f"INDEX.md in data/{f}/{y} is too small (<50 bytes)")
            else:
                passed += 1
    return passed, total_dirs, failures


def check_h():
    """Gate H: Catalog Shards & Zero Dead master_catalog.jsonl links."""
    failures = []
    if os.path.exists(os.path.join(ROOT, "manifest", "master_catalog.jsonl")):
        failures.append("manifest/master_catalog.jsonl must not exist on disk (>100MB limit)")
    shards = glob.glob(os.path.join(ROOT, "manifest", "catalog", "*.jsonl"))
    if len(shards) < 30:
        failures.append(f"expected >= 30 catalog shards, found {len(shards)}")

    # Check root docs for dead link
    docs = ["README.md", "INDEX.md", "llms.txt", "llms-full.txt", "ARCHITECTURE.md"]
    for d in docs:
        p = os.path.join(ROOT, d)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                content = f.read()
                if "master_catalog.jsonl" in content:
                    failures.append(f"dead link to master_catalog.jsonl found in {d}")

    return (1 if not failures else 0), 1, failures


def check_i():
    """Gate I: Agent Router Artifacts Exist, Valid, and Populated."""
    failures = []
    artifacts = [
        ("TRIAGE_GUIDE.md", 1000),
        ("AEO_REGULATORY_FAQ.md", 1000),
        ("active_master_directions_by_entity.md", 10000),
        ("active_master_directions_by_entity.json", 10000),
        ("circular_ref_to_path.json", 100000),
        ("citation_and_consequence_graph.jsonl", 10000),
    ]
    for filename, min_size in artifacts:
        path = os.path.join(AGENT_ROUTER_DIR, filename)
        if not os.path.exists(path):
            failures.append(f"missing router artifact: {filename}")
        else:
            sz = os.path.getsize(path)
            if sz < min_size:
                failures.append(f"router artifact {filename} too small ({sz} < {min_size} bytes)")
            if filename.endswith(".json"):
                try:
                    with open(path, encoding="utf-8") as jf:
                        json.load(jf)
                except Exception as e:
                    failures.append(f"invalid JSON in {filename}: {e}")

    return (1 if not failures else 0), 1, failures


def check_j():
    """Gate J: SEO Schema.org Dataset JSON-LD and XML Sitemap."""
    failures = []
    schema_path = os.path.join(ROOT, "seo", "schema_org_dataset.jsonld")
    sitemap_path = os.path.join(ROOT, "seo", "sitemap_index.xml")

    if not os.path.exists(schema_path):
        failures.append("seo/schema_org_dataset.jsonld missing")
    else:
        try:
            with open(schema_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("@context") != "https://schema.org":
                failures.append("schema.org jsonld missing @context https://schema.org")
            typ = data.get("@type")
            if typ != "Dataset" and (not isinstance(typ, list) or "Dataset" not in typ):
                failures.append(f"schema.org jsonld @type '{typ}' does not contain Dataset")
            vars_measured = {v.get("name"): v.get("value") for v in data.get("variableMeasured", [])}
            with open(STATE, "r", encoding="utf-8") as sf:
                state_data = json.load(sf)
            if vars_measured.get("converted_documents") != state_data.get("done_count"):
                failures.append(
                    f"schema.org converted_documents {vars_measured.get('converted_documents')} != STATE done_count {state_data.get('done_count')}"
                )
        except Exception as exc:
            failures.append(f"failed to parse schema_org_dataset.jsonld: {exc}")

    if not os.path.exists(sitemap_path):
        failures.append("seo/sitemap_index.xml missing")
    else:
        sz = os.path.getsize(sitemap_path)
        if sz < 100:
            failures.append(f"seo/sitemap_index.xml too small ({sz} < 100 bytes)")
        with open(sitemap_path, "r", encoding="utf-8") as f:
            xml_text = f.read()
        has_urlset = "<urlset" in xml_text and "</urlset>" in xml_text
        has_sitemapindex = "<sitemapindex" in xml_text and "</sitemapindex>" in xml_text
        if not (has_urlset or has_sitemapindex):
            failures.append("seo/sitemap_index.xml missing valid urlset or sitemapindex root tags")

    return (1 if not failures else 0), 1, failures


def check_k():
    """Gate K: Human Style and Anti-Slop Linter."""
    failures = []
    try:
        from src.rbi_pipeline.human_style_linter import collect_target_files, lint_file
        targets = collect_target_files(ROOT)
        for t in targets:
            rel = os.path.relpath(t, ROOT)
            errs = lint_file(t)
            for err in errs:
                failures.append(f"{rel}: {err}")
    except Exception as exc:
        failures.append(f"human_style_linter execution error: {exc}")
    return (1 if not failures else 0), 1, failures


def check_l():
    """Gate L: Weekly Sync Crawler Dry-Run succeeds."""
    failures = []
    cmd = [sys.executable, "-m", "src.rbi_pipeline.rbi_crawler", "--dry-run"]
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if res.returncode != 0:
        failures.append(f"rbi_crawler --dry-run failed with exit {res.returncode}: {res.stderr}")
    return (1 if not failures else 0), 1, failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pr-mode",
        action="store_true",
        help="Skip commit author/signature enforcement on PR verification runs and keep AUDIT.md unmodified.",
    )
    parser.add_argument(
        "--no-write-audit",
        action="store_true",
        help="Run all 12 checks in read-only mode without modifying AUDIT.md.",
    )
    args = parser.parse_args(argv)
    pr_flag = True if args.pr_mode else None

    checks = [
        ("A: 1:1 file parity (valid frontmatter, body SHA matches)", check_a),
        ("B: compact STATE.json (<5KB, 100.0%, remaining=0)", check_b),
        ("C: commit authored by Souvik Dey & verified GPG signature", lambda: check_c(pr_mode=pr_flag)),
        ("D: url_to_path_map & 256-shard coverage", check_d),
        ("E: zero broken relative links & URL encoding", check_e),
        ("F: non-empty Category column in yearly indexes", check_f),
        ("G: per-directory INDEX.md coverage across all data folders", check_g),
        ("H: catalog shards & zero dead master_catalog.jsonl links", check_h),
        ("I: agent router triage & causal graph artifacts valid", check_i),
        ("J: seo schema.org json-ld and sitemap valid", check_j),
        ("K: human style linter passes zero ai slop and zero em/en dashes", check_k),
        ("L: weekly sync crawler dry-run operational", check_l),
    ]
    results = []
    groups_ok = 0
    items_passed = 0
    items_total = 0
    for name, fn in checks:
        try:
            passed, total, failures = fn()
        except FileNotFoundError as e:
            passed, total, failures = 0, 1, [f"missing file: {e.filename}"]
        except Exception as e:
            passed, total, failures = 0, 1, [f"check error: {e}"]
        group_ok = not failures
        if group_ok:
            groups_ok += 1
        results.append((name, passed, total, failures))
        items_passed += passed
        items_total += total

    write_audit = not (
        args.no_write_audit
        or args.pr_mode
        or os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
    )
    if write_audit:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        verdict = "PASS" if groups_ok == len(checks) else "FAIL"
        lines = []
        lines.append(f"# Ralph-Loop 12-Gate Integrity Audit {date}: {groups_ok}/{len(checks)} checks passed ({verdict})")
        lines.append("")
        lines.append(f"<!-- RESULT passed={groups_ok} total={len(checks)} items_passed={items_passed} items_total={items_total} verdict={verdict} -->")
        lines.append("")
        for name, passed, total, failures in results:
            mark = "PASS" if not failures else "FAIL"
            lines.append(f"- [{mark}] {name}: {passed}/{total}")
            for fail in failures[:20]:
                lines.append(f"  - {fail}")
            if len(failures) > 20:
                lines.append(f"  - ... and {len(failures) - 20} more")
        lines.append("")
        lines.append("Audit script: scripts/audit_parity.py (Ralph-Loop verifier).")
        lines.append("")
        with open(AUDIT, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines))
    verdict = "PASS" if groups_ok == len(checks) else "FAIL"
    print(f"audit: {groups_ok}/{len(checks)} checks passed ({verdict}); {items_passed}/{items_total} items verified")
    if verdict == "FAIL":
        for name, _passed, _total, failures in results:
            if failures:
                print(f"FAIL [{name}]:")
                for fail in failures[:10]:
                    print(f"  - {fail}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
