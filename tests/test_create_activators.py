"""Tests for tn_venv.create.activators."""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

import pytest

from tn_venv.create.activators import (
    DEFAULT_ACTIVATORS,
    BashActivator,
    BatchActivator,
    CShActivator,
    FishActivator,
    NushellActivator,
    PowerShellActivator,
    PythonActivator,
    available_activators,
    resolve_activators,
)
from tn_venv.create.activators.base import Activator
from tn_venv.create.context import CreatorContext
from tn_venv.discovery import PythonInfo
from tn_venv.errors import ActivateError, ConfigError


def _ctx(tmp_path: Path, **overrides) -> CreatorContext:
    py = PythonInfo.from_current()
    bin_name = "Scripts" if sys.platform == "win32" else "bin"
    kwargs = {
        "env_dir": tmp_path,
        "env_name": tmp_path.name,
        "prompt": "myproj",
        "python": py,
        "bin_path": tmp_path / bin_name,
        "lib_path": tmp_path / "lib" / "site-packages",
        "inc_path": tmp_path / "include",
        "cfg_path": tmp_path / "pyvenv.cfg",
        "env_exe": tmp_path
        / bin_name
        / ("python.exe" if sys.platform == "win32" else "python3"),
        "bin_name": bin_name,
    }
    kwargs.update(overrides)
    return CreatorContext(**kwargs)


def test_available_activators_contains_known() -> None:
    names = available_activators()
    assert "bash" in names
    assert "powershell" in names
    assert "fish" in names


def test_default_activators_matches_registry() -> None:
    assert set(DEFAULT_ACTIVATORS) == set(available_activators())


def test_resolve_activators_default_is_all() -> None:
    items = resolve_activators(None)
    assert {a.name for a in items} == set(available_activators())


def test_resolve_activators_explicit_default() -> None:
    items = resolve_activators(["default"])
    assert {a.name for a in items} == set(available_activators())


def test_resolve_activators_all_keyword() -> None:
    items = resolve_activators(["all"])
    assert {a.name for a in items} == set(available_activators())


def test_resolve_activators_substring() -> None:
    items = resolve_activators(["bash,fish"])
    names = {a.name for a in items}
    assert names == {"bash", "fish"}


def test_resolve_activators_negative_removes() -> None:
    items = resolve_activators(["-fish"])
    names = {a.name for a in items}
    assert "fish" not in names
    assert "bash" in names


def test_resolve_activators_all_minus_exclusion() -> None:
    items = resolve_activators(["all,-fish"])
    names = {a.name for a in items}
    assert names == set(available_activators()) - {"fish"}


def test_resolve_activators_default_minus_exclusion() -> None:
    items = resolve_activators(["default,-fish"])
    names = {a.name for a in items}
    assert names == set(available_activators()) - {"fish"}


def test_resolve_activators_all_minus_multiple_exclusions() -> None:
    items = resolve_activators(["all,-bash,-fish"])
    names = {a.name for a in items}
    assert "bash" not in names
    assert "fish" not in names
    assert "powershell" in names


def test_resolve_activators_mixed_pseudo_and_bare_raises() -> None:
    with pytest.raises(ConfigError):
        resolve_activators(["all,bash"])
    with pytest.raises(ConfigError):
        resolve_activators(["default,fish"])


def test_resolve_activators_unknown_raises() -> None:
    with pytest.raises(ConfigError):
        resolve_activators(["bogus"])


def test_resolve_activators_instances_have_templates() -> None:
    items = resolve_activators(["bash"])
    assert all(isinstance(a, Activator) for a in items)
    assert all(a.templates for a in items)


# -- per-activator generation --------------------------------------------------


@pytest.mark.parametrize(
    "activator_cls, file_name",
    [
        (BashActivator, "activate"),
        (CShActivator, "activate.csh"),
        (FishActivator, "activate.fish"),
        (NushellActivator, "activate.nu"),
        (PowerShellActivator, "Activate.ps1"),
        (PythonActivator, "activate_this.py"),
    ],
)
def test_activator_generates_file(
    tmp_path: Path, activator_cls: type[Activator], file_name: str
) -> None:
    ctx = _ctx(tmp_path)
    written = activator_cls().generate(ctx)
    assert written
    target = ctx.bin_path / file_name
    assert target.exists()
    assert "__VENV_" not in target.read_text(encoding="utf-8")


def test_bash_activator_substitutes_prompt(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path)
    BashActivator().generate(ctx)
    body = (ctx.bin_path / "activate").read_text(encoding="utf-8")
    assert "myproj" in body
    # The env dir is substituted as the VIRTUAL_ENV value; whether it
    # gets quoted depends on shlex.quote rules (e.g. drive-letter paths
    # on Windows aren't quoted). Just make sure the placeholders are gone.
    assert "__VENV_DIR_SH__" not in body
    assert "__VENV_BIN_PATH_SH__" not in body
    assert "__VENV_PROMPT__" not in body


