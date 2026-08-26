import re
from typing import Annotated, Callable

import foss42.text.convert as cc
import foss42.text.translate as tl
from foss42.text.slugify import slugify
from mcp.types import ToolAnnotations
from pydantic import Field

from src.enums import TextStyle
from src.errors import call
from src.mcp_app import mcp

# foss42's case functions split on whitespace only, so camel_case("user_id")
# returns "user_id" unchanged - a silent no-op on the most common input there is.
# Normalising to space-separated words first makes user_id, user-id and userId
# all convert identically, which is what any caller expects.
_SEPARATORS = re.compile(r"[_\-.\s]+")
_CAMEL_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")

# Styles that build an identifier, and so need normalised word boundaries.
# Prose styles (lower/upper/capital/title/sentence/swap) and the novelty
# transforms operate on the raw text instead.
_IDENTIFIER_STYLES = frozenset({
    TextStyle.FLAT, TextStyle.UPPER_FLAT, TextStyle.PASCAL, TextStyle.CAMEL,
    TextStyle.SNAKE, TextStyle.CONSTANT, TextStyle.CAMEL_SNAKE,
    TextStyle.PASCAL_SNAKE, TextStyle.DOT, TextStyle.KEBAB, TextStyle.COBOL,
    TextStyle.TRAIN, TextStyle.SLUG,
})


def _to_words(text: str) -> str:
    """Split an identifier or phrase into space-separated words."""
    words: list[str] = []
    for part in _SEPARATORS.split(text):
        if part:
            words.extend(w for w in _CAMEL_BOUNDARY.split(part) if w)
    return " ".join(words) if words else text


# One dispatch table replaces 25 near-identical tools.
_STYLES: dict[TextStyle, Callable[[str], str]] = {
    TextStyle.LOWER: cc.lower_case,
    TextStyle.UPPER: cc.upper_case,
    TextStyle.CAPITAL: cc.capital_case,
    TextStyle.TITLE: cc.title_case,
    TextStyle.SENTENCE: cc.sentence_case,
    TextStyle.SWAP: cc.swap_case,
    TextStyle.FLAT: cc.flat_case,
    TextStyle.UPPER_FLAT: cc.upper_flat_case,
    TextStyle.PASCAL: cc.pascal_case,
    TextStyle.CAMEL: cc.camel_case,
    TextStyle.SNAKE: cc.snake_case,
    TextStyle.CONSTANT: cc.constant_case,
    TextStyle.CAMEL_SNAKE: cc.camel_snake_case,
    TextStyle.PASCAL_SNAKE: cc.pascal_snake_case,
    TextStyle.DOT: cc.dot_case,
    TextStyle.KEBAB: cc.kebab_case,
    TextStyle.COBOL: cc.cobol_case,
    TextStyle.TRAIN: cc.train_case,
    TextStyle.CAMEL_TO_WORDS: cc.camel_to_lower,
    TextStyle.SNAKE_TO_WORDS: cc.snake_to_lower,
    TextStyle.KEBAB_TO_WORDS: cc.kebab_to_lower,
    TextStyle.LEET: tl.leet,
    TextStyle.UPSIDE_DOWN: tl.upside_down,
    TextStyle.MIRROR: tl.mirror,
    TextStyle.PHONE_TO_NUMERIC: tl.phone2numeric,
}


@mcp.tool(
    annotations=ToolAnnotations(
        title="Transform text",
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=False,
        destructiveHint=False,
    )
)
def transform_text(
    text: Annotated[
        str | list[str],
        Field(description="Text to transform. Pass a list to convert many strings in one call."),
    ],
    style: Annotated[TextStyle, Field(description="Which transformation to apply.")],
    separator: Annotated[
        str,
        Field(description="Word separator, used only by the 'slug' style.", max_length=8),
    ] = "-",
) -> str | list[str]:
    """Convert text between naming conventions and other text styles.

    Pass a list of strings to transform them all in a single call.
    Returns a string for string input, a list for list input.

    Styles, using "Grass is green" as input:

    | style | result | style | result |
    | --- | --- | --- | --- |
    | `lower` | grass is green | `constant` | GRASS_IS_GREEN |
    | `upper` | GRASS IS GREEN | `camel_snake` | grass_Is_Green |
    | `capital` | Grass Is Green | `pascal_snake` | Grass_Is_Green |
    | `title` | Grass Is Green | `dot` | grass.is.green |
    | `sentence` | Grass is green | `kebab` | grass-is-green |
    | `swap` | gRASS IS GREEN | `cobol` | GRASS-IS-GREEN |
    | `flat` | grassisgreen | `train` | Grass-Is-Green |
    | `upper_flat` | GRASSISGREEN | `slug` | grass-is-green |
    | `pascal` | GrassIsGreen | `camel` | grassIsGreen |
    | `snake` | grass_is_green | | |

    Novelty styles: `leet`, `upside_down`, `mirror`.

    Identifier styles normalise the input first, so `user_id`, `user-id`,
    `user id` and `userId` all yield the same result. Acronyms are handled:
    `XMLHttpRequest` -> `xml_http_request` in snake.

    Reverse styles turn an identifier back into words: `camel_to_words`
    (grassIsGreen -> grass is green), `snake_to_words`, `kebab_to_words`.

    `phone_to_numeric` maps phone-keypad letters to digits
    (1-800-FLOWERS -> 1-800-3569377).
    """
    items = [text] if isinstance(text, str) else text
    if style in _IDENTIFIER_STYLES:
        items = [_to_words(item) for item in items]

    if style is TextStyle.SLUG:
        results = [call(slugify, item, separator) for item in items]
    else:
        func = _STYLES[style]
        results = [call(func, item) for item in items]

    return results[0] if isinstance(text, str) else results
