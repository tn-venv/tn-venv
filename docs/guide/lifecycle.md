# Environment lifecycle

Creating, refreshing, and replacing environments — and what protects you
when two processes try to do it at once.

## Create

```console
$ tn-venv .venv
```

Creation refuses to overwrite an **existing environment** unless you say
otherwise: if `DEST/pyvenv.cfg` already exists and neither `--clear` nor
`--upgrade` was given, the command fails with exit code 1. A pre-existing
*non-environment* directory (no `pyvenv.cfg`) is reused in place, matching
the behaviour of `python -m venv`.

One hard rule: the destination path must not contain the platform's `PATH`
separator (`;` on Windows, `:` on POSIX). Such a path would corrupt every
activation script, so creation is refused up front with exit code 1.

Two more destinations are refused outright, because writing an environment
there would be catastrophic rather than merely wrong:

- a **filesystem root** (`C:\`, `/`);
- the **user's home directory**.

Both fail with exit code 1 and an explanatory message.

## Upgrade in place

```console
$ tn-venv .venv --upgrade
```

`--upgrade` rewrites the interpreter binaries, `pyvenv.cfg`, and the
activation scripts, and re-runs the seeder (`ensurepip --upgrade`), **without
touching `site-packages`**. Use it after the base interpreter was updated
(e.g. 3.12.4 → 3.12.8) to re-point the environment at the new binaries.

Running `--upgrade` against a destination that does not exist simply
creates it — the flag is idempotent.

## Clear and recreate

```console
$ tn-venv .venv --clear
```

`--clear` deletes the destination directory — including `site-packages` and
anything else you left in it — before creating the fresh environment. On
Windows, read-only files are made writable during deletion, so checked-out
or locked-against-deletion artifacts do not block recreation.

````{warning}
`--clear` only ever removes a **virtual environment**. The destination must
contain a `pyvenv.cfg`; otherwise the command refuses and tells you why:

```console
$ tn-venv . --clear
error: refusing to clear '/home/me/project': it is not a virtual environment
(no pyvenv.cfg) and it contains main.py, README.md. Point --clear at the
environment directory, or remove it yourself if that is what you want.
```

This guard exists because `tn-venv . --clear` in a source checkout would
otherwise delete the project itself.
````

An **empty** directory with no `pyvenv.cfg` is accepted and reused — there
is nothing there to lose.

When `--clear` and `--upgrade` are combined, `--clear` wins: the directory
is removed first and `--upgrade` becomes a no-op.

## The `.gitignore` tn-venv writes

With `--scm-ignore git` (the default) tn-venv writes a `.gitignore`
containing `*` into the environment directory so the environment is never
committed by accident.

**An existing `.gitignore` is never overwritten.** If the destination
already has one — because you wrote it, or because another tool did — it is
left exactly as it is. Overwriting it with `*` would silently hide every
file in that directory from git, including source code.

(concurrency-locking)=
## Concurrency and locking

Every creation runs under an inter-process file lock named
`DEST.tn-venv.lock`, created next to the destination with
`O_CREAT | O_EXCL`:

- A second `tn-venv` process targeting the same directory waits, polling
  every 50 ms, for up to **120 seconds**.
- The lock file records the holder's pid, host, and timestamp. If the
  holder's pid is dead and the lock is older than 600 seconds, the lock is
  considered **stale** and is reclaimed automatically — a crashed process
  can never wedge a directory forever.
- When the timeout expires, creation fails with a `LockError`
  (exit code 1) that names the lock file.
- If the lock file **cannot be created at all** — typically because the
  destination is not writable — creation fails immediately with a
  `LockError` naming the path, instead of waiting for the full timeout.

The lock is released whether creation succeeds, fails, or is interrupted.

## What lands on disk

The exact per-platform file layout is documented in
{doc}`../reference/environment-layout`; `pyvenv.cfg` keys are enumerated in
{doc}`../reference/pyvenv-cfg`.
