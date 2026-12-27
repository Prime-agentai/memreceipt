# Changelog

## 0.1.4 (2026-12-27)

`memreceipt setup --write` no longer degrades the file it edits.

- The rewritten settings file came out with the default umask mode, so a `0600` file with tokens in `env` became `0664` (group-readable). It now keeps the original permission bits, and the temp file is created `0600` so it is never wider while being written.
- Non-ASCII text (a status line with `\u2713`-style symbols, accented names) was rewritten as `\uXXXX` escapes. It is now written as typed.
- A failed write (disk full, permission error) left a `*.memreceipt.tmp` behind; it is removed and the original is untouched.
- 3 new tests in `tests/test_setup_safety.py` (all 3 fail on 0.1.3 source).

## 0.1.3 (2026-12-12)

Odd stores, settings and transcripts: a clear line instead of a traceback or a plain "no MEMORY.md".

- `verify` and `audit` crashed with `TypeError: 'int' object is not iterable` on a transcript whose `instructions` attachment had a `files` value that was not a list. Such records are skipped; the rest of the session still counts.
- `autoMemoryDirectory: "~nosuchuser/x"`, `CLAUDE_CONFIG_DIR=~nosuchuser` or `--cwd ~nosuchuser` was a traceback from `expanduser`. The path now stays as written (so it does not exist and is reported as such; the `--cwd`/`--config-dir` flags give the usual "not a directory" exit 2).
- A `MEMORY.md` that is a directory, or a store path that is a file, read as "no MEMORY.md". The receipt, `status` and `status --json` (`index.problem`) now say what it is.
- 11 new tests in `tests/test_odd_stores.py` (6 fail on 0.1.2 source).

## 0.1.2 (2026-12-10)

Argument checking: awkward values used to produce a plausible-looking clean report.

- `status`, `verify` and `audit` with a mistyped `--cwd` or `--config-dir` printed "no MEMORY.md" and exited 0, so a CI or pre-commit check aimed at the wrong directory passed forever. They now exit 2 with `--cwd: not a directory: ...`. (`where` still accepts a deleted directory: it only reports which store the path maps to.)
- `verify --last -3` showed every session but the first three, and `audit --limit -2` hid the last two rows and printed a wrong "more" count. Counts must now be whole numbers, 0 or more (0 still means all).
- `where --find ""` silently skipped the search and looked like "no hits". An empty search text is now an error.
- 16 new tests in `tests/test_arguments.py` (11 fail on 0.1.1).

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
