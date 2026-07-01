import asyncio

import httpx

from api.models import Server


async def poll_server(
    server_id: int,
    url: str,
    store: dict[int, Server],
) -> None:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{url}/health")
        status = "UP" if response.status_code == 200 else "DEGRADED"
    except httpx.HTTPError:
        status = "DOWN"

    if server_id in store:
        store[server_id].status = status


async def run_poll_loop(store: dict[int, Server], interval: int = 10) -> None:
    while True:
        if store:
            tasks = [
                poll_server(server_id, server.base_url(), store)
                for server_id, server in store.items()
            ]
            await asyncio.gather(*tasks)
        await asyncio.sleep(interval)
