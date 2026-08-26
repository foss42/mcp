# Testing Guide

How to exercise the foss42 MCP server with the
[MCP Inspector](https://github.com/modelcontextprotocol/inspector) — the official
tool for poking at an MCP server by hand — plus the automated test suite.

- [Setup](#setup)
- [UI mode](#ui-mode-interactive)
- [CLI mode](#cli-mode-scriptable)
- [Testing over HTTP](#testing-over-http)
- [A full manual pass](#a-full-manual-pass)
- [Automated tests](#automated-tests)
- [Troubleshooting](#troubleshooting)

## Setup

The Inspector runs via `npx`, so you need Node.js (v18+) in addition to the Python
environment:

```bash
node -v
```

Install the server's dependencies if you haven't already:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

There is nothing to install for the Inspector itself — `npx -y` fetches it on first
use. That first run takes a minute or so; later runs are fast.

## UI mode (interactive)

Launches a local web app that spawns the server over stdio and lets you browse and
call tools by hand:

```bash
npx -y @modelcontextprotocol/inspector .venv/bin/python server.py
```

It prints a URL with a pre-filled session token — open it in your browser. Then:

1. Click **Connect**. The connection status should go green.
2. Open the **Tools** tab and click **List Tools**. You should see **35** tools.
3. Pick one, e.g. `get_country_data`, fill in `code` = `US`, and click **Run Tool**.
4. The result pane shows the response, the structured content, and `isError`.

The left pane shows the raw JSON-RPC traffic, which is the quickest way to see what
a client actually receives.

## CLI mode (scriptable)

Add `--cli` to get one-shot, non-interactive output — good for smoke tests, diffing,
and CI.

**List every tool:**

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/list
```

**Count them** (expect `35`):

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/list 2>/dev/null | grep -c '"name"'
```

**Call a tool** — pass each argument as `name=value` after `--tool-arg`:

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/call --tool-name get_country_flag --tool-arg code=IN
```

```json
{
  "content": [{ "type": "text", "text": "🇮🇳" }],
  "structuredContent": { "result": "🇮🇳" },
  "isError": false
}
```

**Multiple arguments** — list them after a single `--tool-arg`:

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/call --tool-name humanize_bytes --tool-arg num=24117248 digits=2
```

**Check that errors surface properly.** An unknown country code should come back as
a readable message with `isError: true`, not a generic failure:

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/call --tool-name get_country_data --tool-arg code=INVALID
```

```json
{
  "content": [{ "type": "text", "text": "Invalid country code is provided." }],
  "isError": true
}
```

A tool error also makes the Inspector exit non-zero, so `&&` chains and CI steps
fail as you'd expect.

## Testing over HTTP

Start the server in one terminal:

```bash
.venv/bin/python server.py --transport http --port 8765
```

Then point the Inspector at the endpoint with `--transport http`. Note that the URL
includes the `/mcp` path:

```bash
npx -y @modelcontextprotocol/inspector --cli http://127.0.0.1:8765/mcp --transport http --method tools/call --tool-name get_country_flag --tool-arg code=IN
```

UI mode works the same way — launch `npx -y @modelcontextprotocol/inspector`, then
choose **Streamable HTTP** as the transport type and enter the same URL.

## A full manual pass

One call per tool category, with the output each should produce. Paste the block
into a shell to check the whole server at once:

```bash
INSPECT="npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/call --tool-name"

$INSPECT get_country_name          --tool-arg code=IN                                  # India
$INSPECT get_official_country_name --tool-arg code=US                                  # United States of America (the)
$INSPECT get_country_data          --tool-arg code=US                                  # {"area": 9831510.0, "population": ...}
$INSPECT get_country_subdivisions  --tool-arg code=US                                  # 57 entries, each {code, name, category}
$INSPECT humanize_bytes            --tool-arg num=24117248                             # 23 MB
$INSPECT humanize_social           --tool-arg num=24117248 digits=1                    # 24.1M
$INSPECT humanize_rank             --tool-arg num=3                                    # 3rd
$INSPECT humanize_time             --tool-arg dt=2020-12-27T18:31:29 add_adverb=true   # 5 years ago
$INSPECT slugify_text              --tool-arg text="Grass is green"                    # grass-is-green
$INSPECT phone_to_numeric          --tool-arg text=1-800-FLOWERS                       # 1-800-3569377
$INSPECT to_snake_case             --tool-arg text="Grass is green"                    # grass_is_green
$INSPECT to_pascal_case            --tool-arg text="grass is green"                    # GrassIsGreen
```

Worth checking beyond the happy path:

| Case | Call | Expected |
| --- | --- | --- |
| Alpha-3 codes | `get_country_name code=IND` | `India` — every country tool takes alpha-2 or alpha-3 |
| Invalid code | `get_country_data code=INVALID` | `isError: true`, "Invalid country code is provided." |
| Unsupported country | `get_country_subdivisions code=AQ` | `isError: true`, "...currently not supported..." |
| Schema validation | `humanize_bytes num=-1` | `isError: true`, a pydantic validation error — `num` is declared non-negative, so this is rejected before the tool body runs |
| Enum argument | `humanize_social num=24117248 digits=1 system=UK` | `24.1m` (lowercase suffix) |
| No arguments | `list_country_codes` | Map of country name to alpha-2 code |

## Automated tests

The pytest suite drives the server in-process through `fastmcp.Client(mcp)` — no
subprocess and no network, so the whole suite runs in well under a second:

```bash
.venv/bin/python -m pytest
```

```bash
.venv/bin/python -m pytest -v tests/test_country.py
```

`tests/test_server.py` asserts the tool count and that every tool has a description,
so adding a tool without a docstring — or forgetting to bump the count — fails the
suite.

Use pytest for anything you want to keep. Reach for the Inspector when you want to
see exactly what a client sees, or when you're checking a tool's description and
schema rather than its return value.

## Troubleshooting

**A FastMCP banner appears in the output.** Expected — the server writes it to
stderr, which keeps the stdio JSON-RPC stream on stdout clean. Add `2>/dev/null` to
hide it.

**`ModuleNotFoundError: No module named 'src'`.** Run the Inspector from the repo
root; `server.py` imports `src.*` relative to the working directory.

**`ModuleNotFoundError: No module named 'fastmcp'` or `'foss42'`.** The command is
using your system Python. Point it at the venv interpreter explicitly
(`.venv/bin/python server.py`), not a bare `python server.py`.

**The connection drops immediately in UI mode.** Anything a tool prints to *stdout*
corrupts the protocol stream. Use `logging` (stderr) rather than `print()` inside
tool code.

**Port already in use over HTTP.** Pass a different `--port` to both the server and
the Inspector URL.
