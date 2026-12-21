from contextlib import asynccontextmanager
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


@asynccontextmanager
async def connect(url, token):
    async with httpx.AsyncClient(
        headers={"Authorization": "Bearer " + token}, timeout=20, trust_env=False
    ) as client:
        async with streamable_http_client(url + "/mcp", http_client=client) as (
            read,
            write,
            _,
        ):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session
