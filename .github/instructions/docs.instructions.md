---
applyTo: "README.md,*.md,docs/**/*.md,index/agent_router/*.md"
---

# Documentation and AEO Prose Standards

- Scope: Apply these rules to top-level documentation, guides, and agent router documents. Never manually alter converted RBI documents under `data/`.
- Follow Answer Engine Optimization (AEO): open sections with direct entity definitions, natural-language question headings, 2 to 4 sentence standalone answers, and accurate specification tables.
- Pass `python -m src.rbi_pipeline.human_style_linter`: zero em dashes, zero en dashes, zero spaced double hyphens, zero "not X, but Y" contrasts, zero chatbot filler, and zero promotional adjectives.
- Verify every local relative link target exists on disk using `python scripts/verify_links.py`.
- Never hardcode stale document counts outside synchronized markers (`<!-- PROGRESS-START/END -->`, `<!-- DYNAMIC_STATS_START/END -->`) without keeping `indexer.py`, `metadata_sync.py`, and `dynamic_meta.py` aligned.
