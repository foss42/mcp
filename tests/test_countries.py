"""Resolver tests - this is the reliability claim of the redesign."""

import pytest
from fastmcp.exceptions import ToolError

import foss42.geo.country as co
from src import countries


@pytest.mark.parametrize(
    "query,expected",
    [
        ("India", "IN"),
        ("india", "IN"),
        ("  INDIA  ", "IN"),
        ("IN", "IN"),
        ("IND", "IN"),
        ("UK", "GB"),
        ("Britain", "GB"),
        ("United Kingdom", "GB"),
        ("GB", "GB"),
        ("USA", "US"),
        ("Cape Verde", "CV"),
        ("Ivory Coast", "CI"),
        ("South Korea", "KR"),
    ],
)
def test_resolves_names_aliases_and_codes(query, expected):
    assert countries.resolve(query) == expected


@pytest.mark.parametrize(
    "query,expected",
    [("Germany", "DE"), ("China", "CN"), ("Switzerland", "CH"), ("Georgia", "GE")],
)
def test_no_silent_wrong_answers(query, expected):
    """The old API returned Georgia for a 'GE' guess at Germany, and
    Switzerland for a 'CH' guess at China - silently, with no error."""
    assert countries.resolve(query) == expected


def test_every_record_round_trips():
    """Every name, code and alias in the dataset must resolve to its own country."""
    for record in co.COUNTRY_CODES:
        alpha2 = record[co.KEY_ALPHA2]
        spellings = [record[co.KEY_NAME], alpha2, record[co.KEY_ALPHA3]]
        if co.KEY_POPULAR_NAME in record:
            spellings.append(record[co.KEY_POPULAR_NAME])
        spellings.extend(record.get(co.KEY_SEARCH, []))
        for spelling in spellings:
            assert countries.resolve(spelling) == alpha2, spelling


def test_index_has_no_collisions():
    """No normalized spelling may map to two different countries - that is what
    would let a lookup silently return the wrong one."""
    seen: dict[str, set[str]] = {}
    for record in co.COUNTRY_CODES:
        for spelling in countries._spellings(record):
            seen.setdefault(countries.normalize(spelling), set()).add(record[co.KEY_ALPHA2])
    assert {k: v for k, v in seen.items() if len(v) > 1} == {}


def test_extra_aliases_do_not_shadow_real_data():
    """A curated alias must never override a spelling foss42 already ships."""
    from_data = {
        countries.normalize(s)
        for record in co.COUNTRY_CODES
        for s in countries._spellings(record)
    }
    assert set(countries.EXTRA_ALIASES) & from_data == set()


def test_unknown_country_suggests_alternatives():
    with pytest.raises(ToolError, match="Germany"):
        countries.resolve("Germny")


def test_unknown_country_points_at_search():
    with pytest.raises(ToolError, match="search_countries"):
        countries.resolve("Zzzzzzz")


def test_empty_country_is_rejected():
    with pytest.raises(ToolError, match="must not be empty"):
        countries.resolve("  ")


def test_phone_code_uses_the_index_indirection():
    """ALPHA2_PHONE_MAP stores indices into PHONE_CODES, not the codes themselves."""
    assert countries.phone_code("IN") == "91"
    assert countries.phone_code("US") == "1"
    assert countries.phone_code("GB") == "44"


@pytest.mark.parametrize(
    "query,expected",
    [
        ("Holland", "NL"),
        ("Burma", "MM"),
        ("Macedonia", "MK"),
        ("Vatican City", "VA"),
        ("England", "GB"),
        ("Great Britain", "GB"),
        ("America", "US"),
    ],
)
def test_common_names_foss42_does_not_ship(query, expected):
    assert countries.resolve(query) == expected


@pytest.mark.parametrize(
    "query,expected",
    [
        ("Türkiye", "TR"),
        ("Turkiye", "TR"),
        ("U.S.A.", "US"),
        ("U.A.E.", "AE"),
        ("The Netherlands", "NL"),
        ("  the  netherlands  ", "NL"),
        ("Côte d'Ivoire", "CI"),
    ],
)
def test_normalisation_handles_diacritics_punctuation_and_articles(query, expected):
    assert countries.resolve(query) == expected


def test_ambiguous_query_names_every_candidate():
    """Picking one of several matches silently is the defect this module prevents."""
    with pytest.raises(ToolError) as exc:
        countries.resolve("Korea")
    assert "North Korea (KP)" in str(exc.value)
    assert "South Korea (KR)" in str(exc.value)


def test_suggestions_are_deduplicated():
    """Fuzzy matching hits one country through several spellings; say it once."""
    with pytest.raises(ToolError) as exc:
        countries.resolve("Germny")
    assert str(exc.value).count("Germany (DE)") == 1
