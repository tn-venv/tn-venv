# Changelog

All notable changes to tn-venv are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.4.0] — 2027-01-01

### Fixed
- **`--clear` no longer deletes a directory that is not a virtual
  environment.** Previously the destination was removed unconditionally, so
  `tn-venv . --clear` inside a source checkout silently deleted the
  project. Clearing now requires a `pyvenv.cfg`; any other non-empty
  directory is refused with an error that lists what was found. An empty
  directory is still accepted.
- **Creation refuses filesystem roots and the user's home directory.**
  `tn-venv C:\` and `tn-venv ~` now fail immediately with an explanatory
  message instead of writing an environment into a system location.
- **An existing `.gitignore` is no longer overwritten.** With the default
  `--scm-ignore git`, tn-venv used to replace the destination's
  `.gitignore` with a blanket `*`, which silently hid every file in that
  directory from git — including source code. The file is now created only
  when it does not already exist.
- **`--pip`, `--setuptools` and `--wheel` no longer swallow the
  destination.** `tn-venv --pip myenv` parsed `myenv` as a pip version and
  created the environment in the default `.venv` instead. A value that does
  not look like a version is now treated as the positional destination;
  real versions keep working (`--pip 24.0`), as does the explicit
  `--pip=24.0` form.
- **The documented `--activators -fish` exclusion syntax works again.**
  argparse rejected the leading `-` with "expected one argument"; the
  argument list is now normalised before parsing, so both
  `--activators -fish` and `--activators=-fish` work.
- **The `with` config key is honoured.** `with = ["requests"]` in
  `pyproject.toml` / `tn-venv.ini` was silently discarded because the
  option's destination is `seed_packages`. The key now maps correctly;
  `packages` and `seed-packages` are accepted as aliases.
- **Unknown config keys that are a typo away from a real option now warn.**
  The warning names the file, the offending key, and the closest match.
  Genuinely foreign keys (a `[tool.black]` section, say) stay silent.
- **`pyvenv.cfg`'s `home` key points at the directory that actually
  contains the base executable.** It used to point at a sibling directory
  that merely shared a version prefix (uv keeps `cpython-3.14` and
  `cpython-3.14.7` side by side). Because CPython's `site` module derives
  `sys.base_prefix` from `home`, the previous value could point at the
  wrong installation.
- **The `command` recorded in `pyvenv.cfg` reflects the real invocation.**
  It was built from `sys.argv`, so a programmatic call
  (`tn_venv.cli_run([...])`, `create_venv(...)`) recorded the *host*
  program's arguments — potentially including secrets — instead of
  tn-venv's own.
- **Activation scripts escape the prompt before writing it out.** The
  prompt was interpolated into the generated shell scripts verbatim, so a
  value containing a double quote could close the surrounding string and
  let the remainder of the line run as a command when the script was
  sourced. Each shell now gets the escaping it actually needs — POSIX
  shells escape `"`, `\`, `$` and `` ` ``; csh additionally escapes the
  backtick it expands inside double quotes; PowerShell uses its own
  backtick rules; cmd.exe escapes `%`; and `activate_this.py` escapes the
  Python string literal. An ordinary prompt is still displayed unchanged,
  without stray quotes.
- **Passwords embedded in a URL are redacted in the recorded command.**
  `tn-venv --with git+https://user:token@host/…` wrote the token verbatim
  into `pyvenv.cfg`, where it outlived the shell session. The password is
  now replaced with `***`.
- **A lock file that cannot be created fails fast.** When the destination
  is not writable, creation used to spin for the full 120-second timeout
  and then report a confusing "timed out waiting for lock". It now fails
  immediately with a message naming the path.
- **`--dry-run` no longer prints internal bookkeeping fields**
  (`command`, `config_file`).
- The discovery sort order now matches its documented intent: the newest
  version wins, and among equally new candidates the interpreter that is
  already running is preferred.
- `shutil.rmtree` is called with `onexc=` on Python ≥ 3.12, avoiding the
  deprecated `onerror=` argument.

### Added
- `--clear` and destination validation now have dedicated regression tests
  covering source-directory protection, root/home refusal, and empty
  directories.
- Regression tests for prompt escaping across every activation script
  (bash, csh, fish, Nushell, PowerShell and `activate_this.py`), and for
  the redaction of URL credentials in the recorded command.
- Per-shell escaping helpers on the activator base class
  (`_escape_double_quoted`, `_escape_csh_double_quoted`,
  `_escape_ps_double_quoted`, `_escape_nu_string`, `_escape_nu_raw_string`,
  `_escape_batch`, `_escape_python_string`).
- A "Safety rails" section in `README.md` listing every destructive-action
  guard.
