# Changelog

## 0.1.1 (2026-11-28)

Fixes in `memreceipt setup --write`, the only command that edits a file you own.

- A symlinked `settings.json` (the usual dotfile-manager layout) was replaced by a regular file, and the real file was never edited, so the hook silently did not install. The write now follows the link; the symlink, the real file and its backup stay together.
- A malformed `hooks` or `hooks.SessionStart` (for example `SessionStart` as an object, or `hooks` as a list) was silently overwritten with ours, dropping what was there. `setup` now stops with exit 1, says what is wrong and changes nothing.
- 7 new tests in `tests/test_setup_safety.py` (6 fail on 0.1.0).

## 0.1.0 (2026-11-19)

First release.

- `memreceipt hook`: a SessionStart hook. It gives you a one-line load receipt (`systemMessage`) and, when the index was cut, gives Claude the cut index lines (`additionalContext`). It also flags unindexed topic files. It never fails a session.
- `memreceipt status`: what loads, what is cut and by which limit, headroom, dangling links, unindexed topic files and over-long lines. Exits 2 when truncated; `--strict` exits 1 on warnings.
- `memreceipt verify`: per session, from transcripts: `whole` / `TRUNCATED` / `not-loaded` / `other-store` / `no-record`.
- `memreceipt audit`: per memory file, the sessions that opened it, reads, writes and last read.
- `memreceipt where [--find]`: store resolution (git root, worktrees, `autoMemoryDirectory`, disable switches) and a search across every store.
- `memreceipt setup [--project] [--write]`: an idempotent hook install with a backup.
- The cut rule (200 lines / 25,000 characters, whole lines) was measured on Claude Code 2.1.323.
- `scripts/ab-claude.sh`: a reproducible A/B against a real Claude Code session.
