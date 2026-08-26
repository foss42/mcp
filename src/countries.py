"""Country resolution and data assembly.

The old REST API required an exact ISO code on every call, which meant an agent
had to guess one. Guesses fail loudly (``UK``, ``JA``, ``SP`` are not valid
codes) or, worse, silently: ``GE`` is Georgia, not Germany, and ``CH`` is
Switzerland, not China.

foss42 already ships the data needed to avoid guessing entirely - each country
record carries its official name, an optional popular name, both ISO codes, and
optional search aliases (``GB`` lists ``UK`` and ``Britain``). This module folds
all of that into a single lookup index so callers can pass whatever name they
have.
"""

import difflib
import re
import unicodedata
from typing import Optional

import foss42.geo.country as co

from src.errors import ToolError

# Common names foss42's own data does not carry. Without these, "Holland" and
# "Burma" fall through to fuzzy matching, which suggests Poland and Brazil - a
# string-distance artifact that is worse than useless.
EXTRA_ALIASES: dict[str, str] = {
    "holland": "NL",
    "burma": "MM",
    "macedonia": "MK",
    "vatican": "VA",
    "vatican city": "VA",
    "congo kinshasa": "CD",
    "congo brazzaville": "CG",
    "america": "US",
    "republic of ireland": "IE",
    # Constituent countries of the UK. Not ISO countries themselves, but someone
    # typing "Scotland" into a country field means GB.
    "england": "GB",
    "scotland": "GB",
    "wales": "GB",
    "northern ireland": "GB",
}

# Which countries foss42 actually has subdivision data for.
SUBDIVISION_COUNTRIES: tuple[str, ...] = tuple(sorted(co.SUB_SUPPORTED))

# Region name -> alpha-2 codes, flattened across the three levels foss42 models
# (continent, UN subregion, intermediate region). The three levels use disjoint
# names, so a single map is unambiguous.
REGIONS: dict[str, list[str]] = {
    **co.REGION_ALPHA2_MAP,
    **co.SUB_REGION_ALPHA2_MAP,
    **co.INT_REGION_ALPHA2_MAP,
}

REGION_NAMES: tuple[str, ...] = tuple(sorted(REGIONS))


