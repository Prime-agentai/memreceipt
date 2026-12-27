"""`memreceipt setup --write` edits a file the user owns; it must never lose or relocate their data."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from memreceipt.cli import main, plan_setup

NAME = "settings.json"


def _cfg(tmp_path: Path) -> Path:
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    return cfg


def test_write_through_symlink_keeps_the_link_and_edits_the_real_file(tmp_path: Path) -> None:
    cfg = _cfg(tmp_path)
    real = tmp_path / "dotfiles" / NAME
    real.parent.mkdir()
    real.write_text('{"model": "x"}')
    (cfg / NAME).symlink_to(os.path.relpath(real, cfg))
    assert main(["setup", "--config-dir", str(cfg), "--write"]) == 0
    assert (cfg / NAME).is_symlink(), "the dotfile symlink was replaced by a regular file"
    data = json.loads(real.read_text())
    assert data["model"] == "x" and "memreceipt" in data["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    assert list(real.parent.glob(NAME + ".memreceipt-*.bak")), "backup should sit next to the real file"
    assert not list(real.parent.glob("*.tmp")) and not list(cfg.glob("*.tmp"))


@pytest.mark.parametrize("bad", [
    {"hooks": [1]},
    {"hooks": "nope"},
    {"hooks": {"SessionStart": {"x": 1}}},
    {"hooks": {"SessionStart": "echo"}},
])
def test_malformed_hooks_are_refused_not_overwritten(tmp_path: Path, bad: dict[str, object],
                                                     capsys: pytest.CaptureFixture[str]) -> None:
    cfg = _cfg(tmp_path)
    text = json.dumps(bad)
    (cfg / NAME).write_text(text)
    assert main(["setup", "--config-dir", str(cfg), "--write"]) == 1
    assert (cfg / NAME).read_text() == text
    assert not list(cfg.glob("*.bak"))
    err = capsys.readouterr().err
    assert "Nothing was changed" in err and "fix it by hand" in err


def test_plan_setup_raises_on_bad_shapes_and_accepts_absent_keys() -> None:
    with pytest.raises(ValueError, match="hooks"):
        plan_setup({"hooks": []}, "memreceipt hook")
    with pytest.raises(ValueError, match="SessionStart"):
        plan_setup({"hooks": {"SessionStart": {}}}, "memreceipt hook")
    new, _ = plan_setup({"hooks": {"Stop": []}}, "memreceipt hook")
    assert new is not None and new["hooks"]["Stop"] == [] and len(new["hooks"]["SessionStart"]) == 1


def test_invalid_json_and_non_object_are_left_untouched(tmp_path: Path) -> None:
    for i, text in enumerate(('{"model": ', "[1]")):
        d = tmp_path / f"c{i}"
        d.mkdir()
        (d / NAME).write_text(text)
        assert main(["setup", "--config-dir", str(d), "--write"]) == 1
        assert (d / NAME).read_text() == text


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits")
def test_write_keeps_the_file_mode(tmp_path: Path) -> None:
    """A settings file with tokens in `env` is often 0600; setup must not widen it."""
    cfg = _cfg(tmp_path)
    f = cfg / NAME
    f.write_text('{"env": {"TOKEN": "x"}}')
    f.chmod(0o600)
    assert main(["setup", "--config-dir", str(cfg), "--write"]) == 0
    assert (f.stat().st_mode & 0o777) == 0o600
    assert not list(cfg.glob("*.tmp"))


def test_write_keeps_non_ascii_text_readable(tmp_path: Path) -> None:
    cfg = _cfg(tmp_path)
    f = cfg / NAME
    f.write_text('{"statusLine": {"command": "echo ✓ café"}}', encoding="utf-8")
    assert main(["setup", "--config-dir", str(cfg), "--write"]) == 0
    text = f.read_text(encoding="utf-8")
    assert "✓ café" in text and "\\u" not in text
    assert json.loads(text)["statusLine"]["command"] == "echo ✓ café"


def test_failed_write_leaves_no_tmp_and_the_original(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = _cfg(tmp_path)
    f = cfg / NAME
    f.write_text('{"model": "x"}')

    def boom(*a: object, **k: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        main(["setup", "--config-dir", str(cfg), "--write"])
    assert json.loads(f.read_text()) == {"model": "x"}
    assert not list(cfg.glob("*.tmp"))
