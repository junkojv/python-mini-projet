import httpx
import pytest

from api import poller
from api.models import Server


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FakeResponse:
    def __init__(self, status_code: int):
        self.status_code = status_code


class FakeAsyncClient:
    status_code = 200
    error: Exception | None = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return None

    async def get(self, url: str):
        if self.error:
            raise self.error
        return FakeResponse(self.status_code)


def test_server_base_url():
    server = Server(id=1, name="api", host="localhost", port=8000)

    assert server.base_url() == "http://localhost:8000"


@pytest.mark.anyio
async def test_poll_server_sets_up(monkeypatch):
    FakeAsyncClient.status_code = 200
    FakeAsyncClient.error = None
    monkeypatch.setattr(poller.httpx, "AsyncClient", FakeAsyncClient)
    store = {1: Server(id=1, name="api", host="localhost", port=8000)}

    await poller.poll_server(1, "http://localhost:8000", store)

    assert store[1].status == "UP"


@pytest.mark.anyio
async def test_poll_server_sets_degraded(monkeypatch):
    FakeAsyncClient.status_code = 500
    FakeAsyncClient.error = None
    monkeypatch.setattr(poller.httpx, "AsyncClient", FakeAsyncClient)
    store = {1: Server(id=1, name="api", host="localhost", port=8000)}

    await poller.poll_server(1, "http://localhost:8000", store)

    assert store[1].status == "DEGRADED"


@pytest.mark.anyio
async def test_poll_server_sets_down(monkeypatch):
    FakeAsyncClient.status_code = 200
    FakeAsyncClient.error = httpx.ConnectError("connection failed")
    monkeypatch.setattr(poller.httpx, "AsyncClient", FakeAsyncClient)
    store = {1: Server(id=1, name="api", host="localhost", port=8000)}

    await poller.poll_server(1, "http://localhost:8000", store)

    assert store[1].status == "DOWN"
