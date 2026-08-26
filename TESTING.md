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
2. Open the **Tools** tab and click **List Tools**. You should see **5** tools.
3. Pick one, e.g. `get_country_info`, fill in `country` = `UK`, and click **Run Tool**.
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

**Count them** (expect `5`):

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/list 2>/dev/null | grep -c '"name"'
```

**Call a tool** — pass each argument as `name=value` after `--tool-arg`:

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/call --tool-name get_country_info --tool-arg country=IN 'include=["flag"]'
```

```json
{
  "content": [{ "type": "text", "text": "{\"country\":\"India\",\"alpha2\":\"IN\",\"flag\":\"🇮🇳\"}" }],
  "isError": false
}
```

**Multiple arguments** — list them after a single `--tool-arg`. Quote any JSON-array value
so your shell doesn't try to glob the brackets (`'include=["flag"]'`):

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/call --tool-name humanize_number --tool-arg value=24117248 style=bytes digits=2
```

**Check that errors surface properly.** An unresolvable country should come back with
`isError: true` and a message naming the closest matches, not a generic failure:

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/call --tool-name get_country_info --tool-arg country=Germny
```

```json
{
  "content": [{ "type": "text", "text": "No country matches 'Germny'. Closest matches: Germany (DE), Guernsey (GG). Pass one of those, or use search_countries to browse." }],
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
npx -y @modelcontextprotocol/inspector --cli http://127.0.0.1:8765/mcp --transport http --method tools/call --tool-name get_country_info --tool-arg country=IN
```

UI mode works the same way — launch `npx -y @modelcontextprotocol/inspector`, then
choose **Streamable HTTP** as the transport type and enter the same URL.

## A full manual pass

One call per tool, with the output each should produce. Paste the block into a shell to check
the whole server at once — the helper is a function rather than a variable so it works in
both bash and zsh:

```bash
inspect() {
  npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py \
    --method tools/call --tool-name "$@" 2>/dev/null
}

inspect get_country_info --tool-arg country=India                            # names, codes, flag, stats
inspect get_country_info --tool-arg country=UK 'include=["phone"]'           # +44
inspect search_countries --tool-arg region=Asia                              # 50 countries, truncated to 25
inspect transform_text   --tool-arg text=user_id style=camel                 # userId
inspect transform_text   --tool-arg text="Grass is green" style=slug         # grass-is-green
inspect humanize_number  --tool-arg value=24117248 style=bytes               # 23 MB
inspect humanize_number  --tool-arg value=3 style=rank                       # 3rd
inspect humanize_number  --tool-arg 'value=[1,2,3]' style=rank               # 1st, 2nd, 3rd
inspect humanize_time    --tool-arg dt=2020-12-27T18:31:29 add_adverb=true   # 5 years ago
```

Worth checking beyond the happy path — these are the behaviours the redesign exists for
(see [DESIGN.md](DESIGN.md)):

| Case | Call | Expected |
| --- | --- | --- |
| No ISO code needed | `get_country_info country=Britain` | Resolves to `GB` |
| Alpha-3 | `get_country_info country=IND` | Resolves to `IN` |
| Historical name | `get_country_info country=Burma` | Resolves to `MM` (Myanmar) |
| Diacritics and punctuation | `get_country_info country=Turkiye` | Resolves to `TR` |
| Ambiguity flagged, not guessed | `get_country_info country=Korea` | `isError`, names both `KP` and `KR` |
| No silent wrong answer | `get_country_info country=Germany` | `DE`, not Georgia |
| Typo suggestion | `get_country_info country=Germny` | `isError`, names Germany (DE) |
| Batch lookup | `get_country_info 'country=["India","China"]'` | Two records in one call |
| Batch formatting | `humanize_number 'value=[1,2,3]' style=rank` | `["1st","2nd","3rd"]` in one call |
| Coverage stated, not discovered | `get_country_info country=Brazil 'include=["subdivisions"]'` | `null` plus a note listing the 11 supported countries |
| Identifier normalising | `transform_text text=user_id style=camel` | `userId`, not `user_id` |
| Acronyms | `transform_text text=XMLHttpRequest style=snake` | `xml_http_request` |
| Schema validation | `humanize_number value=-1 style=bytes` | `isError`, pydantic rejects before the body runs |
| Enum validation | `humanize_number value=1 style=furlongs` | `isError`, lists valid styles |
| Truncation signposted | `search_countries limit=5` | `shown: 5`, `total > 5`, and a `note` |
| Unknown region | `search_countries region="Middle Earth"` | `isError`, lists all 30 valid regions |

**Check the annotations.** All five tools should report `readOnlyHint: true` and
`openWorldHint: false` — this is what lets clients skip confirmation prompts:

```bash
npx -y @modelcontextprotocol/inspector --cli .venv/bin/python server.py --method tools/list 2>/dev/null | grep -A5 annotations
```

## Automated tests

The pytest suite drives the server in-process through `fastmcp.Client(mcp)` — no
subprocess and no network, so the whole suite runs in well under a second:

```bash
.venv/bin/python -m pytest
```

```bash
.venv/bin/python -m pytest -v tests/test_country.py
```

`tests/test_server.py` asserts the exact tool inventory, that every tool has a description,
that every parameter has a description, and that all four annotations are declared — so a
tool added without docs or annotations fails the suite. `tests/test_countries.py` covers name
resolution — normalization, the curated alias table, ambiguity reporting, and a regression
test for the Germany/Georgia wrong-answer bug described in [DESIGN.md](DESIGN.md).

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
