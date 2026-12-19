## Summary

- What changed and why?

## Read-Only & Safety Checklist

- [ ] No delete, clean, prune, subprocess, or network capability added
- [ ] Protected paths and symlinks remain strictly untouched
- [ ] Synthetic-tree tests added or updated under the audit hook

## Quality Gate

- [ ] `uv run ruff format --check .`
- [ ] `uv run ruff check .`
- [ ] `uv run mypy .`
- [ ] `uv run pytest`
- [ ] `uv run radon cc src tests -s -a`
- [ ] `uv build`
