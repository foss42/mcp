async def test_slugify_text(client):
    res = await client.call_tool("slugify_text", {"text": "Grass is green"})
    assert res.data == "grass-is-green"


async def test_slugify_text_custom_sep(client):
    res = await client.call_tool("slugify_text", {"text": "Grass is green", "sep": "+"})
    assert res.data == "grass+is+green"


async def test_phone_to_numeric(client):
    res = await client.call_tool("phone_to_numeric", {"text": "1-800-FLOWERS"})
    assert res.data == "1-800-3569377"


async def test_to_leet(client):
    res = await client.call_tool("to_leet", {"text": "Grass is green"})
    assert res.data


async def test_to_upside_down(client):
    res = await client.call_tool("to_upside_down", {"text": "Grass is green"})
    assert res.data


async def test_to_mirror(client):
    res = await client.call_tool("to_mirror", {"text": "Grass is green"})
    assert res.data
