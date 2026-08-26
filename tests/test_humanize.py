import pytest
from fastmcp.exceptions import ToolError


@pytest.mark.parametrize(
    "args,expected",
    [
        ({"value": 24117248, "style": "bytes"}, "23 MB"),
        ({"value": 24117248, "style": "bytes", "spell_out": True}, "23 megabytes"),
        ({"value": 24117248, "style": "bytes", "add_space": False}, "23MB"),
        ({"value": 664365320, "style": "bytes", "digits": 2}, "633.59 MB"),
        ({"value": 24117248, "style": "social"}, "24.1M"),
        ({"value": 24117248, "style": "social", "system": "UK"}, "24.1m"),
        ({"value": 3, "style": "rank"}, "3rd"),
        ({"value": 11, "style": "rank"}, "11th"),
        ({"value": 61, "style": "rank"}, "61st"),
    ],
)
async def test_humanize_number(client, args, expected):
    res = await client.call_tool("humanize_number", args)
    assert res.data == expected


async def test_style_specific_defaults(client):
    """bytes defaults to 0 digits with a space; social to 1 digit without."""
    assert (await client.call_tool("humanize_number", {"value": 1536, "style": "bytes"})).data == "2 KB"
    assert (await client.call_tool("humanize_number", {"value": 1536, "style": "social"})).data == "1.5K"


async def test_negative_value_rejected_by_schema(client):
    with pytest.raises(ToolError):
        await client.call_tool("humanize_number", {"value": -1, "style": "bytes"})


async def test_invalid_style_rejected(client):
    with pytest.raises(ToolError):
        await client.call_tool("humanize_number", {"value": 1, "style": "furlongs"})


async def test_humanize_time(client):
    res = await client.call_tool(
        "humanize_time", {"dt": "2020-12-27T18:31:29", "add_adverb": True}
    )
    assert res.data.endswith("ago")


async def test_humanize_time_short_units(client):
    res = await client.call_tool("humanize_time", {"dt": "2020-12-27T18:31:29", "units": "SHORT"})
    assert res.data


async def test_batch_returns_a_list(client):
    res = await client.call_tool(
        "humanize_number", {"value": [24117248, 5368709120], "style": "bytes", "digits": 1}
    )
    assert res.data == ["23 MB", "5 GB"]


async def test_batch_ranks(client):
    res = await client.call_tool("humanize_number", {"value": [1, 2, 3], "style": "rank"})
    assert res.data == ["1st", "2nd", "3rd"]


async def test_single_value_still_returns_a_string(client):
    res = await client.call_tool("humanize_number", {"value": 3, "style": "rank"})
    assert res.data == "3rd"


async def test_negative_inside_a_batch_is_rejected(client):
    with pytest.raises(ToolError):
        await client.call_tool("humanize_number", {"value": [1, -2], "style": "rank"})


async def test_empty_batch_is_rejected(client):
    with pytest.raises(ToolError, match="at least one"):
        await client.call_tool("humanize_number", {"value": [], "style": "rank"})
