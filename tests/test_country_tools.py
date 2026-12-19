import pytest
from fastmcp.exceptions import ToolError

from src.countries import SUBDIVISION_COUNTRIES


async def test_lookup_by_alias_needs_no_iso_code(client):
    res = await client.call_tool("get_country_info", {"country": "UK", "include": ["flag", "stats", "phone"]})
    assert res.data["alpha2"] == "GB"
    assert res.data["intl_phone_code"] == "+44"
    assert res.data["flag"] == "\U0001F1EC\U0001F1E7"
    assert res.data["stats"]["population"] > 0


async def test_default_fields(client):
    res = await client.call_tool("get_country_info", {"country": "India"})
    assert set(res.data) >= {"name", "official_name", "alpha2", "alpha3", "flag", "stats"}
    assert "subdivisions" not in res.data


async def test_include_narrows_the_response(client):
    res = await client.call_tool("get_country_info", {"country": "India", "include": ["flag"]})
    assert res.data["flag"]
    assert "stats" not in res.data


async def test_empty_include_list_raises_tool_error(client):
    with pytest.raises(ToolError, match="include"):
        await client.call_tool("get_country_info", {"country": "India", "include": []})


async def test_batch_lookup(client):
    res = await client.call_tool(
        "get_country_info", {"country": ["India", "China"], "include": ["stats"]}
    )
    assert [r["alpha2"] for r in res.data] == ["IN", "CN"]


async def test_aliases_are_reported(client):
    res = await client.call_tool("get_country_info", {"country": "GB", "include": ["names"]})
    assert "UK" in res.data["also_known_as"]


async def test_subdivisions(client):
    res = await client.call_tool("get_country_info", {"country": "US", "include": ["subdivisions"]})
    assert any(s["code"] == "CA" for s in res.data["subdivisions"])


async def test_unsupported_subdivisions_explains_coverage(client):
    res = await client.call_tool("get_country_info", {"country": "Brazil", "include": ["subdivisions"]})
    assert res.data["subdivisions"] is None
    for code in SUBDIVISION_COUNTRIES:
        assert code in res.data["subdivisions_note"]


async def test_unknown_country_errors_with_suggestions(client):
    with pytest.raises(ToolError, match="Germany"):
        await client.call_tool("get_country_info", {"country": "Germny"})


async def test_search_by_region(client):
    res = await client.call_tool("search_countries", {"region": "South America", "limit": 250})
    names = [m["name"] for m in res.data["matches"]]
    assert "Brazil" in names and "Argentina" in names
    assert "France" not in names


async def test_search_by_query(client):
    res = await client.call_tool("search_countries", {"query": "guinea"})
    assert res.data["total"] >= 3
    assert all("guinea" in m["name"].lower() for m in res.data["matches"])


async def test_search_matches_aliases(client):
    res = await client.call_tool("search_countries", {"query": "britain"})
    assert res.data["matches"][0]["alpha2"] == "GB"


async def test_search_truncation_is_signposted(client):
    res = await client.call_tool("search_countries", {"limit": 5})
    assert res.data["shown"] == 5
    assert res.data["total"] > 5
    assert "limit" in res.data["note"]


async def test_search_no_matches_gives_guidance(client):
    res = await client.call_tool("search_countries", {"query": "zzzzzz"})
    assert res.data["total"] == 0
    assert res.data["note"]


async def test_unknown_region_lists_valid_regions(client):
    with pytest.raises(ToolError, match="Europe"):
        await client.call_tool("search_countries", {"region": "Middle Earth"})
