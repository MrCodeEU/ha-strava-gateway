# Development

```sh
uv venv -p 3.14 .venv && VIRTUAL_ENV=.venv uv pip install -r requirements_test.txt
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format .
```

Sensor names are generated: edit `scripts/strings.py` and run it. A release is a
GitHub release whose tag matches the version in `manifest.json`.
