# Contributing Guide

We value your participation in this open source project.

Contributors can add new useful tools by following the below steps:

**Step 1**: Raise a **new issue** stating that you want to:

- Add a capability that could benefit the dev community. Note that this usually means a new
  enum value or field on an existing tool rather than a new tool - see [DESIGN.md](DESIGN.md).
- Improve an existing tool.
- Improve a tool's description or input schema, so that models pick the right tool with the right arguments.

We will assign the issue to you and label it.
**Step 2**: Star and fork THIS repository.
**Step 3**: Now in your fork, make the required changes.
**Step 4**: Raise a PR with your changes.
**Step 5**: Wait for review and PR merge.

All data and core logic resides in the [foss42/foss42-core](https://github.com/foss42/foss42-core) project. So, to add new data (eg: some specific data pertaining to a country) or improve the underlying logic, raise an issue in the [foss42/foss42-core](https://github.com/foss42/foss42-core) repository.

Please feel free to drop by our [Discord server](https://bit.ly/heyfoss) and we can have a chat in case you have any doubts.

## Setting up Dev environment

- Install the latest version of Python.
- Clone the repo to your local system using `git clone https://github.com/foss42/mcp mcp`
- Use terminal to navigate inside the folder (`cd mcp`).
- Create a virtual environment and install the dependencies:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

- Now you can run the server over stdio:

```
.venv/bin/python server.py
```

or over streamable HTTP, which serves the MCP endpoint at `http://127.0.0.1:8000/mcp`:

```
.venv/bin/python server.py --transport http --port 8000
```

## Adding a tool

This server deliberately exposes **5 workflow-shaped tools**, not one tool per upstream
function. Read [DESIGN.md](DESIGN.md) before adding a sixth — most additions belong as a new
enum value or `include` field on an existing tool, not as a new entry in the tool list.

Tools live in `src/tools/`. The checklist:

1. **Is it a workflow, or an endpoint?** If an agent would always call your tool alongside
   another, they are one tool. If it varies only by a parameter, it is a parameter.
2. **Annotate it** with all four hints. Unannotated tools are assumed destructive and
   open-world by MCP clients:
   ```python
   @mcp.tool(annotations=ToolAnnotations(
       readOnlyHint=True, idempotentHint=True,
       openWorldHint=False, destructiveHint=False))
   ```
3. **Constrain the inputs.** An enum for any closed set; `Field(ge=..., le=...,
   max_length=...)` for ranges. Constraints belong in the schema, not in prose.
4. **Describe every parameter** with `Annotated[T, Field(description=...)]`, and give the
   tool a docstring with concrete input/output examples. Both are enforced by
   `tests/test_server.py`.
5. **Annotate the return type** so FastMCP emits an output schema and validated
   `structuredContent`.
6. **Accept a list** if agents would plausibly call it in a loop.
7. **Make errors actionable** — name the valid values, the closest matches, or the next tool
   to call. Raise `ToolError` (via `src.errors.call()` for foss42 failures); anything else is
   masked from the client.
8. **Cap and signpost large responses** — return `total`/`shown` and a note on how to narrow.
9. **Update the inventory** in `tests/test_server.py`, the tool tables in `README.md`, and
   the scorecard in `DESIGN.md` — from a real measurement, not an estimate.

## Testing

Run the suite:

```
.venv/bin/python -m pytest
```

Tests drive the server in-process through `fastmcp.Client(mcp)` — no subprocess and
no network, so they are fast.

To poke at the server interactively, use the MCP Inspector:

```
npx @modelcontextprotocol/inspector .venv/bin/python server.py
```

It lists the registered tools and lets you call any of them with your own arguments,
showing both the response and any error the tool raises.
