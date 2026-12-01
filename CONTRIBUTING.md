# Contributing

Thanks for helping. Bug reports, scenes that break the server, and new tools are all welcome.

## Set up

```bash
git clone https://github.com/Alexli18/sionna-mcp
cd sionna-mcp
pip install -e ".[dev]"
```

Sionna is only needed for the integration tests and for real runs. Without a GPU it uses the LLVM CPU backend
(install `llvm` from your package manager).

## Before you open a pull request

```bash
ruff check .
pytest tests/unit
pytest tests/integration          # if you touched anything that runs Sionna
python scripts/gen_tool_docs.py   # if you changed a tool's arguments or docstring
```

- Keep `sionna.rt` imports inside functions, so the server and the unit tests start without Sionna.
- A tool returns `{"status": "success", ...}` or `make_error(code, message)`; it does not raise. New error codes go
  into the README's table.
- The tool's docstring is what the agent reads. Say what the tool does and what it returns, in plain words.
- Add a line to `CHANGELOG.md` under "Unreleased".

[docs/architecture.md](docs/architecture.md) explains how the pieces fit and how to add a tool.

## Reporting a bug

Include the tool call (name and arguments), the JSON it returned, the `sionna_status` output, and, for an
`INTERNAL_ERROR`, the file named in `log_file`.

## Releasing (maintainers)

1. Set `version` in `pyproject.toml`, move the "Unreleased" notes in `CHANGELOG.md` under that version.
2. Merge to `main`, then publish a GitHub release with the tag `vX.Y.Z`. The `Release` workflow checks that the tag
   matches the version, builds, and publishes to PyPI.
