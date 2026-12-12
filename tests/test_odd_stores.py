"""Hand-edited or half-broken stores, settings and transcripts: a clear line, never a traceback.

Found by running the CLI against odd inputs:

* `verify`/`audit` died with `TypeError: 'int' object is not iterable` on any transcript whose
  `instructions` attachment had a non-list `files` value,
* `autoMemoryDirectory: "~nosuchuser/x"` (or `--cwd ~nosuchuser`) was a traceback from `expanduser`,
* a `MEMORY.md` that is a directory, or a store path that is a file, read as a plain "no MEMORY.md".
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from factory import git_repo, rec_instructions, rec_tool, store_for, write_index, write_session

from memreceipt.cli import main
from memreceipt.hook import run
from memreceipt.index import analyze_store
from memreceipt.store import expand_user, resolve


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CLAUDE_CODE_DISABLE_AUTO_MEMORY", raising=False)
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)


def _project(tmp_path: Path) -> tuple[Path, Path, Path]:
    root = git_repo(tmp_path / "repo")
    cfg = tmp_path / "cfg"
    store = store_for(cfg, root)
    write_index(store, 4)
    return root, cfg, store


@pytest.mark.parametrize("files", [5, "AutoMem", {"type": "AutoMem"}, 1.5, True, [None, 3, "x"]])
def test_non_list_instruction_files_do_not_crash(tmp_path: Path, files: Any,
                                                 capsys: pytest.CaptureFixture[str]) -> None:
    root, cfg, store = _project(tmp_path)
    bad = rec_instructions("2026-01-01T00:00:00Z", root, [])
    bad["attachment"]["files"] = files
    good = rec_instructions("2026-01-01T00:00:01Z", root,
                            [("AutoMem", str(store / "MEMORY.md"), (store / "MEMORY.md").read_text())])
    write_session(cfg, root, "s1", [bad, good, rec_tool("2026-01-01T00:00:02Z", "Read",
                                                        {"file_path": str(store / "fact-001.md")})])
    for cmd in ("verify", "audit"):
        assert main([cmd, "--cwd", str(root), "--config-dir", str(cfg), "--json"]) == 0
        json.loads(capsys.readouterr().out)  # parses; the good record in the same session still counts


def test_good_record_after_bad_one_is_still_delivered(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root, cfg, store = _project(tmp_path)
    bad = rec_instructions("2026-01-01T00:00:00Z", root, [])
    bad["attachment"]["files"] = 5
    good = rec_instructions("2026-01-01T00:00:01Z", root,
                            [("AutoMem", str(store / "MEMORY.md"), (store / "MEMORY.md").read_text())])
    write_session(cfg, root, "s1", [bad, good])
    assert main(["verify", "--cwd", str(root), "--config-dir", str(cfg), "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)["sessions"]
    assert [r["verdict"] for r in rows] == ["whole"]


def test_unknown_user_home_does_not_raise(tmp_path: Path) -> None:
    assert expand_user("~nosuchuser_memreceipt/x") == Path("~nosuchuser_memreceipt/x")
    root, cfg, _ = _project(tmp_path)
    settings = root / ("." + "claude") / "settings.json"
    settings.parent.mkdir()
    settings.write_text(json.dumps({"autoMemoryDirectory": "~nosuchuser_memreceipt/mem"}))
    res = resolve(root, cfg)
    assert res.store.name == "mem"
    assert not analyze_store(res.store).exists


def test_unknown_user_in_cwd_flag_is_a_usage_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, cfg, _ = _project(tmp_path)
    assert main(["status", "--cwd", "~nosuchuser_memreceipt", "--config-dir", str(cfg)]) == 2
    assert "not a directory" in capsys.readouterr().err
    assert main(["status", "--config-dir", "~nosuchuser_memreceipt"]) == 2
    assert "not a directory" in capsys.readouterr().err


def test_index_that_is_a_directory_is_named(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root, cfg, store = _project(tmp_path)
    (store / "MEMORY.md").unlink()
    (store / "MEMORY.md").mkdir()
    rep = analyze_store(store)
    assert not rep.exists and rep.problem and "directory" in rep.problem
    assert main(["status", "--cwd", str(root), "--config-dir", str(cfg)]) == 0
    assert "MEMORY.md is a directory" in capsys.readouterr().out
    assert main(["status", "--cwd", str(root), "--config-dir", str(cfg), "--json"]) == 0
    assert "directory" in json.loads(capsys.readouterr().out)["index"]["problem"]
    assert main(["status", "--cwd", str(root), "--config-dir", str(cfg), "--strict"]) != 0
    assert "directory" in run(json.dumps({"cwd": str(root)}), cfg=cfg)


def test_store_path_that_is_a_file_is_named(tmp_path: Path) -> None:
    root = git_repo(tmp_path / "repo")
    cfg = tmp_path / "cfg"
    store = store_for(cfg, root)
    store.rmdir()
    store.write_text("not a directory")
    rep = analyze_store(store)
    assert not rep.exists and rep.problem and "is a file" in rep.problem
    assert "is a file" in run(json.dumps({"cwd": str(root)}), cfg=cfg)
