import pytest
from fastmcp.exceptions import ToolError


async def test_humanize_bytes(client):
    res = await client.call_tool("humanize_bytes", {"num": 24117248})
    assert res.data


async def test_humanize_bytes_rejects_negative(client):
    with pytest.raises(ToolError):
        await client.call_tool("humanize_bytes", {"num": -1})


async def test_humanize_social(client):
    res = await client.call_tool(
        "humanize_social", {"num": 24117248, "digits": 1, "system": "NA"}
    )
    assert res.data


async def test_humanize_rank(client):
    res = await client.call_tool("humanize_rank", {"num": 3})
    assert res.data == "3rd"


async def test_humanize_rank_teens(client):
    res = await client.call_tool("humanize_rank", {"num": 11})
    assert res.data == "11th"


async def test_humanize_time(client):
    res = await client.call_tool(
        "humanize_time",
        {"dt": "2020-12-27T18:31:29", "add_adverb": True, "use_article": True},
    )
    assert res.data
