# Setup a Development Environment
If you want to commit changes to the repo, we recommend you use the current versions of application software unless a newer version enables new features. Software should work with newer versions of these dependencies.

## Software dependencies:

Install the below packages from NIPM

- Measurement Link (2024 Q1 or higher; 24.0 plug-ins only)
- NI-DCPower (2023 Q4 or higher)
- NI-FGEN (note: required for PSRR)
- NI-Scope (2023 Q4 or higher) (note: required for PSRR and ripple)

Refer to [this](https://www.ni.com/docs/en-US/bundle/measurementlink/page/python-measurement-dependencies.html) document for python measurement dependencies.

## Setup by InstrumentStudio Version

The plug-in sets in [source](../source) target different InstrumentStudio Pro versions and use different measurement SDKs. Set up the environment for the version you are working on; each 26.0 plug-in uses its own virtual environment. See the [README](../README.md#plug-in-versions) for details.

### InstrumentStudio Pro 2024 (IS Pro Version 24.0)

- Python >= 3.8 (3.9 recommended)

Install the below packages using pip:

- ni-measurementlink-service
- ni-measurementlink-generator
- nidcpower
- niscope

Source: [Measurements - IS Pro Version 24.0](../source/Measurements%20-%20IS%20Pro%20Version%2024.0)

Tested with:
- Instrument Studio 2024 Q1
- TestStand 2022 Q4
- Semiconductor Device Control Add-On 2023 Q4

### InstrumentStudio Pro 2026 (IS Pro Version 26.0)

Use Python 3.10 or later, but below 4.0, and install Poetry.

To install Poetry using pipx, run:

```cmd
pip install pipx
pipx install poetry
```

Each plug-in has its own `pyproject.toml` and `poetry.lock`. From the plug-in's directory,
select an installed Python interpreter and install its locked dependencies. The following
uses Python 3.12 as an example; repeat these steps for each plug-in:

```bash
poetry env use 3.12
poetry install --only main
```

Verify the virtual environment path and that the Python version is the one you selected:

```bash
poetry env info --path
poetry run python --version
```

Each project's `poetry.toml` requests an in-project `.venv`, which its `start.bat` and
build instructions use. Confirm that `poetry env info --path` points to that `.venv`:
Poetry may reuse an existing environment elsewhere. `poetry run` uses Poetry's selected
environment even if it is outside the project.

To start the measurement service manually from the same directory, run:

```bash
poetry run python measurement.py
```

Press Enter to stop the service. Use `poetry add` to change dependencies and include the
updated lock file with the project changes. Protobuf is constrained below version 7 due to a
reported SDK compatibility issue.

Source: [Measurements - IS Pro Version 26.0](../source/Measurements%20-%20IS%20Pro%20Version%2026.0)

Tested with:
- Instrument Studio 2026 Q4

## Building NIPM packages
To build NIPM packages for the measurement plugin, refer to [this](build-plugin.md) document.
