from src.mcp_app import mcp

EXPECTED_TOOLS = {
    "transform_text",
    "get_country_info",
    "search_countries",
    "humanize_number",
    "humanize_time",
}


async def test_tool_inventory():
    tools = await mcp.list_tools()
    assert {t.name for t in tools} == EXPECTED_TOOLS


async def test_every_tool_has_a_description():
    tools = await mcp.list_tools()
    assert all(tool.description for tool in tools)


async def test_every_tool_is_annotated_read_only():
    """Unannotated tools are treated as destructive and open-world by clients."""
    for tool in await mcp.list_tools():
        ann = tool.annotations
        assert ann is not None, f"{tool.name} has no annotations"
        assert ann.readOnlyHint is True, tool.name
        assert ann.openWorldHint is False, tool.name
        assert ann.idempotentHint is True, tool.name
        assert ann.destructiveHint is False, tool.name


async def test_every_parameter_is_described(client):
    """A parameter with no description is a parameter the model has to guess."""
    for tool in await client.list_tools():
        for name, schema in tool.inputSchema.get("properties", {}).items():
            assert schema.get("description") or "$ref" in str(schema), (
                f"{tool.name}.{name} has no description"
            )