# -- shell-injection regressions ----------------------------------------------


#: A prompt that closes the surrounding double quote and appends a command.
INJECTION_PROMPTS = [
    'x"; rm -rf / #',
    "x'; touch /tmp/pwned; #",
    "x$(whoami)",
    "x`whoami`",
    "x\\",
]


#: Payloads that try to break out of a quoted string.
INJECTION_PROMPTS = [
    'x"; rm -rf / #',
    "x'; touch /tmp/pwned; #",
    "x$(whoami)",
    "x`whoami`",
    "x\\",
    '$IFS',
]


#: Which escape helper each activator uses for the prompt value.
_ESCAPERS = {
    BashActivator: Activator._escape_double_quoted,
    CShActivator: Activator._escape_csh_double_quoted,
    FishActivator: Activator._escape_double_quoted,
    NushellActivator: Activator._escape_nu_string,
    PowerShellActivator: Activator._escape_ps_double_quoted,
    PythonActivator: Activator._escape_python_string,
}

#: The characters each shell actually interprets inside a double-quoted
#: string.  Only these have to be escaped; a literal ``$`` in a Python
#: string or a literal backtick in Nushell is harmless.
_EXPECTED_ESCAPES = {
    BashActivator: ('"', "\\", "$", "`"),
    CShActivator: ('"', "\\", "$", "`"),
    FishActivator: ('"', "\\", "$", "`"),
    NushellActivator: ('"', "\\", "$"),
    PowerShellActivator: ('"', "`", "$"),
    PythonActivator: ('"', "\\"),
}


@pytest.mark.parametrize(
    "activator_cls, file_name",
    [
        (BashActivator, "activate"),
        (CShActivator, "activate.csh"),
        (FishActivator, "activate.fish"),
        (NushellActivator, "activate.nu"),
        (PowerShellActivator, "Activate.ps1"),
        (PythonActivator, "activate_this.py"),
    ],
)
@pytest.mark.parametrize("prompt", INJECTION_PROMPTS)
def test_activator_escapes_prompt(
    tmp_path: Path, activator_cls: type[Activator], file_name: str, prompt: str
) -> None:
    """Regression: a prompt must never break out of its quoted context.

    The activation scripts interpolate the prompt into a shell command.
    An unescaped ``"`` used to terminate the string early, so the rest of
    the line was executed by the shell when the script was sourced.

    The check is that the *escaped* form of the payload is what lands in
    the script — i.e. the escaping was actually applied.
    """
    ctx = _ctx(tmp_path, prompt=prompt)
    activator_cls().generate(ctx)
    body = (ctx.bin_path / file_name).read_text(encoding="utf-8")

    escaped = _ESCAPERS[activator_cls](prompt)
    assert escaped in body, (
        f"{activator_cls.__name__} did not escape the prompt: "
        f"expected {escaped!r} in {file_name}"
    )
    # Characters this shell actually interprets must have been escaped.
    for char in _EXPECTED_ESCAPES[activator_cls]:
        if char in prompt:
            assert escaped != prompt, (
                f"{activator_cls.__name__} left {char!r} unescaped"
            )


def test_bash_activator_escapes_double_quote(tmp_path: Path) -> None:
    """The double quote must be backslash-escaped in the bash script."""
    ctx = _ctx(tmp_path, prompt='x"; rm -rf / #')
    BashActivator().generate(ctx)
    body = (ctx.bin_path / "activate").read_text(encoding="utf-8")
    assert '\\"' in body
    # The payload must not appear with an *unescaped* quote in front of it.
    assert 'x"; rm -rf' not in body


def test_csh_activator_escapes_backtick(tmp_path: Path) -> None:
    """csh performs command substitution with backticks inside double quotes."""
    ctx = _ctx(tmp_path, prompt="x`whoami`")
    CShActivator().generate(ctx)
    body = (ctx.bin_path / "activate.csh").read_text(encoding="utf-8")
    assert "\\`" in body
    assert "x`whoami`" not in body


def test_powershell_activator_escapes_dollar(tmp_path: Path) -> None:
    """In PowerShell a ``$`` starts a variable reference."""
    ctx = _ctx(tmp_path, prompt="$env:PATH")
    PowerShellActivator().generate(ctx)
    body = (ctx.bin_path / "Activate.ps1").read_text(encoding="utf-8")
    assert "`$" in body
    assert '"$env:PATH' not in body


def test_python_activator_escapes_prompt_for_python(tmp_path: Path) -> None:
    """The generated ``activate_this.py`` must stay valid Python."""
    ctx = _ctx(tmp_path, prompt='x"; import os; os.system("boom") #')
    PythonActivator().generate(ctx)
    target = ctx.bin_path / "activate_this.py"
    body = target.read_text(encoding="utf-8")
    compile(body, str(target), "exec")  # must not raise SyntaxError


