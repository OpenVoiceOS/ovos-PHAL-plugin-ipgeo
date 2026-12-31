# AGENTS.md

This repository holds an OVOS PHAL plugin. The plugin sets the device location from the public IP address.

## Map

| Path | Content |
|---|---|
| `ovos_phal_plugin_ipgeo/__init__.py` | `IPGeoPlugin`: skip rule, provider order, bus messages |
| `ovos_phal_plugin_ipgeo/providers.py` | One function for each lookup service |
| `ovos_phal_plugin_ipgeo/version.py` | Version block that the release workflows edit |
| `pyproject.toml` | Metadata, dependencies, `opm.phal` entry point |
| `test/end2end/test_ipgeo.py` | Behaviour and fallback tests on a `FakeBus`, with a mocked lookup |
| `test/test_providers.py` | Parser tests for each provider, with mocked answers |
| `test/test_ci_workflows.py` | Check of the workflow triggers |
| `README.md`, `docs/` | User documentation |

The tests use no network. The configuration layer is `AssistantConfig` in `ovos-config`.

## Setup and tests

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/python -m pytest test          # .github/workflows/build-tests.yml, coverage.yml
.venv/bin/python -m pytest test/end2end  # .github/workflows/ovoscope.yml
uvx ruff@0.15.22 check .                 # .github/workflows/lint.yml
python3 docs/check_examples.py           # docs against the source
```

## Rules

- These workflows must run on a push to `dev`: build-tests, coverage, license_check, lint, opm-check, ovoscope, pip_audit and repo-health. `test/test_ci_workflows.py` checks this.
- The tests require `configuration.updated` after a stored location.
- The tests require that a stored location stays unless the message sets `overwrite`.
- Release workflows write `version.py`. Do not edit it by hand.
- `docs/check_examples.py` compares the message tables, the entry point name and the install name with the code. Change them together.
