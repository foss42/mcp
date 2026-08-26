from typing import Optional

import foss42.text.humanize as hz
from pydantic import NonNegativeInt

from src.enums import DateUnitsEnum, SystemEnum
from src.errors import call
from src.mcp_app import mcp


@mcp.tool
def humanize_bytes(
    num: NonNegativeInt,
    digits: int = 0,
    prefix: bool = False,
    add_space: bool = True,
    trailing_zeros: bool = False,
) -> str:
    """Format a byte count as a human readable size, e.g. 24117248 -> "23 MB".

    Args:
        num: Size in bytes. Must not be negative.
        digits: Number of decimal places to keep.
        prefix: Spell the unit out ("23 megabytes") instead of using its symbol ("23 MB").
        add_space: Put a space between the number and the unit.
        trailing_zeros: Keep trailing zeros in the decimal part.
    """
    return call(hz.humanize_bytes, num, digits, prefix, add_space, trailing_zeros)


@mcp.tool
def humanize_social(
    num: NonNegativeInt,
    digits: int = 1,
    system: SystemEnum = SystemEnum.na,
    add_space: bool = False,
    trailing_zeros: bool = False,
) -> str:
    """Abbreviate a large number the way social platforms do, e.g. 24117248 -> "24.1M".

    Args:
        num: The number to abbreviate. Must not be negative.
        digits: Number of decimal places to keep.
        system: Numbering system - NA (million/billion), UK, or SS (short scale).
        add_space: Put a space between the number and the suffix.
        trailing_zeros: Keep trailing zeros in the decimal part.
    """
    return call(hz.humanize_social, num, digits, system, add_space, trailing_zeros)


@mcp.tool
def humanize_rank(num: NonNegativeInt) -> str:
    """Turn a number into its ordinal rank, e.g. 3 -> "3rd", 61 -> "61st".

    Args:
        num: The rank to format. Must not be negative.
    """
    return call(hz.humanize_rank, num)


@mcp.tool
def humanize_time(
    dt: str,
    dt_ref: Optional[str] = None,
    fmt: Optional[str] = None,
    units: DateUnitsEnum = DateUnitsEnum.full,
    cutoff_now: NonNegativeInt = 1,
    add_adverb: bool = False,
    use_article: bool = False,
    round_down: bool = True,
) -> str:
    """Describe a timestamp relative to another one, e.g. "2 hours ago".

    Args:
        dt: The timestamp to describe, e.g. "2020-12-27T18:31:29".
        dt_ref: Timestamp to compare against. Defaults to now.
        fmt: strptime format for dt and dt_ref. Defaults to ISO 8601.
        units: FULL for "2 hours", SHORT for "2h".
        cutoff_now: Differences below this many seconds read as "now".
        add_adverb: Append "ago" / prepend "in".
        use_article: Use "an hour" instead of "1 hour".
        round_down: Round the difference down rather than to nearest.
    """
    return call(
        hz.humanize_time,
        dt,
        dt_ref,
        fmt,
        units,
        cutoff_now,
        add_adverb,
        use_article,
        round_down,
    )
