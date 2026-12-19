# 172X Sweep TODO

## Completed
- [x] Implement typed, metadata-only discovery and sparse-aware allocation measurement (`st_blocks * 512`).
- [x] Add Python, Node/pnpm/Yarn, Rust/Cargo, generic `build`/`dist`, Xcode, Docker Desktop, Colima, Homebrew, and macOS cache rules.
- [x] Enforce conservative `SAFE` / `REVIEW` / `PROTECTED` safety rules, symlink skipping, hard-link deduplication, and audit-hook verification.
- [x] Provide Typer/Rich terminal output, JSON schema v1 output, bytecode-suppressing bootstrap, and `172x.commands` entry-point discovery.
- [x] Graduate to standalone open-source repository (`mastylolabs/172x-sweep`) with MIT license, governance docs, and Linux CI.

## Planned
- [ ] Evaluate opt-in user-configured cache roots (strictly read-only, explicit paths only).
- [ ] Add optional summary/grouping flags (e.g., `--top N`, `--min-size`, `--category`) without altering JSON schema v1 compatibility.
- [ ] Evaluate standalone release / PyPI publishing once community usage matures.

## Decisions
- V1 strictly prohibits deletion, cleanup, service control, subprocess execution, and network requests.
- Classifications are conservative heuristics, never permission to delete.
- Runtime dependencies remain minimal (`typer`, `rich`, stdlib only).
