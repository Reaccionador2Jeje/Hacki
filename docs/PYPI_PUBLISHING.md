# Hacki Python package and PyPI publishing

The Python distribution is named `hacki` and is built from the repository's `pyproject.toml`.

## Install from GitHub before the first PyPI release

```bash
python -m pip install "hacki[model] @ git+https://github.com/Reaccionador2Jeje/Hacki.git"
```

For a lightweight install without PyTorch:

```bash
python -m pip install git+https://github.com/Reaccionador2Jeje/Hacki.git
```

## Install from PyPI after publication

```bash
python -m pip install hacki
python -m pip install "hacki[model]"
hacki info
hacki doctor
hacki train --data data/train.jsonl --steps 1000
hacki serve --checkpoint artifacts/hacki.pt
```

PyTorch is optional because it is large and is not needed for package metadata or basic CLI commands.

## Configure PyPI Trusted Publishing

1. Create the project on PyPI by publishing its first release using a trusted initial publisher or an approved one-time upload method.
2. In the PyPI project settings, open **Publishing** and add a GitHub Actions trusted publisher.
3. Set owner to `Reaccionador2Jeje`, repository to `Hacki`, workflow filename to `pypi-publish.yml`, and environment name to `pypi`.
4. In GitHub, create the repository environment named exactly `pypi` under **Settings → Environments**.
5. Update `pyproject.toml` and `src/hacki/__init__.py` together for each release.
6. Push a version tag such as `python-v0.2.0`. The workflow builds and publishes with OIDC; no PyPI API token is stored in GitHub.

The first PyPI project creation may require a one-time manual upload if the project does not yet exist. Trusted Publishing cannot publish to a project that has not been created. Do not create or upload a package until its name availability and ownership are confirmed.

## CLI commands

- `hacki info`: show package and Python versions.
- `hacki doctor`: check whether optional PyTorch model support is installed.
- `hacki train`: forward training arguments to the model trainer.
- `hacki serve`: start the loopback-only local inference server.

The runtime binds to localhost only. It does not expose model inference as a public service.
