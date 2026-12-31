"""Activation script generation framework."""

from __future__ import annotations

import os
import shlex
from pathlib import Path

from ...errors import ActivateError
from ...util.path import write_text
from ..context import CreatorContext


class Activator:
    """Base class for activation-script generators.

    Subclasses define ``name`` and ``templates``: a mapping of output file
    name → template text using ``__VENV_*__`` placeholders.
    """

    name: str = ""
    templates: dict[str, str] = {}
    #: file names (relative to bin dir) that should be chmod +x on POSIX
    executable_names: tuple[str, ...] = ()

    def supports(self, ctx: CreatorContext) -> bool:
        """Whether this activator makes sense for the environment."""
        return True

    # -- placeholder substitution ------------------------------------------
    def replacements(self, ctx: CreatorContext) -> dict[str, str]:
        env_dir = ctx.env_var_dir()
        bin_name = ctx.bin_name
        exe = str(ctx.env_exe)
        prompt = ctx.prompt
        return {
            "__VENV_DIR__": env_dir,
            "__VENV_NAME__": ctx.env_name,
            "__VENV_PROMPT__": prompt,
            "__VENV_BIN_NAME__": bin_name,
            "__VENV_BIN_NAME_SLASH__": bin_name.replace(os.sep, "/"),
            "__VENV_PYTHON__": exe,
            "__VENV_DIR_SH__": self._sh_quote(self._posix_path(env_dir)),
            "__VENV_BIN_PATH_SH__": self._sh_quote(
                self._posix_path(env_dir) + "/" + bin_name.replace(os.sep, "/")
            ),
            "__VENV_PROMPT_SH__": self._sh_quote(prompt),
            "__VENV_DIR_PS__": self._ps_quote(env_dir),
            "__VENV_PROMPT_PS__": self._ps_quote(prompt),
            "__VENV_DIR_FISH__": self._fish_quote(env_dir),
            "__VENV_PROMPT_FISH__": self._fish_quote(prompt),
            # Escaped forms for values that are substituted *inside* an
            # existing quoted string.  Using the fully-quoted variants
            # (``_SH__`` etc.) there would insert the surrounding quotes a
            # second time and show up in the prompt.
            "__VENV_PROMPT_ESC__": self._escape_double_quoted(prompt),
            "__VENV_NAME_ESC__": self._escape_double_quoted(ctx.env_name),
            "__VENV_DIR_ESC__": self._escape_double_quoted(env_dir),
            "__VENV_PROMPT_CSH__": self._escape_csh_double_quoted(prompt),
            "__VENV_NAME_CSH__": self._escape_csh_double_quoted(ctx.env_name),
            "__VENV_DIR_CSH__": self._escape_csh_double_quoted(env_dir),
            "__VENV_PROMPT_NU__": self._escape_nu_string(prompt),
            "__VENV_DIR_NU__": self._escape_nu_raw_string(env_dir),
            "__VENV_PROMPT_BAT__": self._escape_batch(prompt),
            "__VENV_DIR_BAT__": self._escape_batch(env_dir),
            "__VENV_PROMPT_PY__": self._escape_python_string(prompt),
            "__VENV_PROMPT_PS_ESC__": self._escape_ps_double_quoted(prompt),
        }

    @staticmethod
    def _posix_path(p: str) -> str:
        # git-bash / msys cope best with forward slashes
        return p.replace("\\", "/") if os.name == "nt" else p

    @staticmethod
    def _sh_quote(s: str) -> str:
        return shlex.quote(s)

    @staticmethod
    def _ps_quote(s: str) -> str:
        return "'" + s.replace("'", "''") + "'"

    @staticmethod
    def _fish_quote(s: str) -> str:
        return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"

    @staticmethod
    def _escape_double_quoted(s: str) -> str:
        """Escape *s* for use inside a POSIX/PowerShell double-quoted string.

        Only the characters that can break out of the double-quoted
        context or change its meaning are escaped: ``\\``, ``"``, ``$``
        and the backtick.  The surrounding quotes are *not* added — the
        template already provides them.

        Without this, a prompt such as ``x"; rm -rf / #`` would terminate
        the string early and the rest of the line would be executed by the
        shell when the activation script is sourced.
        """
        out = s.replace("\\", "\\\\")
        out = out.replace('"', '\\"')
        out = out.replace("$", "\\$")
        out = out.replace("`", "\\`")
        return out

    @staticmethod
    def _escape_csh_double_quoted(s: str) -> str:
        """Escape *s* for use inside a csh/tcsh double-quoted string.

        csh performs command substitution with backticks *and* expands
        ``$var`` inside double quotes, so both have to be neutralised.
        Backslash is the escape character.
        """
        out = s.replace("\\", "\\\\")
        out = out.replace('"', '\\"')
        out = out.replace("$", "\\$")
        out = out.replace("`", "\\`")
        return out

    @staticmethod
    def _escape_ps_double_quoted(s: str) -> str:
        """Escape *s* for use inside a PowerShell double-quoted string.

        PowerShell uses the backtick as its escape character — a
        backslash is a literal backslash.  ``$`` starts a variable
        reference and ``"`` ends the string.
        """
        out = s.replace("`", "``")
        out = out.replace('"', '`"')
        out = out.replace("$", "`$")
        return out

    @staticmethod
    def _escape_nu_string(s: str) -> str:
        """Escape *s* for use inside a Nushell double-quoted string."""
        out = s.replace("\\", "\\\\")
        out = out.replace('"', '\\"')
        out = out.replace("$", "\\$")
        return out

    @staticmethod
    def _escape_nu_raw_string(s: str) -> str:
        """Escape *s* for use inside a Nushell ``r#'...'#`` raw string.

        The raw string is terminated by ``'#``; a lone ``#`` is harmless,
        but a ``'#`` sequence would end it early.
        """
        return s.replace("'#", "'\\#")

    @staticmethod
    def _escape_batch(s: str) -> str:
        """Escape *s* for use inside a cmd.exe ``set "VAR=value"`` command.

        ``%`` introduces an environment-variable expansion and ``"`` would
        terminate the quoted value, so both have to be neutralised.
        """
        out = s.replace("%", "%%")
        out = out.replace('"', '""')
        out = out.replace("!", "^!")
        return out

    @staticmethod
    def _escape_python_string(s: str) -> str:
        """Escape *s* for use inside a Python string literal."""
        out = s.replace("\\", "\\\\")
        out = out.replace('"', '\\"')
        out = out.replace("\n", "\\n")
        out = out.replace("\r", "\\r")
        return out

    # -- generation ------------------------------------------------------------
    def generate(self, ctx: CreatorContext) -> list[Path]:
        if not self.supports(ctx):
            return []
        repl = self.replacements(ctx)
        written: list[Path] = []
        for file_name, template in self.templates.items():
            text = template
            for key, value in repl.items():
                text = text.replace(key, value)
            if "__VENV_" in text:
                raise ActivateError(
                    f"{self.name}: unsubstituted placeholder in {file_name}"
                )
            dest = ctx.bin_path / file_name
            newline = "\r\n" if file_name.endswith(".bat") else "\n"
            executable = os.name != "nt" and file_name in self.executable_names
            write_text(dest, text, executable=executable, newline=newline)
            written.append(dest)
        return written
