from enum import Enum


class SystemEnum(str, Enum):
    """Numbering system used to abbreviate large numbers."""

    na = "NA"
    uk = "UK"
    ss = "SS"


class DateUnitsEnum(str, Enum):
    """Verbosity of the time units in a humanized duration."""

    full = "FULL"
    short = "SHORT"
