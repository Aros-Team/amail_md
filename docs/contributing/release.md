# Publishing

Two distributions are published independently. Publish the native parser first:
`amail-md` depends on it.

| Distribution | Source | Version owner |
|--------------|--------|---------------|
| `amail-md-comrak` | `crates/comrak_parser/` | Manual, kept equal in `pyproject.toml` and `Cargo.toml` |
| `amail-md` | Repository root | `release-please` (`pyproject.toml` + `CHANGELOG.md`) |

PyPI versions are immutable. Use **TestPyPI** for every dry run, then publish the
same artifacts to PyPI.

## One-time setup

1. Create accounts on [PyPI](https://pypi.org/) and
   [TestPyPI](https://test.pypi.org/) and enable 2FA.
2. Add a **pending trusted publisher** on PyPI for each project. PyPI trusts the
   GitHub OIDC token, so no API token is stored in the repository.

   | Project | Owner | Repository | Workflow | Environment |
   |---------|-------|------------|----------|-------------|
   | `amail-md` | `Aros-Team` | `amail_md` | `publish.yml` | `pypi` |
   | `amail-md-comrak` | `Aros-Team` | `amail_md` | `publish-comrak.yml` | `pypi` |

   Repeat on TestPyPI with the same project names, workflow names and the
   `testpypi` environment.
3. In GitHub, create the `pypi` and `testpypi` environments under
   **Settings → Environments**. Required reviewers are optional but recommended
   for `pypi`.
4. Confirm the repository variable `PLAYGROUND_API_BASE` is not related to PyPI;
   it only configures the hosted playground.

## Versioning

- Native: bump `crates/comrak_parser/pyproject.toml` and
  `crates/comrak_parser/Cargo.toml` together. The package uses `abi3-py313`, so
  one wheel per platform serves Python 3.13 and newer.
- Main: merge the open `chore(main): release X.Y.Z` PR created by
  `release-please`. That PR bumps `pyproject.toml` and updates `CHANGELOG.md`.
- After merging, run `uv lock` and commit the lock if it changed. The
  release-please PR does not update `uv.lock`.
- The main package depends on `amail-md-comrak>=0.1.0,<0.2.0`. Bump that range
  when the native package starts a new minor series.

## Publish order

1. `amail-md-comrak` to TestPyPI.
2. Verify the native wheel.
3. `amail-md-comrak` to PyPI.
4. `amail-md` to TestPyPI.
5. Verify the full install.
6. `amail-md` to PyPI.

`release-please` uses the default `GITHUB_TOKEN`. GitHub does not trigger new
workflows from events created by that token, so a release created automatically
will **not** dispatch `publish.yml`. Use the manual dispatch below; switching
release-please to a PAT or GitHub App token enables the `release` trigger.

## Publish

```bash
# Native parser
gh workflow run publish-comrak.yml -f repository=testpypi

# Main package
gh workflow run publish.yml -f repository=testpypi

# After verification, repeat with -f repository=pypi
```

The workflows build and publish:

- Native: `cp313-abi3` wheels for manylinux x86_64, macOS universal2 and Windows
  x64, plus an sdist.
- Main: a `py3-none-any` wheel and an sdist that vendors `crates/comrak_parser`
  so `uv sync` works from the sdist. `pip` ignores the local path source and
  resolves the published `amail-md-comrak`.

## Verify TestPyPI

```bash
python -m venv /tmp/amail-pypi-check
# Native
/tmp/amail-pypi-check/bin/pip install \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  amail-md-comrak==0.1.0
/tmp/amail-pypi-check/bin/python -c "import amail_md_comrak; print('native ok')"

# Main + render
/tmp/amail-pypi-check/bin/pip install \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  amail-md==0.3.0
/tmp/amail-pypi-check/bin/python -c \
  "from amail_md import markdown_to_email; print(bool(markdown_to_email('# Hola')['html']))"
```

Use the versions from the files, not the examples above.

## Local metadata check

```bash
uv build
uvx twine check dist/*
```

The wheel must report `License-Expression: Apache-2.0`, the project URLs and
`LICENSE`; the sdist must include `crates/comrak_parser`.
