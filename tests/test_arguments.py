"""Awkward argument values: a one-line exit-2 error, never a silent clean report.

Each of these used to be accepted. `--last -3` showed every session but the first three,
`--limit -2` hid the last two audit rows, and a mistyped `--cwd`/`--config-dir` printed
"no MEMORY.md" and exited 0, so a CI check aimed at the wrong directory passed forever.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from factory import git_repo, store_for, write_index

from memreceipt.cli import main


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CLAUDE_CODE_DISABLE_AUTO_MEMORY", raising=False)
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)


def _project(tmp_path: Path) -> tuple[Path, Path]:
    root = git_repo(tmp_path / "repo")
    cfg = tmp_path / "cfg"
    write_index(store_for(cfg, root), 10)
    return root, cfg


@pytest.mark.parametrize("cmd", ["status", "verify", "audit"])
def test_missing_cwd_is_an_error_not_a_clean_report(tmp_path: Path, capsys: pytest.CaptureFixture[str], cmd: str) -> None:
    _, cfg = _project(tmp_path)
    rc = main([cmd, "--cwd", str(tmp_path / "typo"), "--config-dir", str(cfg)])
    cap = capsys.readouterr()
    assert rc == 2
    assert "--cwd: not a directory" in cap.err and cap.out == ""


@pytest.mark.parametrize("cmd", ["status", "verify", "audit"])
def test_missing_config_dir_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str], cmd: str) -> None:
    root, _ = _project(tmp_path)
    rc = main([cmd, "--cwd", str(root), "--config-dir", str(tmp_path / "typo")])
    cap = capsys.readouterr()
    assert rc == 2
    assert "--config-dir: not a directory" in cap.err and cap.out == ""


def test_cwd_that_is_a_file_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root, cfg = _project(tmp_path)
    f = tmp_path / "file.txt"
    f.write_text("x")
    assert main(["status", "--cwd", str(f), "--config-dir", str(cfg)]) == 2
    assert "--cwd: not a directory" in capsys.readouterr().err


def test_existing_dirs_still_work(tmp_path: Path) -> None:
    root, cfg = _project(tmp_path)
    assert main(["status", "--cwd", str(root), "--config-dir", str(cfg)]) == 0


def test_where_still_accepts_a_deleted_directory(tmp_path: Path) -> None:
    # `where` answers "which store did this path map to", which is useful for a removed worktree.
    _, cfg = _project(tmp_path)
    assert main(["where", "--cwd", str(tmp_path / "gone"), "--config-dir", str(cfg)]) == 0


@pytest.mark.parametrize("argv", [["verify", "--last", "-3"], ["audit", "--limit", "-2"], ["audit", "--limit", "nan"],
                                  ["verify", "--last", "1.5"]])
def test_negative_or_non_integer_counts_are_rejected(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    root, cfg = _project(tmp_path)
    with pytest.raises(SystemExit) as e:
        main([*argv, "--cwd", str(root), "--config-dir", str(cfg)])
    assert e.value.code == 2
    assert "argument --" in capsys.readouterr().err


def test_zero_still_means_all(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root, cfg = _project(tmp_path)
    assert main(["verify", "--last", "0", "--cwd", str(root), "--config-dir", str(cfg)]) == 0
    assert main(["audit", "--limit", "0", "--cwd", str(root), "--config-dir", str(cfg)]) == 0


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_find_is_rejected(tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str) -> None:
    root, cfg = _project(tmp_path)
    with pytest.raises(SystemExit) as e:
        main(["where", "--find", text, "--cwd", str(root), "--config-dir", str(cfg)])
    assert e.value.code == 2
    assert "search text is empty" in capsys.readouterr().err
