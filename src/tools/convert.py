import foss42.text.translate as tl
from foss42.text.slugify import slugify

from src.errors import call
from src.mcp_app import mcp


@mcp.tool
def slugify_text(text: str, sep: str = "-") -> str:
    """Turn text into a URL-safe slug, e.g. "Grass is green" -> "grass-is-green".

    Args:
        text: The text to slugify.
        sep: Separator placed between words.
    """
    return call(slugify, text, sep)


@mcp.tool
def phone_to_numeric(text: str) -> str:
    """Convert the letters in a phone number to their keypad digits, e.g. "1-800-FLOWERS"."""
    return call(tl.phone2numeric, text)


@mcp.tool
def to_leet(text: str) -> str:
    """Rewrite text in leetspeak, e.g. "leet" -> "1337"."""
    return call(tl.leet, text)


@mcp.tool
def to_upside_down(text: str) -> str:
    """Rewrite text with upside-down Unicode characters."""
    return call(tl.upside_down, text)


@mcp.tool
def to_mirror(text: str) -> str:
    """Rewrite text with mirrored Unicode characters."""
    return call(tl.mirror, text)
