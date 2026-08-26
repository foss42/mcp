import pytest

TEXT = "Grass is green"

EXPECTED = {
    "to_lower_case": "grass is green",
    "to_upper_case": "GRASS IS GREEN",
    "to_snake_case": "grass_is_green",
    "to_kebab_case": "grass-is-green",
    "to_constant_case": "GRASS_IS_GREEN",
    "to_dot_case": "grass.is.green",
    "to_camel_case": "grassIsGreen",
    "to_pascal_case": "GrassIsGreen",
    "to_flat_case": "grassisgreen",
}

OTHER_TOOLS = [
    "to_capital_case",
    "to_title_case",
    "to_sentence_case",
    "to_swap_case",
    "to_camel_snake_case",
    "to_pascal_snake_case",
    "to_cobol_case",
    "to_train_case",
]


@pytest.mark.parametrize("tool,expected", EXPECTED.items())
async def test_known_conversions(client, tool, expected):
    res = await client.call_tool(tool, {"text": TEXT})
    assert res.data == expected


@pytest.mark.parametrize("tool", OTHER_TOOLS)
async def test_remaining_conversions_return_text(client, tool):
    res = await client.call_tool(tool, {"text": TEXT})
    assert res.data


@pytest.mark.parametrize(
    "tool,text",
    [
        ("camel_to_lower_case", "grassIsGreen"),
        ("snake_to_lower_case", "grass_is_green"),
        ("kebab_to_lower_case", "grass-is-green"),
    ],
)
async def test_reverse_conversions(client, tool, text):
    res = await client.call_tool(tool, {"text": text})
    assert res.data == "grass is green"
