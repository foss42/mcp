from typing import Callable, TypeVar

from fastmcp.exceptions import ToolError

T = TypeVar("T")


def call(func: Callable[..., T], *args, **kwargs) -> T:
    """Run a foss42 function, translating its failures into ToolError.

    FastMCP only forwards ToolError messages to the client; every other
    exception is masked behind a generic message. foss42 signals bad input
    with ValueError and unsupported input with NotImplementedError, both of
    which carry a message worth showing to the caller.
    """
    try:
        return func(*args, **kwargs)
    except (ValueError, NotImplementedError) as e:
        raise ToolError(str(e)) from e
    except Exception as e:
        raise ToolError(f"{func.__name__} failed: {e}") from e
