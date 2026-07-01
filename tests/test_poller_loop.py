import asyncio

import pytest

from api import poller
from api.models import Server


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_run_poll_loop_polls_servers_then_sleeps(monkeypatch):
    calls = []

    async def fake_poll_server(server_id, url, store):
        calls.append((server_id, url, store))

    async def fake_sleep(interval):
        raise asyncio.CancelledError()

    monkeypatch.setattr(poller, "poll_server", fake_poll_server)
    monkeypatch.setattr(poller.asyncio, "sleep", fake_sleep)
    store = {1: Server(id=1, name="api", host="localhost", port=8000)}

    with pytest.raises(asyncio.CancelledError):
        await poller.run_poll_loop(store, interval=10)

    assert calls == [(1, "http://localhost:8000", store)]
