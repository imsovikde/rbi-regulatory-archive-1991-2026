## Summary

Describe the problem solved, root cause, and exact files modified.

## Type of Change

- [ ] Bug fix (non-breaking change fixing an issue)
- [ ] New feature (non-breaking change adding functionality)
- [ ] Index, AEO, or mathematical kernel improvement
- [ ] Documentation or community governance update
- [ ] CI or GitHub Actions workflow update

## Verification Checklist

- [ ] Unit tests pass (`python -m unittest discover -s tests -v`)
- [ ] Human style linter passes (`python -m src.rbi_pipeline.human_style_linter`)
- [ ] Zero broken relative links (`python scripts/verify_links.py`)
- [ ] Parity audit passes if archive data or indexes changed (`python scripts/audit_parity.py --pr-mode --no-write-audit`)
- [ ] No secrets, tokens, or local machine paths added
- [ ] Prose follows humanizer rules (no em dashes, no en dashes, no filler)
- [ ] Commits are cryptographically signed (`git commit -S`)
