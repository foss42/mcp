from src.mcp_app import mcp


async def test_tool_inventory():
    tools = await mcp.list_tools()
    assert len(tools) == 35


async def test_every_tool_has_a_description():
    tools = await mcp.list_tools()
    assert all(tool.description for tool in tools)


async def test_client_lists_tools(client):
    names = [t.name for t in await client.list_tools()]
    assert len(names) == len(set(names))
    assert "get_country_data" in names
    assert "to_snake_case" in names
