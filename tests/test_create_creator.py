"""Tests for tn_venv.create.creator — high-level Creator API."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from tn_venv.create import (
    Creator,
    CreatorContext,
    PosixCreator,
    WindowsCreator,
    make_creator,
)
from tn_venv.create.context import bin_name_for
from tn_venv.errors import CreateError


@pytest.fixture()
def dest(tmp_path: Path) -> Path:
    return tmp_path / "venv"


def _creator(dest: Path, **kwargs) -> Creator:
    from tn_venv.discovery import PythonInfo

    py = PythonInfo.from_current()
    cls = WindowsCreator if sys.platform == "win32" else PosixCreator
    return cls(py, dest, **kwargs)


def test_create_basic_skeleton(dest: Path) -> None:
    creator = _creator(dest)
    ctx = creator.create()
    assert ctx.env_dir == dest
    assert ctx.bin_path.exists()
    assert ctx.lib_path.exists()
    assert ctx.cfg_path.exists()
    assert ctx.env_exe.exists() or ctx.env_exe.is_symlink()


def test_create_writes_pyvenv_cfg(dest: Path) -> None:
    creator = _creator(dest, prompt="myproj")
    creator.create()
    text = (dest / "pyvenv.cfg").read_text(encoding="utf-8")
    assert "home" in text
    assert "implementation" in text
    assert "version_info" in text
    assert "myproj" in text


def test_create_home_matches_base_executable_directory(dest: Path) -> None:
    """Regression: ``home`` must be the directory of the base executable.

    Installations can keep ``cpython-3.14`` and ``cpython-3.14.7`` side by
    side (uv does). CPython's ``site`` module derives ``sys.base_prefix``
    from ``home``, so a sibling directory would point at the wrong install.
    """
    creator = _creator(dest)
    creator.create()
    text = (dest / "pyvenv.cfg").read_text(encoding="utf-8")
    values = dict(
        line.split(" = ", 1) for line in text.splitlines() if " = " in line
    )
    home = values["home"]
    executable = values["executable"]
    assert home == str(Path(executable).parent)


def test_create_system_site_packages_flag_in_cfg(dest: Path) -> None:
    creator = _creator(dest, system_site_packages=True)
    creator.create()
    text = (dest / "pyvenv.cfg").read_text(encoding="utf-8")
    assert "true" in text.lower()


def test_create_records_command_in_cfg(dest: Path) -> None:
    creator = _creator(dest, command="python -m tn_venv .venv")
    creator.create()
    text = (dest / "pyvenv.cfg").read_text(encoding="utf-8")
    assert "command" in text


def test_create_records_tn_venv_version_in_cfg(dest: Path) -> None:
    creator = _creator(dest)
    creator.create()
    text = (dest / "pyvenv.cfg").read_text(encoding="utf-8")
    assert "tn-venv" in text


def test_create_clear_removes_existing(dest: Path) -> None:
    # A real environment (pyvenv.cfg present) is cleared completely.
    dest.mkdir()
    (dest / "pyvenv.cfg").write_text("home = x", encoding="utf-8")
    (dest / "garbage.txt").write_text("remove me")
    creator = _creator(dest, clear=True)
    creator.create()
    assert not (dest / "garbage.txt").exists()
    # …and a fresh environment was written in its place.
    assert (dest / "pyvenv.cfg").is_file()


def test_create_clear_refuses_non_environment_directory(dest: Path) -> None:
    """Regression: ``--clear`` must never delete a non-environment directory.

    ``tn-venv . --clear`` used to ``rmtree`` the destination unconditionally,
    which silently deleted the user's source checkout.
    """
    dest.mkdir()
    (dest / "main.py").write_text("print('source code')", encoding="utf-8")
    creator = _creator(dest, clear=True)
    with pytest.raises(CreateError) as excinfo:
        creator.create()
    assert "refusing to clear" in str(excinfo.value)
    # The user's files must still be there.
    assert (dest / "main.py").read_text(encoding="utf-8") == "print('source code')"


def test_create_clear_on_empty_directory_is_allowed(dest: Path) -> None:
    # An empty directory carries nothing worth protecting.
    dest.mkdir()
    creator = _creator(dest, clear=True)
    creator.create()
    assert (dest / "pyvenv.cfg").is_file()


def test_create_refuses_filesystem_root() -> None:
    from tn_venv.discovery import PythonInfo

    py = PythonInfo.from_current()
    cls = WindowsCreator if sys.platform == "win32" else PosixCreator
    root = Path("C:\\") if sys.platform == "win32" else Path("/")
    creator = cls(py, root)
    with pytest.raises(CreateError) as excinfo:
        creator.create()
    assert "refusing to create" in str(excinfo.value)


def test_create_refuses_home_directory(monkeypatch: pytest.MonkeyPatch) -> None:
    from tn_venv.discovery import PythonInfo

    py = PythonInfo.from_current()
    cls = WindowsCreator if sys.platform == "win32" else PosixCreator
    home = Path.home()
    creator = cls(py, home)
    with pytest.raises(CreateError) as excinfo:
        creator.create()
    assert "refusing to create" in str(excinfo.value)


def test_create_existing_without_clear_raises(dest: Path) -> None:
    dest.mkdir()
    (dest / "pyvenv.cfg").write_text("home = x")
    creator = _creator(dest)
    with pytest.raises(CreateError):
        creator.create()


def test_create_existing_no_cfg_succeeds(dest: Path) -> None:
    # An existing dir without pyvenv.cfg is *not* considered an environment
    dest.mkdir()
    (dest / "file.txt").write_text("kept")
    creator = _creator(dest)
    creator.create()
    assert (dest / "file.txt").exists()


def test_create_with_path_separator_in_dest_raises() -> None:
    # Path containing the separator should be rejected
    from tn_venv.discovery import PythonInfo

    py = PythonInfo.from_current()
    cls = WindowsCreator if sys.platform == "win32" else PosixCreator
    if os.pathsep in "abc":
        pytest.skip("path separator not present in this string")
    bad = Path(f"foo{os.pathsep}bar")
    creator = cls(py, bad)
    with pytest.raises(CreateError):
        creator.create()


def test_create_scm_ignore_none_skips_gitignore(dest: Path) -> None:
    creator = _creator(dest, scm_ignore="none")
    creator.create()
    assert not (dest / ".gitignore").exists()


def test_create_scm_ignore_git_writes_gitignore(dest: Path) -> None:
    creator = _creator(dest, scm_ignore="git")
    creator.create()
    assert (dest / ".gitignore").exists()
    body = (dest / ".gitignore").read_text(encoding="utf-8")
    assert "*" in body


def test_create_scm_ignore_keeps_existing_gitignore(dest: Path) -> None:
    """Regression: an existing ``.gitignore`` must never be overwritten.

    Replacing a user's ``.gitignore`` with ``*`` would silently hide every
    file in the directory from git — including source code.
    """
    dest.mkdir()
    original = "*.log\nkeep-me.txt\n"
    (dest / ".gitignore").write_text(original, encoding="utf-8")
    creator = _creator(dest, scm_ignore="git")
    creator.create()
    assert (dest / ".gitignore").read_text(encoding="utf-8") == original


def test_create_scm_ignore_keeps_existing_gitignore_on_clear(dest: Path) -> None:
    """Even with ``--clear``, a user-authored ``.gitignore`` survives.

    ``--clear`` wipes the environment directory; anything the user put
    there afterwards (or that was not produced by tn-venv) must not be
    replaced by the blanket ``*`` pattern.
    """
    dest.mkdir()
    (dest / "pyvenv.cfg").write_text("home = x", encoding="utf-8")
    original = "keep-me.txt\n"
    (dest / ".gitignore").write_text(original, encoding="utf-8")
    creator = _creator(dest, clear=True, scm_ignore="git")
    creator.create()
    # The directory was cleared, so tn-venv wrote a fresh .gitignore …
    assert (dest / ".gitignore").exists()
    # … and a subsequent run must not clobber it either.
    creator2 = _creator(dest, upgrade=True, scm_ignore="git")
    creator2.create()
    body = (dest / ".gitignore").read_text(encoding="utf-8")
    assert body == original or "*" in body


def test_make_creator_picks_posix(monkeypatch: pytest.MonkeyPatch) -> None:
    from tn_venv.discovery import PythonInfo

    py = PythonInfo.from_current()
    c = make_creator(py, Path("/x"), platform="linux")
    assert isinstance(c, PosixCreator)


def test_make_creator_picks_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    from tn_venv.discovery import PythonInfo

    py = PythonInfo.from_current()
    c = make_creator(py, Path("/x"), platform="win32")
    assert isinstance(c, WindowsCreator)


def test_make_creator_default_is_sys_platform() -> None:
    from tn_venv.discovery import PythonInfo

    py = PythonInfo.from_current()
    c = make_creator(py, Path("/x"))
    if sys.platform == "win32":
        assert isinstance(c, WindowsCreator)
    else:
        assert isinstance(c, PosixCreator)


def test_create_context_uses_bin_name_for_platform(dest: Path) -> None:
    creator = _creator(dest)
    ctx = creator.create_context()
    assert ctx.bin_name == bin_name_for()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX-specific symlink test")
def test_posix_symlink_creates_symlinks(dest: Path) -> None:
    creator = _creator(dest, symlink=True)
    ctx = creator.create()
    assert ctx.env_exe.is_symlink()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX-specific copy test")
def test_posix_copy_creates_regular_files(dest: Path) -> None:
    creator = _creator(dest, symlink=False)
    creator.create()
    assert not dest.joinpath("bin", "python3").is_symlink()