- The test suite runs on Windows and macOS in CI, not just Linux. The
  Windows creator, the PEP 514 registry and `py` launcher providers, and
  the VT-processing code are a large part of the codebase and were
  previously never exercised by CI.
- `OptionSpec.config_aliases` / `OptionSpec.config_keys` so an option can
  declare additional config-file spellings.

### Changed
- Delete ``Ships `pip`, `setuptools`, `wheel` after creation`` field in `READNE.md`.
- The mypy CI job creates its environment with `python -m venv` instead of
  with tn-venv — the tool under test should not be responsible for the
  environment the type check runs in.

## [1.3.0] — 2026-12-12

### Changed
- Change main repo to [`tn-venv/tn-venv`](https://github.com/tn-venv/tn-venv).
- Change main docs url to [`tn-venv.github.io/tn-venv`](https://tn-venv.github.io/tn-venv).

## [1.2.0] — 2026-12-05

### Added
- Add `.vscode/launch.json`.
- Add `__version__` variable in `scripts/fetch_shields_badges.py`.
- Add `tn-venv-create-activate` into the **Official Authorized** field in `docs/plugins/community.md`.
- Add main logo `logo.png`.
- Add Discord Server link in `README.md`, `docs/index.md`.

### Changed
- Changed donate link to `https://ko-fi.com/aiwonderland_github` in `README.md`, `docs/index.md`.
- `SECURITY.md` and `docs/development/security.md` now directs vulnerability reports to GitHub Security
  Advisories (private vulnerability reporting) as the primary channel,
  with `security@tokenoodle.com` as an alternative, and notes that the
  advisory is published publicly once a fix is released.

### Fixed
- Add `docs*` and `scripts*` to exclude list in `[tool.setuptools.packages.find]` exclude pattern.

### Removed
- Removed `docs/_static/PayPalDonate.svg`.

## [1.1.0] — 2026-10-16

### Added
- `tn-venv --list-plugins` flag. Loads every plugin via the same
  discovery path as `run_session` (built-ins + entry points +
  `TN_VENV_PLUGINS`) and prints a table of plugin name, registered
  hooks, and provenance. Hookless plugins (CLI shims, subcommand
  installers, …) appear as `(no hooks)` so they are not silently
  invisible.
- `HookName.HELP_EPILOG` hook. Plugins can now append text to
  `tn-venv --help` output via a public hook instead of monkey-
  patching `argparse`. The listener takes no arguments and returns
  a string; tn-venv appends it after an auto-generated `Plugins:`
  block. Plugins are loaded eagerly by :func:`cli_run` so a plugin
  that wraps ``tn_venv.cli.cli_run`` (e.g. ``tn-venv-gui`` installing
  its ``gui`` subcommand) gets a chance to intercept argv like
  ``tn-venv gui --help`` before argparse sees the help flag.
- `PluginSource` dataclass exported from `tn_venv.plugins`. Every
  loaded plugin instance now carries a `_tn_venv_source` attribute
  describing where it came from (`built-in`,
  `entry-point: NAME=SPEC`, or `env: TN_VENV_PLUGINS`).
  `--list-plugins` consumes this; the attribute is private but the
  dataclass is part of the public API for callers who want to
  introspect plugins programmatically.

### Changed
- The plugin loader is now invoked **eagerly** at the top of
  `tn_venv.cli.cli_run` rather than lazily on `--help`.
  Plugins that replace ``tn_venv.cli.cli_run`` (e.g. the
  ``tn-venv-gui`` package installing its ``gui`` subcommand) now
  intercept argv like ``tn-venv gui --help`` on the very first
  invocation that triggers plugin loading. The lazy ``--help`
  trigger (via ``format_help``) is still in place as a belt-and-
  braces fallback for hosts that print help without going
  through ``cli_run``.
- ``main()`` looks up ``cli_run`` on its own module at call time
  instead of binding the name at definition time, so the
  console-script entry point picks up a plugin's monkey-patch
  even when ``main`` was imported before the patch was applied.

### Fixed
- ``tn-venv gui --help`` printed the full tn-venv help instead of
  the GUI subcommand's help. The cli_run monkey-patch installed
  by the plugin only ran on the *next* invocation, so argparse
  saw ``--help`` first and short-circuited before the wrapper
  could dispatch. Fixed by capturing the original ``cli_run``
  reference at the top of ``cli_run`` and re-invoking through
  the (now-patched) module attribute when the plugin has
  replaced the function.

- Plugin loader dropped every plugin past the first one. A module that
  declared `PLUGINS = [A, B, C]` only ever loaded `A`; the same bug
  affected comma-separated entries in `TN_VENV_PLUGINS` and
  entry points that pointed at modules rather than classes. The
  loader now returns `list[Plugin]` from every code path
  (`_from_module_attr`, `_from_entry_point`, `_resolve_target`) and
  propagates them up to `load_plugins`.
- `vars()` scan picked the first `Plugin` subclass it found, so a
  module that defined `class _Base(Plugin)` followed by
  `class Concrete(_Base)` loaded the empty-named base class instead
  of the concrete one — a silent no-op that hid user plugins.
  The scan now skips classes whose `name` is empty (the convention
  for abstract / helper bases) and exposes a dedicated
  `_scan_module_for_plugins` helper for the rule.
- Replaced `:class:`~tn_venv.…`` cross-references in
  `docs/guide/plugins.md` and `docs/development/architecture.md`
  with plain inline code. The docs site does not configure
  `sphinx.ext.autodoc`, so the references previously rendered as
  literal `<code>~tn_venv.…</code>` (with the leading tilde) and
  provided no linkability.

### Docs

- Moved the full plugin reference from a single page into a new
  `docs/plugins/` directory. `docs/guide/plugins.md` is now a
  navigation pointer; the authoritative reference lives at
  :doc:`plugins/index`.
- New pages under `docs/plugins/`: `index` (overview, public API
  table, when-to-use, versioning policy), `quickstart` (minimal
  end-to-end "write your first plugin" recipe, including the
  `pyproject.toml` entry-point snippet), `discovery` (built-ins /
  entry points / `TN_VENV_PLUGINS`, deduplication rules, failure
  isolation, programmatic use, edge cases), `hooks` (full reference
  for all six hooks — the five lifecycle hooks plus `HELP_EPILOG` —
  with `ctx.data` keys populated per stage, listener signatures,
  priority, fault isolation, recipes), `authoring` (the full
  `Plugin` / `HookRegistry` / `HookContext` / `PluginSource` API,
  including introspected members used by `--list-plugins`),
  `cli-integration` (`--list-plugins`, `HELP_EPILOG`, adding a CLI
  subcommand, the cli-run monkey-patch contract), `reference`
  (one-screen API table for everything in `tn_venv.plugins`).
- Slimmed plugin mentions in the rest of the docs to one-line
  references pointing at `docs/plugins/`:
  `docs/reference/python-api.md` (Plugin system section now lists
  the public symbols and links to the reference),
  `docs/reference/cli.md` (`--list-plugins` now points at the new
  CLI-integration page), `docs/reference/environment-variables.md`
  (`TN_VENV_PLUGINS` row now points at `docs/plugins/index`),
  `docs/development/extending.md` (the existing redirect at the top
  now points at `../plugins/...` instead of `../guide/plugins`).
- New plugin-registry page at `docs/plugins/community.md`.
  Plugin authors add their row by opening a PR; the four
  ratings (Maintenance / Stability / Documentation / Adoption,
  each 1-5 stars), the tier badge (Bronze / Silver / Gold /
  Platinum, derived from the average), the *Official Authorized*
  flag (granted only by the tn-venv team), and the last-reviewed
  date are filled in by the maintainers after merge. Shields.io
  badge URLs for every rating dimension are documented and the
  page also lays out the *Plugin of the Month*, *Rising Plugin*,
  and *Most Discussed* slots that will be filled in by the
  November 2026 monthly cycle. The `tn-venv-gui` row ships at
  Tier 4 (Platinum) with Official Authorized status; all
  subsequent rows must be added by maintainers, not by the
  plugin authors themselves.
- `docs/development/architecture.md` Plugin hooks section updated
  for the eager plugin load (see the [Changed] section above).
- `docs/guide/plugins.md` updated cross-reference (`{ref}`target)
  renamed `help-epilog-hook` to `help-epilog` to match the
  labelled section anchor.

## [1.0.0] — 2026-10-05

### Added
- Plugin system under `tn_venv.plugins`: a `Plugin` base class, a
  priority-ordered `HookRegistry`, and a `load_plugins` loader that
  combines built-in plugins, third-party entry points in the
  `tn_venv.plugins` group, and the `TN_VENV_PLUGINS` environment
  variable. Five lifecycle hooks are emitted by `run_session`:
  `session_start`, `pre_create`, `post_activators`, `post_seed`,
  `session_end`.
- Built-in `VersionStampPlugin`: appends `tn-venv-version = <version>`
  to `pyvenv.cfg` after the activation scripts have been generated.
  Doubles as the worked example in the new `docs/guide/plugins.md`.
- `docs/guide/plugins.md` — user-facing tutorial covering discovery,
  hook semantics, and writing a plugin. The architecture and
  environment-variables references were updated to point at it.

### Fixed
- Fix the import for the `Plugin` class referenced in type annotations within the 
file `tn_venv/plugins/registry.py`. Change its import source from the 
`tn_venv.plugins.builtin`  module back to the original `tn_venv.plugins.api` module.

## [0.2.0] — 2026-10-02

### Added
- Add alias `TNError` back to public API.
- [mypy](https://mypy-lang.org/) static type checking, running alongside
  pyrefly: `[tool.mypy]` configuration in `pyproject.toml`, a
  `mypy-typecheck` GitHub Actions workflow, and `.mypy_cache/` added to
  `.gitignore`.
- pyrefly `project-excludes` covering `.venv`, `.github`, build outputs,
  `__pycache__`, and tests.
- [pyrefly](https://pyrefly.org/) static type checking: `[tool.pyrefly]`
  configuration in `pyproject.toml` and a `pyrefly-typecheck` GitHub
  Actions workflow.
- `CONTRIBUTORS` file listing core contributors.
  Closes [#2](https://github.com/tn-venv/tn-venv/issues/2).
- Version stamp (`Version: 1.0`) in `License.txt`.
- Full documentation site under `docs/` (Sphinx + MyST): user guide, CLI /
  env-var / config-file references, architecture and extension manuals,
  published to GitHub Pages.
- Expanded test suite: per-module coverage for discovery providers,
  creators, activators, seeder, config, and utilities.

### Changed
- The cmd.exe activation script (`activate.bat`) now carries a
  `rem generated by tn-venv` header comment.
- Rename ``TNError`` to ``TnVenvError``. The old name remains importable
  as a backwards-compatible alias.

### Fixed
- Fixes [#6](https://github.com/tn-venv/tn-venv/issues/6).
- Fixes [#7](https://github.com/tn-venv/tn-venv/issues/7).
- Fixes [#4](https://github.com/tn-venv/tn-venv/issues/4).
- Fixes [#5](https://github.com/tn-venv/tn-venv/issues/5).
  For the time being, comment out this constant.
- `Options.from_mapping` normalises explicit `None` values for list options
  (`python`, `extra_search_dir`, `seed_packages`, `requirements`,
  `activators`) to empty lists *before* filtering; previously the
  normalisation loop was dead code and could never run.
  Fixes [#8](https://github.com/tn-venv/tn-venv/issues/8).
- Fixes [#9](https://github.com/tn-venv/tn-venv/issues/9).
- Type errors reported by pyrefly and mypy in the discovery providers:
  `winreg` attribute access in `windows_registry`, and the
  `subprocess.run` overload, possibly-unbound variable, and regex
  match-group accesses in `py_launcher`.
- Type errors reported by mypy in `cli`, `report`, and
  `discovery.python_info`.
- Type errors reported by pyrefly in `cli` and `report`.
- Correct the `--dry-run` example output in the configuration guide.
  Fixes [#1](https://github.com/tn-venv/tn-venv/issues/1).
- Documentation build configuration (`docs/conf.py`,
  `docs/requirements.txt`).
- Contact email in `SECURITY.md`.

### Removed
- Unused import `dataclasses.field` in `tn_venv/config/spec.py`.

## [0.1.0] — 2026-09-12

Initial public release.

### Added
- One-command creation: bare `tn-venv` builds `./.venv` with pip installed.
- Interpreter discovery from PATH, the Windows registry (PEP 514), the `py`
  launcher (PEP 397), uv-managed installs, and pyenv; `-p` accepts paths,
  versions (`3.12`), command names, and implementation specs (`pypy3.10`).
- Platform-native creators: Windows copies `venvlauncher` redirectors with
  a real-binary + DLL fallback; POSIX symlinks with copy fallback.
- Seeding via `ensurepip`, with pip pinning (`--pip 24.0`), index upgrades
  (`--upgrade-pip`), `setuptools`/`wheel`, `--with PKG` and `-r FILE`
  installation at creation time, `--extra-search-dir`, and `--offline`.
- Activation scripts for bash/zsh, cmd.exe, PowerShell, fish, csh/tcsh,
  Nushell, plus `activate_this.py`.
- Layered configuration: CLI flags > `TN_VENV_*` environment variables >
  config files (`pyproject.toml`, `tn-venv.ini`, `.tn-venv.toml`,
  `setup.cfg`) > defaults; `--dry-run` to inspect the result.
- `--clear` / `--upgrade` lifecycle management with an inter-process file
  lock (stale-lock reclamation included).
- Python API: `tn_venv.create_venv()` and `tn_venv.cli_run()`.
