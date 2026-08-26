import pytest
from fastmcp import Client

from src.mcp_app import mcp
from src.tools import case_convert, convert, country, humanize  # noqa: F401


@pytest.fixture
async def client():
    async with Client(mcp) as c:
        yield c