_PUNCTUATION = re.compile(r"[^\w\s]+")
_WHITESPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Reduce a country spelling to a comparable key.

    Strips diacritics, punctuation and the definite article, so "Türkiye",
    "Turkiye", "U.S.A.", "The Netherlands" and "Netherlands (the)" all collapse
    onto keys that match.
    """
    folded = unicodedata.normalize("NFKD", text)
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    folded = _PUNCTUATION.sub(" ", folded.lower())
    folded = _WHITESPACE.sub(" ", folded).strip()
    if folded.startswith("the "):
        folded = folded[4:]
    if folded.endswith(" the"):
        folded = folded[:-4]
    return folded.strip()


def _spellings(record: dict) -> list[str]:
    names = [record[co.KEY_NAME], record[co.KEY_ALPHA2], record[co.KEY_ALPHA3]]
    if co.KEY_POPULAR_NAME in record:
        names.append(record[co.KEY_POPULAR_NAME])
    names.extend(record.get(co.KEY_SEARCH, []))
    return names


def _build_index() -> dict[str, str]:
    """Map every known spelling of a country to its alpha-2 code.

    Keys are normalized. Verified collision-free across all 250 records.
    """
    index: dict[str, str] = {}
    for record in co.COUNTRY_CODES:
        alpha2 = record[co.KEY_ALPHA2]
        for spelling in _spellings(record):
            index[normalize(spelling)] = alpha2
    index.update(EXTRA_ALIASES)
    return index


NAME_INDEX: dict[str, str] = _build_index()

# alpha-2 -> every spelling that maps to it, so search does one pass instead of
# rescanning the whole index per candidate country.
SPELLINGS_OF: dict[str, list[str]] = {}
for _key, _code in NAME_INDEX.items():
    SPELLINGS_OF.setdefault(_code, []).append(_key)

# alpha-2 -> the full foss42 record, so lookups avoid rescanning the list.
_RECORDS: dict[str, dict] = {r[co.KEY_ALPHA2]: r for r in co.COUNTRY_CODES}

# alpha-2 -> (region, subregion) for the region field.
_REGION_OF: dict[str, str] = {
    code: name for name, codes in co.REGION_ALPHA2_MAP.items() for code in codes
}
_SUBREGION_OF: dict[str, str] = {
    code: name for name, codes in co.SUB_REGION_ALPHA2_MAP.items() for code in codes
}


def _label(alpha2: str) -> str:
    return f"{display_name(alpha2)} ({alpha2})"


def _labels(codes) -> str:
    """Distinct, order-preserving labels - fuzzy matching often hits one country
    through several of its spellings."""
    seen: list[str] = []
    for code in codes:
        label = _label(code)
        if label not in seen:
            seen.append(label)
    return ", ".join(seen)


def resolve(query: str) -> str:
    """Resolve a country name, alias, or ISO code to an alpha-2 code.

    Tries an exact match on the normalized spelling, then a substring match, then
    fuzzy matching. Never guesses between several candidates: an ambiguous query
    raises with every candidate named, because silently picking one is the defect
    this module exists to prevent.
    """
    key = normalize(query)
    if not key:
        raise ToolError("Country must not be empty. Pass a name or ISO code, e.g. 'India' or 'IN'.")
    if key in NAME_INDEX:
        return NAME_INDEX[key]

    # Dotted acronyms normalize to spaced letters: "U.S.A." -> "u s a" -> "usa".
    if all(len(token) == 1 for token in key.split()):
        collapsed = key.replace(" ", "")
        if collapsed in NAME_INDEX:
            return NAME_INDEX[collapsed]

    # Substring match: catches "Great Britain" inside the full official name, and
    # surfaces genuine ambiguity such as "Korea".
    partial = {code for spelling, code in NAME_INDEX.items() if key in spelling}
    if len(partial) == 1:
        return partial.pop()
    if len(partial) > 1:
        raise ToolError(
            f"{query!r} matches more than one country: {_labels(sorted(partial))}. "
            "Pass the one you mean, or use search_countries to compare them."
        )

    close = difflib.get_close_matches(key, NAME_INDEX, n=5, cutoff=0.7)
    if close:
        raise ToolError(
            f"No country matches {query!r}. Closest matches: "
            f"{_labels(NAME_INDEX[c] for c in close)}. "
            "Pass one of those, or use search_countries to browse."
        )
    raise ToolError(
        f"No country matches {query!r}. Use search_countries to find the right name or code."
    )


def display_name(alpha2: str) -> str:
    """The name a person would use, preferring the popular name when there is one."""
    record = _RECORDS[alpha2]
    return record.get(co.KEY_POPULAR_NAME, record[co.KEY_NAME])


def phone_code(alpha2: str) -> Optional[str]:
    """International dialing code. ALPHA2_PHONE_MAP stores indices, not codes."""
    idx = co.ALPHA2_PHONE_MAP.get(alpha2)
    if idx is None:
        return None
    return co.PHONE_CODES[idx][co.KEY_INTL_PHONE_CODE]


def summary(alpha2: str) -> dict:
    """The compact record used by search results."""
    return {
        "name": display_name(alpha2),
        "alpha2": alpha2,
        "alpha3": _RECORDS[alpha2][co.KEY_ALPHA3],
        "region": _REGION_OF.get(alpha2),
    }


def details(alpha2: str, fields: list[str]) -> dict:
    """Assemble only the requested fields for one country."""
    record = _RECORDS[alpha2]
    out: dict = {"country": display_name(alpha2), "alpha2": alpha2}

    if "names" in fields:
        out["name"] = display_name(alpha2)
        out["official_name"] = record[co.KEY_NAME]
        aliases = record.get(co.KEY_SEARCH)
        if aliases:
            out["also_known_as"] = list(aliases)
    if "codes" in fields:
        out["alpha3"] = record[co.KEY_ALPHA3]
    if "flag" in fields:
        out["flag"] = co.ALPHA2_FLAG_MAP.get(alpha2)
    if "phone" in fields:
        code = phone_code(alpha2)
        out["intl_phone_code"] = f"+{code}" if code else None
    if "stats" in fields:
        try:
            out["stats"] = co.code_to_data(alpha2)
        except Exception:
            out["stats"] = None
    if "region" in fields:
        out["region"] = _REGION_OF.get(alpha2)
        out["subregion"] = _SUBREGION_OF.get(alpha2)
    if "subdivisions" in fields:
        if alpha2 not in co.SUB_SUPPORTED:
            out["subdivisions"] = None
            out["subdivisions_note"] = (
                f"No subdivision data for {display_name(alpha2)}. "
                f"Available only for: {', '.join(SUBDIVISION_COUNTRIES)}."
            )
        else:
            out["subdivisions"] = co.code_to_subdivision(alpha2)
    return out
