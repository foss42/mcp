from typing import Annotated, Optional

import foss42.text.humanize as hz
from mcp.types import ToolAnnotations
from pydantic import Field, NonNegativeInt

from src.enums import DateUnitsEnum, HumanizeStyle, SystemEnum
from src.errors import ToolError, call
from src.mcp_app import mcp

_READ_ONLY = {
    "readOnlyHint": True,
    "idempotentHint": True,
    "openWorldHint": False,
    "destructiveHint": False,
}

# digits and add_space differ per style; one shared default would be wrong for one of them.
_DEFAULTS = {
    HumanizeStyle.BYTES: {"digits": 0, "add_space": True},
    HumanizeStyle.SOCIAL: {"digits": 1, "add_space": False},
    HumanizeStyle.RANK: {"digits": 0, "add_space": False},
}


@mcp.tool(annotations=ToolAnnotations(title="Humanize a number", **_READ_ONLY))
def humanize_number(
    value: Annotated[
        NonNegativeInt | list[NonNegativeInt],
        Field(
            description=(
                "Number to format, or a list of numbers to format them all in one call. "
                "Must not be negative."
            )
        ),
    ],
    style: Annotated[HumanizeStyle, Field(description="Which formatting to apply.")],
    digits: Annotated[
        Optional[int],
        Field(description="Decimal places. Defaults to 0 for bytes, 1 for social.", ge=0, le=10),
    ] = None,
    system: Annotated[
        SystemEnum, Field(description="Numbering system. 'social' only.")
    ] = SystemEnum.NA,
    spell_out: Annotated[
        bool, Field(description="Write the unit out: '23 megabytes'. 'bytes' only.")
    ] = False,
    add_space: Annotated[
        Optional[bool], Field(description="Space before the unit. Default: True for bytes, False for social.")
    ] = None,
    trailing_zeros: Annotated[bool, Field(description="Keep trailing decimal zeros.")] = False,
) -> str | list[str]:
    """Format a number the way a person would write it.

    - `bytes`: 24117248 -> "23 MB"
    - `social`: 24117248 -> "24.1M"
    - `rank`: 3 -> "3rd", 11 -> "11th", 61 -> "61st"

    Pass a list of numbers to format them all in a single call. Returns a string
    for a single number, a list for a list.

    Every option past `style` is optional - the defaults already match how each
    style is normally written.
    """
    defaults = _DEFAULTS[style]
    digits = defaults["digits"] if digits is None else digits
    add_space = defaults["add_space"] if add_space is None else add_space

    single = not isinstance(value, list)
    values = [value] if single else value
    if not values:
        raise ToolError("Pass at least one number.")

    if style is HumanizeStyle.RANK:
        results = [call(hz.humanize_rank, v) for v in values]
    elif style is HumanizeStyle.BYTES:
        results = [
            call(hz.humanize_bytes, v, digits, spell_out, add_space, trailing_zeros)
            for v in values
        ]
    else:
        results = [
            call(hz.humanize_social, v, digits, system.value, add_space, trailing_zeros)
            for v in values
        ]
    return results[0] if single else results


@mcp.tool(annotations=ToolAnnotations(title="Humanize a timestamp", **_READ_ONLY))
def humanize_time(
    dt: Annotated[str, Field(description="Timestamp to describe, e.g. '2020-12-27T18:31:29'.")],
    dt_ref: Annotated[
        Optional[str], Field(description="Compare against this instead of now.")
    ] = None,
    fmt: Annotated[
        Optional[str], Field(description="strptime format. Default: ISO 8601.")
    ] = None,
    units: Annotated[
        DateUnitsEnum, Field(description="FULL for '2 hours', SHORT for '2 h'.")
    ] = DateUnitsEnum.FULL,
    cutoff_now: Annotated[
        NonNegativeInt, Field(description="Gaps under this many seconds read as 'now'.")
    ] = 1,
    add_adverb: Annotated[bool, Field(description="Append 'ago' / prepend 'in'.")] = False,
    use_article: Annotated[bool, Field(description="'an hour' instead of '1 hour'.")] = False,
    round_down: Annotated[bool, Field(description="Round down rather than to nearest.")] = True,
) -> str:
    """Describe a timestamp relative to another one, e.g. "5 years ago".

    Compares `dt` against `dt_ref`, or against now. Set `add_adverb=true` for
    "5 years ago" rather than a bare "5 years".
    """
    return call(
        hz.humanize_time,
        dt,
        dt_ref,
        fmt,
        units.value,
        cutoff_now,
        add_adverb,
        use_article,
        round_down,
    )
