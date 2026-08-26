from enum import Enum


class TextStyle(str, Enum):
    """Every text transformation this server can apply.

    Grouped as: word-boundary case styles, programming identifier styles,
    identifier-to-words splitters, and novelty transforms.
    """

    # Case styles that preserve spaces
    LOWER = "lower"
    UPPER = "upper"
    CAPITAL = "capital"
    TITLE = "title"
    SENTENCE = "sentence"
    SWAP = "swap"

    # Programming identifier styles
    FLAT = "flat"
    UPPER_FLAT = "upper_flat"
    PASCAL = "pascal"
    CAMEL = "camel"
    SNAKE = "snake"
    CONSTANT = "constant"
    CAMEL_SNAKE = "camel_snake"
    PASCAL_SNAKE = "pascal_snake"
    DOT = "dot"
    KEBAB = "kebab"
    COBOL = "cobol"
    TRAIN = "train"

    # Identifier -> readable words
    CAMEL_TO_WORDS = "camel_to_words"
    SNAKE_TO_WORDS = "snake_to_words"
    KEBAB_TO_WORDS = "kebab_to_words"

    # Other transforms
    SLUG = "slug"
    LEET = "leet"
    UPSIDE_DOWN = "upside_down"
    MIRROR = "mirror"
    PHONE_TO_NUMERIC = "phone_to_numeric"


class CountryField(str, Enum):
    """Selectable fields for `get_country_info`."""

    NAMES = "names"
    CODES = "codes"
    FLAG = "flag"
    PHONE = "phone"
    STATS = "stats"
    REGION = "region"
    SUBDIVISIONS = "subdivisions"


class HumanizeStyle(str, Enum):
    """Which kind of number formatting `humanize_number` should apply."""

    BYTES = "bytes"
    SOCIAL = "social"
    RANK = "rank"


class SystemEnum(str, Enum):
    """Numbering system used to abbreviate large numbers."""

    NA = "NA"
    UK = "UK"
    SS = "SS"


class DateUnitsEnum(str, Enum):
    """Verbosity of the time units in a humanized duration."""

    FULL = "FULL"
    SHORT = "SHORT"
