# foss42 MCP Server

An [MCP](https://modelcontextprotocol.io) server that exposes the
[foss42](https://github.com/foss42/foss42-core) utilities behind
[API Dash](https://apidash.dev) as tools for LLM clients — country data lookup,
text and case conversion, and human-friendly formatting of numbers and dates.

Built with [FastMCP](https://gofastmcp.com). **35 tools**, no API key, no network
calls — everything runs locally against the bundled `foss42` data.

- [Quick start](#quick-start)
- [Connecting a client](#connecting-a-client)
- [Tools](#tools)
- [Errors](#errors)
- [Development](#development)

## Quick start

Requires Python 3.10+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Run over **stdio** (the default, for local clients such as Claude Code or Claude Desktop):

```bash
.venv/bin/python server.py
```

Or over **streamable HTTP**, for a remotely reachable server:

```bash
.venv/bin/python server.py --transport http --host 0.0.0.0 --port 8000
```

The MCP endpoint is then `http://<host>:<port>/mcp`.

| Flag | Default | Description |
| --- | --- | --- |
| `--transport` | `stdio` | `stdio` or `http` |
| `--host` | `127.0.0.1` | Bind address (http only) |
| `--port` | `8000` | Bind port (http only) |

To try the tools by hand before wiring up a client, see **[TESTING.md](TESTING.md)**.

## Connecting a client

**Claude Code**

```bash
claude mcp add foss42 -- /path/to/mcp/.venv/bin/python /path/to/mcp/server.py
```

**Claude Desktop** — add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "foss42": {
      "command": "/path/to/mcp/.venv/bin/python",
      "args": ["/path/to/mcp/server.py"]
    }
  }
}
```

Use absolute paths in both cases, and point at the venv's interpreter rather than a
bare `python` so the client picks up the installed dependencies.

## Tools

### Country data — 6 tools

Every tool except `list_country_codes` takes a `code`, which may be an ISO 3166-1
**alpha-2 or alpha-3** country code (`US` or `USA`).

| Tool | Returns | Example |
| --- | --- | --- |
| `list_country_codes` | Map of country name to alpha-2 code | `{"India": "IN", ...}` |
| `get_country_name` | Popularly used name | `IN` → `India` |
| `get_official_country_name` | Full official name | `US` → `United States of America (the)` |
| `get_country_flag` | Flag emoji | `IN` → `🇮🇳` |
| `get_country_data` | World Bank data: area, population, female population percent | `US` → `{"area": 9831510.0, "population": 331893745, ...}` |
| `get_country_subdivisions` | List of `{code, name, category}` | `US` → 57 states, districts and outlying areas |

### Humanize — 4 tools

| Tool | Arguments | Example |
| --- | --- | --- |
| `humanize_bytes` | `num`, `digits`, `prefix`, `add_space`, `trailing_zeros` | `24117248` → `23 MB` |
| `humanize_social` | `num`, `digits`, `system`, `add_space`, `trailing_zeros` | `24117248` → `24.1M` |
| `humanize_rank` | `num` | `3` → `3rd` |
| `humanize_time` | `dt`, `dt_ref`, `fmt`, `units`, `cutoff_now`, `add_adverb`, `use_article`, `round_down` | `2020-12-27T18:31:29` → `5 years ago` |

Only the first argument of each is required. Notable options: `prefix=true` spells
the unit out (`23 megabytes`); `system` selects the numbering system (`NA`, `UK`,
`SS`); `units=SHORT` abbreviates durations (`5 y`).

### Text conversion — 5 tools

All take a single `text` argument, except `slugify_text` which also accepts `sep`.

| Tool | Example |
| --- | --- |
| `slugify_text` | `Grass is green` → `grass-is-green` |
| `phone_to_numeric` | `1-800-FLOWERS` → `1-800-3569377` |
| `to_leet` | `Grass is green` → `9®@$$ !$ 9®33и` |
| `to_upside_down` | `Grass is green` → `uǝǝɹƃ sᴉ ssɐɹ⅁` |
| `to_mirror` | `Grass is green` → `nɘɘាϱ ƨ𝗂 ƨƨ𐑇ាᘐ` |

### Case conversion — 20 tools

All take a single `text` argument. Using `Grass is green` as input:

| Tool | Result | Tool | Result |
| --- | --- | --- | --- |
| `to_lower_case` | `grass is green` | `to_constant_case` | `GRASS_IS_GREEN` |
| `to_upper_case` | `GRASS IS GREEN` | `to_camel_snake_case` | `grass_Is_Green` |
| `to_capital_case` | `Grass Is Green` | `to_pascal_snake_case` | `Grass_Is_Green` |
| `to_title_case` | `Grass Is Green` | `to_dot_case` | `grass.is.green` |
| `to_sentence_case` | `Grass is green` | `to_kebab_case` | `grass-is-green` |
| `to_swap_case` | `gRASS IS GREEN` | `to_cobol_case` | `GRASS-IS-GREEN` |
| `to_flat_case` | `grassisgreen` | `to_train_case` | `Grass-Is-Green` |
| `to_pascal_case` | `GrassIsGreen` | `camel_to_lower_case` | `grassIsGreen` → `grass is green` |
| `to_camel_case` | `grassIsGreen` | `snake_to_lower_case` | `grass_is_green` → `grass is green` |
| `to_snake_case` | `grass_is_green` | `kebab_to_lower_case` | `grass-is-green` → `grass is green` |

## Errors

Tools raise `ToolError`, so the client receives a readable message rather than a
generic failure:

```jsonc
// get_country_data with code="INVALID"
{
  "content": [{ "type": "text", "text": "Invalid country code is provided." }],
  "isError": true
}
```

Invalid input is caught in two places: pydantic rejects anything that violates the
input schema (e.g. a negative `num`) before the tool body runs, and `src/errors.py`
translates the `ValueError` and `NotImplementedError` that foss42 raises for
unknown or unsupported countries.

## Development

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

Tests drive the server in-process via `fastmcp.Client(mcp)` — no subprocess, no
network. See **[TESTING.md](TESTING.md)** for manual testing with the MCP Inspector,
and **[CONTRIBUTING.md](CONTRIBUTING.md)** for how to add a tool.

### Layout

```
server.py            entrypoint and transport selection
src/mcp_app.py       the FastMCP instance
src/errors.py        foss42 exceptions -> ToolError
src/enums.py         SystemEnum, DateUnitsEnum
src/tools/           country, humanize, convert, case_convert
tests/               pytest suite using the in-memory client
```

Tool logic lives in [foss42/foss42-core](https://github.com/foss42/foss42-core);
this repo is the MCP layer over it. Data and algorithm changes belong upstream.

## License

Apache 2.0 — see [LICENSE](LICENSE).
