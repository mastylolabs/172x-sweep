# Changelog

All notable changes to 172X Sweep are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-19

### Added
- Read-only developer workstation disk inventory CLI (`sweep scan [PATH] [--json]`) with zero
  delete, clean, prune, subprocess, or network capability.
- Three-tier conservative safety classification (`SAFE`, `REVIEW`, `PROTECTED`) with automatic
  promotion when a candidate contains protected descendants.
- Descriptor-relative (`dir_fd`) POSIX traversal that skips symlinks and filesystem boundaries,
  measures sparse allocated blocks (`st_blocks * 512`), and deduplicates hard-linked inodes across
  the full report.
- Built-in artifact rules for Python, Node/pnpm/Yarn, Rust/Cargo, generic `build`/`dist`, Xcode,
  Docker Desktop, Colima, Homebrew caches, and macOS `~/Library/Caches`.
- Stable JSON schema v1 output, explicit exit codes (`0` complete, `1` partial, `2` invalid input),
  bytecode-suppressing bootstrap (`scripts/sweep`), and optional `172x.commands` plugin entry point.
- Synthetic-tree test suite guarded by a Python `sys.addaudithook` that rejects filesystem mutation,
  file-content reads, process execution, and network calls.

[Unreleased]: https://github.com/mastylolabs/172x-sweep/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/mastylolabs/172x-sweep/releases/tag/v0.1.0
