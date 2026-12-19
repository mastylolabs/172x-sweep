# 172X Sweep

Read-only disk inventory for a developer workstation. Python package: `sweep`.
Distribution: `172x-sweep`. Requires Python 3.12+ and macOS or Linux (POSIX).

V1 discovers and measures candidates. It has **no delete, clean, prune, service
control, network, or shell execution capability**. It does not inspect file
contents or infer whether Docker/Colima data is orphaned.

Part of the [172X](https://172x.ai/sweep) ecosystem by Mastylo Labs LLC.

## Install and run

### Install with `uv tool`

```sh
uv tool install git+https://github.com/mastylolabs/172x-sweep.git
sweep scan
sweep scan /path/to/projects
sweep scan /path/to/projects --json
```

### Run from a local clone

```sh
git clone https://github.com/mastylolabs/172x-sweep.git
cd 172x-sweep
uv sync --dev
uv run --no-sync sweep scan
uv run --no-sync sweep scan /path/to/projects --json
```

### Optional: register as a `172x` CLI plugin

```sh
172x plugins add /path/to/172x-sweep
PYTHONDONTWRITEBYTECODE=1 172x sweep scan /path/to/projects
```

Installation and developer tools create environments, lockfiles, and caches.
The scanner itself only queries metadata and prints reports. The installed
`sweep` bootstrap disables bytecode writes before importing the package. For
direct module use, run `.venv/bin/python -I -B -m sweep` from a prepared
checkout. For the shared `172x` CLI, set `PYTHONDONTWRITEBYTECODE=1` as shown
above to prevent interpreter cache writes before the plugin is imported.

## Scope and safety levels

`sweep scan` starts at the current user's home directory. It searches developer
trees and selected standard locations under `~/Library`. It skips personal
directories and unrelated Library application state. `sweep scan PATH` confines
discovery to that directory, including hidden files; it does not append home
caches. An explicit Library subdirectory can be inspected directly. Paths must
be directories with no symbolic-link components. Use the physical path if a
shell alias such as `/tmp` is a symlink.

| Level | Meaning and examples |
| --- | --- |
| `SAFE` | Recognized generated artifacts: Python caches, tox/nox environments, Node modules beside `package.json`, common Node build caches, Cargo `target` beside `Cargo.toml`, package/download caches, Xcode DerivedData. This is a heuristic, not proof of reproducibility or authorization to remove files. |
| `REVIEW` | Conventional `.venv`/`venv`/`env` directories, unmarked `node_modules`, generic `build`/`dist`, unknown macOS caches, device support, simulators, Docker Desktop and Colima state. May contain local changes or unique volumes. |
| `PROTECTED` | Personal folders, Messages, Mail, Keychains, iCloud/CloudStorage, device backups, Git metadata, private configuration, credentials, databases and Xcode release archives. Symlinks are reported without following targets. |

Source/repository containers are traversed to discover generated children; the
repository itself is never a cleanup candidate. Protected directories are not
enumerated, and protected files are not opened. A recognized candidate containing
protected entries is promoted to `PROTECTED`; the protected descendants are not
measured. Ordinary source files are not candidates. Name-based recognition cannot
prove that a generated-looking directory lacks manually created files.

## Supported locations

- **Python:** `__pycache__`, `.pytest_cache`, `.ruff_cache`, `.mypy_cache`, `.tox`,
  `.nox`, conventional virtual environments, `~/.cache/{pip,uv}`, `~/Library/Caches/pip`.
- **Node:** `node_modules`, `.next`, `.nuxt`, `.turbo`, `.parcel-cache`, `.vite`,
  `.pnpm-store`, `~/.npm/{_cacache,_npx}`, Yarn and standard pnpm stores.
- **Rust:** `target` with sibling `Cargo.toml`. Custom Cargo target directories and
  installed toolchains are not guessed.
- **Generic `build` and `dist`:** always `REVIEW` unless protection overrides them.
- **Xcode:** user DerivedData, Archives, iOS DeviceSupport, CoreSimulator.
- **Docker Desktop:** user container Data, group container, Application Support,
  and `~/.docker/desktop`. VM images are measured as sparse files; they are not mounted.
- **Colima:** `~/.colima`, including profiles and VM disks.
- **Homebrew:** user download caches; installed Cellar, casks and formulae are not inventoried.
- **macOS:** unknown immediate children of `~/Library/Caches` are `REVIEW`.

Custom locations from tool configuration/environment variables are not resolved
in V1. Select their physical directory explicitly to inspect supported artifact
names; arbitrary custom VM/cache roots are not automatically classified. No
system-wide `/Library`, other users, external volumes or remote Docker contexts
are added by the default scan. The scan skips filesystem boundaries.

## Reading the report

The disk line reports filesystem capacity, used space and available space for
the chosen root. APFS volume sharing/reservations can affect these figures.
Each candidate includes its classification, reason, path, allocated bytes and
apparent bytes (JSON). The terminal displays allocated space and every candidate.

Allocated size uses `st_blocks * 512`, so a sparse VM's configured maximum is
not presented as occupied space. Directory allocation is included; apparent size
counts regular-file lengths only. Links and special files are not measured.
Nested candidates are pruned, and hard-linked inodes are attributed only to the
first path visited in sorted discovery order, across the whole report. JSON
records `shared_files` and `skipped_links`. Links elsewhere, APFS clones,
compression, snapshots and concurrently changing files mean allocation is **not
guaranteed reclaimable space**.

Protected roots have null sizes (not measured); a candidate promoted because of
protected descendants can have a partial measured size, with an explanatory
reason. `PROTECTED` totals are inventory only, never a recovery estimate.
Errors and the traversal depth limit produce explicit issues and a partial
report. Affected `SAFE` candidates become `REVIEW`. A live scan is not an atomic
snapshot; filesystem metadata reads may also be subject to OS access-time policy.

`--json` emits schema version 1 to stdout. Exit codes: `0` completed supported
scope, `1` partial scan, `2` invalid input/unavailable root. Intentional protection,
Library exclusions and skipped symlinks do not make a report incomplete.
Ctrl-C cancels the scan without cleanup actions. The CLI never saves reports;
redirect stdout yourself when you want a file.

## Development

```sh
uv sync --dev
make gate  # format, Ruff, strict mypy, pytest, Radon
make build
```

`models.py` defines immutable report records, `safety.py` owns protection rules,
`scanners/` holds artifact rules and descriptor-relative filesystem traversal,
`measurement.py` accounts for allocation, and `scanner.py` orchestrates discovery.
`cli.py` only adapts results to Rich/JSON. There are no runtime configuration or
secret environment variables. Tests use synthetic trees, error injection and an
audit hook that rejects mutation, content IO, process execution and network use.

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and
[CHANGELOG.md](CHANGELOG.md).

## References

- [uv cache storage](https://docs.astral.sh/uv/reference/storage/)
- [Docker Desktop disk image allocation](https://docs.docker.com/desktop/troubleshoot-and-support/faqs/macfaqs/)
- [Docker Desktop data backup paths](https://docs.docker.com/desktop/settings-and-maintenance/backup-and-restore/)
- [Homebrew cache documentation](https://docs.brew.sh/FAQ)

## License

[MIT License](LICENSE) — Copyright (c) 2026 Mastylo Labs LLC.
