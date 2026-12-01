# Development setup

The project uses CPython 3.12.10. Analysis, test, and lint dependencies are
pinned in `requirements.txt`. Install `requirements-release.txt` for the PDF
build and its test.

## Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt -r requirements-release.txt
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m pytest
```

## macOS or Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-release.txt
.venv/bin/python -m ruff check .
.venv/bin/python -m pytest
```

These setup commands install tooling only. They do not download or inspect the
Hillstrom dataset. See [REPRODUCE.md](REPRODUCE.md) for the separate clean
reproduction of the accepted analysis using only `requirements.txt`.
