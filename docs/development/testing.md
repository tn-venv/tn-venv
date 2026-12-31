# Testing

## Running the suite

```console
$ python -m pytest
```

The suite lives in `tests/`, one module per source module:

| Test module | Covers |
|---|---|
| `test_cli.py` | parsing, `--dry-run`, `--list-pythons`, `--list-plugins`, `--help` plugin block, exit codes |
| `test_config_spec.py` | option specs and value coercion |
| `test_config_loader.py` | TOML/INI/env loading, discovery order, precedence |
| `test_discovery.py` | spec grammar, `discover()` paths |
| `test_discovery_providers.py` | PATH/registry/launcher/uv/pyenv providers |
| `test_discovery_python_info.py` | probing, caching, spec matching |
| `test_create_context.py` | the `CreatorContext` contract |
| `test_create_creator.py` | Windows/POSIX creators, pyvenv.cfg, clear/upgrade |
| `test_create_activators.py` | every template, quoting, placeholder leaks |
| `test_seed.py` | seeder command construction (subprocesses mocked) |
| `test_session_options.py` | `Options` validation and derived properties |
| `test_create_venv.py` | end-to-end creation, isolation checks |
| `test_plugins.py`, `test_plugins_builtin.py` | plugin registry, loader, pipeline hooks, and the built-in `VersionStampPlugin` |
| `test_errors.py`, `test_report.py` | exception text, leveled output |
| `test_util_lock.py`, `test_util_path.py`, `test_util_process.py` | utilities |
| `test_package.py` | packaging metadata and imports |

## Properties the suite guarantees

- **Unit tests never touch the network and never spawn pip.** Seeder tests
  intercept `run_cmd`; discovery tests use the running interpreter or fakes.
- **Integration tests create real environments** under `tmp_path` and then
  *execute the new interpreter* to verify `sys.prefix` isolation and pip
  presence. These are the slow tests; everything else is milliseconds.
- **Platform-specific tests skip cleanly.** POSIX symlink behavior is
  skipped on Windows and vice versa (`pytest.mark` / explicit guards), so
  the suite is green on every supported host.
- **No test depends on machine state.** An autouse fixture points
  `TN_VENV_CONFIG_FILE` at an empty file and strips ambient `TN_VENV_*`
  variables, so a developer's personal configuration can never leak into a
  test run.

## Destructive-action regressions

The operations that can lose user data have dedicated tests that fail if
the guards are removed:

| Behaviour | Test |
|---|---|
| `--clear` refuses a non-environment directory and leaves its files intact | `test_create_creator.py::test_create_clear_refuses_non_environment_directory` |
| `--clear` still clears a real environment | `test_create_creator.py::test_create_clear_removes_existing` |
| A filesystem root is refused as a destination | `test_create_creator.py::test_create_refuses_filesystem_root` |
| The home directory is refused as a destination | `test_create_creator.py::test_create_refuses_home_directory` |
| An existing `.gitignore` is never overwritten | `test_create_creator.py::test_create_scm_ignore_keeps_existing_gitignore` |
| `--pip`/`--setuptools`/`--wheel` do not swallow the destination | `test_cli.py::test_optional_value_flag_does_not_swallow_dest` |
| `--activators -fish` is accepted | `test_cli.py::test_activators_exclusion_survives_argparse` |
| The `with` config key maps to `seed_packages` | `test_config_loader.py::test_load_file_pyproject_with_alias` |
| A near-miss config key warns | `test_config_loader.py::test_load_file_warns_on_near_miss_key` |
| The recorded command is the real one | `test_cli.py::test_render_command_uses_supplied_args` |
| An uncreatable lock file fails fast | `test_util_lock.py::test_lock_fails_fast_when_lock_file_cannot_be_created` |
| `pyvenv.cfg`'s `home` matches the base executable | `test_create_creator.py::test_create_home_matches_base_executable_directory` |

## Continuous integration

`.github/workflows/runtests.yml` runs the suite on Linux, Windows, and
macOS. The Windows creator, the PEP 514 registry and `py` launcher
providers, and the console VT-processing code make up a large part of the
codebase, so a Linux-only matrix would leave the primary platform
untested.

The mypy job creates its environment with `python -m venv` rather than with
tn-venv: the tool under test should not be responsible for the environment
the type check runs in.

## Building this documentation

```console
$ pip install -r docs/requirements.txt
$ sphinx-build -M html docs docs/_build          # POSIX
$ docs\make.bat html                              # Windows
```

The build uses Sphinx with MyST (Markdown), sphinx-design, the Read the
Docs theme, and sphinx-copybutton. `docs/conf.py` reads the release from
installed package metadata and falls back to `tn_venv/version.py` when the
package is not installed, so the docs build from a bare checkout.

## Coverage and hygiene

The suite passes with **400 tests** on CPython 3.14/Windows at the time of
writing. New features are expected to arrive with unit tests for logic and,
where the feature crosses a process boundary, one integration test that
runs the real thing.
