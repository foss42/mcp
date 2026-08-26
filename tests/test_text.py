import pytest

from src.enums import TextStyle

TEXT = "Grass is green"

EXPECTED = {
    "lower": "grass is green",
    "upper": "GRASS IS GREEN",
    "capital": "Grass Is Green",
    "title": "Grass Is Green",
    "sentence": "Grass is green",
    "swap": "gRASS IS GREEN",
    "flat": "grassisgreen",
    "upper_flat": "GRASSISGREEN",
    "pascal": "GrassIsGreen",
    "camel": "grassIsGreen",
    "snake": "grass_is_green",
    "constant": "GRASS_IS_GREEN",
    "camel_snake": "grass_Is_Green",
    "pascal_snake": "Grass_Is_Green",
    "dot": "grass.is.green",
    "kebab": "grass-is-green",
    "cobol": "GRASS-IS-GREEN",
    "train": "Grass-Is-Green",
    "slug": "grass-is-green",
}


@pytest.mark.parametrize("style,expected", EXPECTED.items())
async def test_known_styles(client, style, expected):
    res = await client.call_tool("transform_text", {"text": TEXT, "style": style})
    assert res.data == expected


async def test_every_style_is_reachable(client):
    """Guards against a style being wired to the wrong foss42 function."""
    for style in TextStyle:
        res = await client.call_tool("transform_text", {"text": TEXT, "style": style.value})
        assert isinstance(res.data, str) and res.data


@pytest.mark.parametrize(
    "style,text,expected",
    [
        ("camel_to_words", "grassIsGreen", "grass is green"),
        ("snake_to_words", "grass_is_green", "grass is green"),
        ("kebab_to_words", "grass-is-green", "grass is green"),
    ],
)
async def test_reverse_styles(client, style, text, expected):
    res = await client.call_tool("transform_text", {"text": text, "style": style})
    assert res.data == expected


async def test_batch_input_returns_a_list(client):
    res = await client.call_tool(
        "transform_text", {"text": ["user_id", "first_name"], "style": "camel"}
    )
    assert res.data == ["userId", "firstName"]


@pytest.mark.parametrize("text", ["user_id", "user-id", "user id", "userId", "USER_ID"])
async def test_identifier_styles_normalise_delimiters(client, text):
    """foss42 alone splits on whitespace only, so camel_case('user_id') is a no-op."""
    res = await client.call_tool("transform_text", {"text": text, "style": "camel"})
    assert res.data == "userId"


async def test_acronyms_split_correctly(client):
    res = await client.call_tool("transform_text", {"text": "XMLHttpRequest", "style": "snake"})
    assert res.data == "xml_http_request"


async def test_prose_styles_are_not_normalised(client):
    res = await client.call_tool("transform_text", {"text": "user_id", "style": "upper"})
    assert res.data == "USER_ID"


async def test_slug_separator(client):
    res = await client.call_tool(
        "transform_text", {"text": TEXT, "style": "slug", "separator": "+"}
    )
    assert res.data == "grass+is+green"


async def test_phone_to_numeric(client):
    res = await client.call_tool(
        "transform_text", {"text": "1-800-FLOWERS", "style": "phone_to_numeric"}
    )
    assert res.data == "1-800-3569377"
