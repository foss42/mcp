from typing import Annotated, Optional

from mcp.types import ToolAnnotations
from pydantic import Field

from src import countries
from src.enums import CountryField
from src.errors import ToolError
from src.mcp_app import mcp

def _read_only(title: str) -> ToolAnnotations:
    return ToolAnnotations(
        title=title,
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=False,
        destructiveHint=False,
    )

_DEFAULT_FIELDS = [
    CountryField.NAMES,
    CountryField.CODES,
    CountryField.FLAG,
    CountryField.STATS,
]


@mcp.tool(annotations=_read_only("Get country info"))
def get_country_info(
    country: Annotated[
        str | list[str],
        Field(
            description=(
                "Country name, alias, or ISO code - 'India', 'IN', 'IND', 'UK', 'Britain' "
                "all work, case-insensitive. Pass a list to look up several at once."
            )
        ),
    ],
    include: Annotated[
        Optional[list[CountryField]],
        Field(
            description=(
                "Which fields to return. Defaults to names, codes, flag and stats. "
                "'subdivisions' has data for only 11 countries: "
                "AE, AU, CA, CH, CN, ES, IN, JP, KR, SG, US."
            )
        ),
    ] = None,
) -> dict | list[dict]:
    """Look up a country by name, alias, or ISO code and return the fields you ask for.

    You do not need to know the ISO code - pass whatever name you have and it is
    resolved for you. This is the tool to use for flags, population and area,
    international dialing codes, official vs common names, region, and state or
    province lists.

    Available `include` fields:

    - `names` - common name, official name, aliases
    - `codes` - ISO alpha-2 and alpha-3
    - `flag` - flag emoji
    - `phone` - dialing code, e.g. "+44"
    - `stats` - area, population, female population percent (World Bank)
    - `region` - continent and UN subregion
    - `subdivisions` - states/provinces, each with code, name and category

    Ask only for what you need; every field you omit is context you save.
    """
    if include is not None and not include:
        raise ToolError(
            "Pass at least one field in `include`, or omit it to use the defaults."
        )
    fields = [f.value for f in (include if include is not None else _DEFAULT_FIELDS)]
    queries = [country] if isinstance(country, str) else country
    if not queries:
        raise ToolError("Pass at least one country name or code.")

    results = [countries.details(countries.resolve(q), fields) for q in queries]
    return results[0] if isinstance(country, str) else results


@mcp.tool(annotations=_read_only("Search countries"))
def search_countries(
    query: Annotated[
        Optional[str],
        Field(description="Substring to match against country names and aliases, e.g. 'guinea'."),
    ] = None,
    region: Annotated[
        Optional[str],
        Field(
            description=(
                "Filter by region. Continents: Africa, Americas, Asia, Europe, Oceania. "
                "Also accepts UN subregions such as 'South America', 'Western Europe', "
                "'Southern Asia', 'Caribbean'."
            )
        ),
    ] = None,
    limit: Annotated[
        int, Field(description="Maximum matches to return.", ge=1, le=250)
    ] = 25,
) -> dict:
    """Find countries by partial name or by region, when you don't know the exact name.

    Use this to browse or disambiguate; use `get_country_info` once you know which
    country you want. Passing neither `query` nor `region` lists all countries,
    which is rarely what you want - filter instead.

    Returns `{matches: [{name, alpha2, alpha3, region}], total, shown}` plus a
    `note` when results were truncated.
    """
    if region is not None:
        matched = next(
            (codes for name, codes in countries.REGIONS.items() if name.lower() == region.lower().strip()),
            None,
        )
        if matched is None:
            raise ToolError(
                f"Unknown region {region!r}. Valid regions: {', '.join(countries.REGION_NAMES)}."
            )
        codes = list(matched)
    else:
        codes = sorted(countries.SPELLINGS_OF)

    if query:
        needle = countries.normalize(query)
        codes = [
            code
            for code in codes
            if any(needle in spelling for spelling in countries.SPELLINGS_OF.get(code, ()))
        ]

    matches = sorted((countries.summary(c) for c in set(codes)), key=lambda m: m["name"])
    total = len(matches)
    shown = matches[:limit]

    result: dict = {"matches": shown, "total": total, "shown": len(shown)}
    if total == 0:
        result["note"] = (
            f"No countries matched. Check the spelling, or drop the "
            f"{'region' if region else 'query'} filter to broaden the search."
        )
    elif total > len(shown):
        result["note"] = (
            f"Showing {len(shown)} of {total}. Narrow `query` or raise `limit` to see more."
        )
    return result
