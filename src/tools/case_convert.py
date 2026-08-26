from typing import Callable

import foss42.text.convert as cc

from src.errors import call
from src.mcp_app import mcp


def _convert(text: str, func: Callable) -> str:
    return call(func, text)


@mcp.tool
def to_lower_case(text: str) -> str:
    """Convert text to all characters lowercased, e.g. "Grass Is Green" -> "grass is green"."""
    return _convert(text, cc.lower_case)


@mcp.tool
def to_upper_case(text: str) -> str:
    """Convert text to all characters uppercased, e.g. "Grass is green" -> "GRASS IS GREEN"."""
    return _convert(text, cc.upper_case)


@mcp.tool
def to_capital_case(text: str) -> str:
    """Convert text to every word capitalized, e.g. "grass is green" -> "Grass Is Green"."""
    return _convert(text, cc.capital_case)


@mcp.tool
def to_title_case(text: str) -> str:
    """Convert text to title case, capitalizing every word except minor ones, e.g. "the grass is green" -> "The Grass Is Green"."""
    return _convert(text, cc.title_case)


@mcp.tool
def to_sentence_case(text: str) -> str:
    """Convert text to sentence case, capitalizing only the first word, e.g. "GRASS IS GREEN" -> "Grass is green"."""
    return _convert(text, cc.sentence_case)


@mcp.tool
def to_swap_case(text: str) -> str:
    """Convert text to the case of every character swapped, e.g. "Grass is Green" -> "gRASS IS gREEN"."""
    return _convert(text, cc.swap_case)


@mcp.tool
def to_flat_case(text: str) -> str:
    """Convert text to flatcase, e.g. "Grass is green" -> "grassisgreen"."""
    return _convert(text, cc.flat_case)


@mcp.tool
def to_pascal_case(text: str) -> str:
    """Convert text to PascalCase, e.g. "grass is green" -> "GrassIsGreen"."""
    return _convert(text, cc.pascal_case)


@mcp.tool
def to_camel_case(text: str) -> str:
    """Convert text to camelCase, e.g. "grass is green" -> "grassIsGreen"."""
    return _convert(text, cc.camel_case)


@mcp.tool
def to_snake_case(text: str) -> str:
    """Convert text to snake_case, e.g. "Grass is green" -> "grass_is_green"."""
    return _convert(text, cc.snake_case)


@mcp.tool
def to_constant_case(text: str) -> str:
    """Convert text to CONSTANT_CASE, e.g. "Grass is green" -> "GRASS_IS_GREEN"."""
    return _convert(text, cc.constant_case)


@mcp.tool
def to_camel_snake_case(text: str) -> str:
    """Convert text to camel_Snake_Case, e.g. "grass is green" -> "grass_Is_Green"."""
    return _convert(text, cc.camel_snake_case)


@mcp.tool
def to_pascal_snake_case(text: str) -> str:
    """Convert text to Pascal_Snake_Case, e.g. "grass is green" -> "Grass_Is_Green"."""
    return _convert(text, cc.pascal_snake_case)


@mcp.tool
def to_dot_case(text: str) -> str:
    """Convert text to dot.case, e.g. "Grass is green" -> "grass.is.green"."""
    return _convert(text, cc.dot_case)


@mcp.tool
def to_kebab_case(text: str) -> str:
    """Convert text to kebab-case, e.g. "Grass is green" -> "grass-is-green"."""
    return _convert(text, cc.kebab_case)


@mcp.tool
def to_cobol_case(text: str) -> str:
    """Convert text to COBOL-CASE, e.g. "Grass is green" -> "GRASS-IS-GREEN"."""
    return _convert(text, cc.cobol_case)


@mcp.tool
def to_train_case(text: str) -> str:
    """Convert text to Train-Case, e.g. "grass is green" -> "Grass-Is-Green"."""
    return _convert(text, cc.train_case)


@mcp.tool
def camel_to_lower_case(text: str) -> str:
    """Convert text to camelCase text split into lowercase words, e.g. "grassIsGreen" -> "grass is green"."""
    return _convert(text, cc.camel_to_lower)


@mcp.tool
def snake_to_lower_case(text: str) -> str:
    """Convert text to snake_case text split into lowercase words, e.g. "grass_is_green" -> "grass is green"."""
    return _convert(text, cc.snake_to_lower)


@mcp.tool
def kebab_to_lower_case(text: str) -> str:
    """Convert text to kebab-case text split into lowercase words, e.g. "grass-is-green" -> "grass is green"."""
    return _convert(text, cc.kebab_to_lower)
