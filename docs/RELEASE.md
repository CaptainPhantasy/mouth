# My_Whisper Release Guide

## Package

My_Whisper releases as a Python source distribution and wheel from `pyproject.toml`.

Expected artifacts:

- `dist/my_whisper-1.0.0.tar.gz`
- `dist/my_whisper-1.0.0-py3-none-any.whl`

The package requires Python 3.10 or newer. Runtime dependencies are declared in `pyproject.toml`; the `dev` extra adds test and build tooling.

For end users, the desired macOS distribution is a signed and notarized `MOUTH.app` wrapped in a DMG or zip. This repository currently has launcher support for `~/Applications/MOUTH.app`, but it does not yet contain a reproducible app-bundle build spec. Until that is added, the verified release package is the Python wheel/sdist.

## Build

```bash
python -m pip install --upgrade pip build twine
python -m build
python -m twine check dist/*
```

## Local Validation

Use Python 3.10+ and keep validation data out of the user profile by setting a temporary `HOME`.

```bash
python -m pip install -e ".[dev]"
HOME=/tmp/mywhisper-release-home python src/db/migrate.py
HOME=/tmp/mywhisper-release-home python -m pytest tests/ -v --tb=short
python -m build
```

## CI/CD

The GitHub Actions workflow is `.github/workflows/test.yml`. It runs:

- macOS tests on Python 3.11, including PortAudio installation and database migration.
- Ubuntu lint checks with `flake8` and `pydocstyle`.
- Ubuntu package checks that build the wheel/sdist, run `twine check`, and upload `dist/*` as a workflow artifact.

## Release Notes

Before tagging or publishing, confirm:

- `pyproject.toml` version matches `src/config.py` `APP_VERSION`.
- `CHANGELOG.md` has the release notes for the version.
- Wheel and sdist build from a clean checkout.
- If publishing an end-user macOS package, a reproducible app-bundle/DMG build spec exists and the app is signed/notarized.
- macOS microphone and Accessibility permissions are documented for end users.
