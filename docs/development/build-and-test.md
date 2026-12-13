# Build and test

The runtime needs only the Python standard library (3.9+). Building the packages needs one pinned
documentation renderer (`markdown2`, in [requirements-build.txt](../../requirements-build.txt)).

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt     # Windows: .venv\Scripts\python
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
.venv/bin/python scripts/build.py
.venv/bin/python scripts/check.py
.venv/bin/python tests/smoke_launchers.py build/Linux         # Linux and macOS only (needs bash)
.venv/bin/python tests/smoke_launchers.py build/Mac
ruff check src scripts tests                                   # lint (config: ruff.toml)
shellcheck src/posix/*.sh src/Linux/*.sh src/Mac/*.sh          # if installed
```

CI ([.github/workflows/ci.yml](../../.github/workflows/ci.yml)) runs all of this:

- unit tests on Linux, macOS and Windows
- build, package checks and launcher smoke tests on Linux and macOS (with mocked `gh` and `git`)
- `ruff`, `shellcheck`, `actionlint`, and PowerShell parsing of the Windows launchers

Neither the unit tests nor CI install software or sign in to GitHub. Native acceptance needs a real
workstation and person: use the [acceptance checklist](../shared/acceptance-checklist.md).

`scripts/build.py` reads `VERSION`, clears only its generated `build/` and `dist/` directories, and
recreates the packages. Never keep hand-edited files there. Output: three standalone OS ZIPs, one
combined ZIP, `SHA256SUMS.txt` and `release-metadata.json`. ZIP entries have fixed timestamps and
ordering, so two builds of the same commit produce byte-identical assets.
