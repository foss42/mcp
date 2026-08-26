import foss42.geo.country as co

from src.errors import call
from src.mcp_app import mcp


@mcp.tool
def list_country_codes() -> dict:
    """List every supported country as a mapping of country name to ISO 3166-1 alpha-2 code."""
    return call(co.country_code_map)


@mcp.tool
def get_country_data(code: str) -> dict:
    """Get World Bank data for a country: land area, population, and female population percent.

    Args:
        code: ISO 3166-1 alpha-2 or alpha-3 country code, e.g. "US" or "USA".
    """
    return call(co.code_to_data, code)


@mcp.tool
def get_country_flag(code: str) -> str:
    """Get the flag emoji for a country.

    Args:
        code: ISO 3166-1 alpha-2 or alpha-3 country code, e.g. "US" or "USA".
    """
    return call(co.code_to_flag, code)


@mcp.tool
def get_country_name(code: str) -> str:
    """Get the popularly used name of a country, e.g. "IN" -> "India".

    Args:
        code: ISO 3166-1 alpha-2 or alpha-3 country code, e.g. "US" or "USA".
    """
    return call(co.code_to_popular_name, code)


@mcp.tool
def get_official_country_name(code: str) -> str:
    """Get the full official name of a country, e.g. "US" -> "United States of America (the)".

    Args:
        code: ISO 3166-1 alpha-2 or alpha-3 country code, e.g. "US" or "USA".
    """
    return call(co.code_to_official_name, code)


@mcp.tool
def get_country_subdivisions(code: str) -> list[dict]:
    """List a country's administrative subdivisions, each with a code, name and category.

    Not every country has subdivision data available.

    Args:
        code: ISO 3166-1 alpha-2 or alpha-3 country code, e.g. "US" or "USA".
    """
    return call(co.code_to_subdivision, code)