def test_activator_keeps_plain_prompt_readable(tmp_path: Path) -> None:
    """Escaping must not add stray quotes to an ordinary prompt."""
    ctx = _ctx(tmp_path, prompt="my-project")
    BashActivator().generate(ctx)
    body = (ctx.bin_path / "activate").read_text(encoding="utf-8")
    assert 'VIRTUAL_ENV_PROMPT="(my-project) "' in body
    assert "'my-project'" not in body


def test_powershell_activator_keeps_plain_prompt_readable(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, prompt="my-project")
    PowerShellActivator().generate(ctx)
    body = (ctx.bin_path / "Activate.ps1").read_text(encoding="utf-8")
    assert '"(my-project) "' in body
    assert "`$" not in body


def test_bash_activator_escapes_prompt_for_shell(tmp_path: Path) -> None:
    """The bash script must not contain an unescaped closing quote."""
    ctx = _ctx(tmp_path, prompt='x"; rm -rf / #')
    BashActivator().generate(ctx)
    body = (ctx.bin_path / "activate").read_text(encoding="utf-8")
    for line in body.splitlines():
        if "VIRTUAL_ENV_PROMPT=" in line and "_OLD" not in line:
            assert '\\"' in line, f"quote not escaped: {line!r}"


def test_python_activator_escapes_prompt_for_python(tmp_path: Path) -> None:
    """The generated ``activate_this.py`` must stay valid Python."""
    ctx = _ctx(tmp_path, prompt='x"; import os; os.system("boom") #')
    PythonActivator().generate(ctx)
    target = ctx.bin_path / "activate_this.py"
    body = target.read_text(encoding="utf-8")
    compile(body, str(target), "exec")  # must not raise SyntaxError


def test_activator_keeps_plain_prompt_readable(tmp_path: Path) -> None:
    """Escaping must not add stray quotes to an ordinary prompt."""
    ctx = _ctx(tmp_path, prompt="my-project")
    BashActivator().generate(ctx)
    body = (ctx.bin_path / "activate").read_text(encoding="utf-8")
    assert 'VIRTUAL_ENV_PROMPT="(my-project) "' in body
    assert "'my-project'" not in body


@pytest.mark.parametrize(
    "activator_cls, file_name",
    [
        (BashActivator, "activate"),
        (CShActivator, "activate.csh"),
        (FishActivator, "activate.fish"),
        (NushellActivator, "activate.nu"),
        (PowerShellActivator, "Activate.ps1"),
        (PythonActivator, "activate_this.py"),
    ],
)
def test_activator_leaves_no_unsubstituted_placeholder(
    tmp_path: Path, activator_cls: type[Activator], file_name: str
) -> None:
    ctx = _ctx(tmp_path, prompt='we"ird')
    activator_cls().generate(ctx)
    body = (ctx.bin_path / file_name).read_text(encoding="utf-8")
    assert "__VENV_" not in body


def test_powershell_activator_substitutes_prompt(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path)
    PowerShellActivator().generate(ctx)
    body = (ctx.bin_path / "Activate.ps1").read_text(encoding="utf-8")
    assert "myproj" in body


def test_batch_activator_only_on_nt(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path)
    activator = BatchActivator()
    if os.name == "nt":
        written = activator.generate(ctx)
        assert written
        assert (ctx.bin_path / "activate.bat").exists()
    else:
        assert activator.generate(ctx) == []


def test_bash_script_is_executable_on_posix(tmp_path: Path) -> None:
    if sys.platform == "win32":
        pytest.skip("POSIX only")
    ctx = _ctx(tmp_path)
    BashActivator().generate(ctx)
    target = ctx.bin_path / "activate"
    assert target.stat().st_mode & stat.S_IXUSR


def test_python_activator_substitutes_lib_rel(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path)
    PythonActivator().generate(ctx)
    body = (ctx.bin_path / "activate_this.py").read_text(encoding="utf-8")
    # The site-packages relative path must be substituted in
    assert "__VENV_LIB_REL__" not in body


def test_batch_activator_uses_crlf(tmp_path: Path) -> None:
    if os.name != "nt":
        pytest.skip("batch is only generated on Windows")
    ctx = _ctx(tmp_path)
    BatchActivator().generate(ctx)
    raw = (ctx.bin_path / "activate.bat").read_bytes()
    assert b"\r\n" in raw


def test_activator_rejects_unsubstituted_placeholders(tmp_path: Path) -> None:
    # A bogus placeholder in the template would leak through to the file.
    # Use a subclass that injects one.
    class BadActivator(Activator):
        name = "bad"
        templates = {"bad.sh": "echo __VENV_FOO__"}

    ctx = _ctx(tmp_path)
    with pytest.raises(ActivateError):
        BadActivator().generate(ctx)
