import pytest
from fastmcp.exceptions import ToolError


async def test_list_country_codes(client):
    res = await client.call_tool("list_country_codes", {})
    assert res.data["India"] == "IN"


async def test_get_country_data(client):
    res = await client.call_tool("get_country_data", {"code": "US"})
    assert res.data


async def test_get_country_data_invalid(client):
    with pytest.raises(ToolError):
        await client.call_tool("get_country_data", {"code": "INVALID"})


async def test_get_country_flag(client):
    res = await client.call_tool("get_country_flag", {"code": "US"})
    assert res.data


async def test_get_country_name(client):
    res = await client.call_tool("get_country_name", {"code": "IN"})
    assert res.data == "India"


async def test_get_official_country_name(client):
    res = await client.call_tool("get_official_country_name", {"code": "US"})
    assert res.data


async def test_get_country_subdivisions(client):
    res = await client.call_tool("get_country_subdivisions", {"code": "US"})
    assert any(sub["code"] == "CA" for sub in res.data)
