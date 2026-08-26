# Contributing Guide

We value your participation in this open source project.

Contributors can add new useful tools by following the below steps:

**Step 1**: Raise a **new issue** stating that you want to:

- Add a new MCP tool that could benefit the dev community and make their life easier. Describe what the tool does.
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

Tools live in `src/tools/`, one module per category. To add one:

1. Write a plain function in the relevant module and decorate it with `@mcp.tool`.
2. Give every parameter a type annotation and a default where appropriate — FastMCP
   derives the input JSON schema from the signature.
3. Write a docstring. Its first line is the tool description the model reads to
   decide whether to call your tool, so make it concrete and include an example.
   Document non-obvious arguments in an `Args:` block.
4. Wrap the underlying `foss42` call in `src.errors.call()` so `ValueError` and
   `NotImplementedError` reach the client as readable `ToolError` messages instead
   of being masked.
5. Add tests in `tests/` and bump the tool count in `tests/test_server.py`.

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
