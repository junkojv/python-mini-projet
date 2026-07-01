import asyncio

import pytest
from fastapi import HTTPException, WebSocketDisconnect

from api import main
from api.models import Server


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FakeBackgroundTasks:
    def __init__(self):
        self.tasks = []

    def add_task(self, func, *args):
        self.tasks.append((func, args))


class FakeWebSocket:
    def __init__(self):
        self.accepted = False
        self.frames = []

    async def accept(self):
        self.accepted = True

    async def send_json(self, payload):
        self.frames.append(payload)
        raise WebSocketDisconnect()


@pytest.fixture(autouse=True)
def reset_store():
    main.servers.clear()
    main.next_server_id = 1


@pytest.mark.anyio
async def test_trigger_check_adds_background_task():
    server = Server(id=1, name="api", host="localhost", port=8000)
    main.servers[1] = server
    background_tasks = FakeBackgroundTasks()

    response = await main.trigger_check(1, background_tasks)

    assert response.id == 1
    assert len(background_tasks.tasks) == 1
    func, args = background_tasks.tasks[0]
    assert func is main.poll_server
    assert args == (1, "http://localhost:8000", main.servers)


@pytest.mark.anyio
async def test_trigger_check_missing_server_raises_404():
    with pytest.raises(HTTPException) as exc:
        await main.trigger_check(999, FakeBackgroundTasks())

    assert exc.value.status_code == 404


@pytest.mark.anyio
async def test_websocket_metrics_sends_one_frame_then_disconnects(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_system_metrics",
        lambda: {"cpu_percent": 1, "memory_percent": 2, "disk_percent": 3},
    )
    websocket = FakeWebSocket()

    await main.websocket_metrics(websocket)

    assert websocket.accepted is True
    assert websocket.frames == [
        {"cpu_percent": 1, "memory_percent": 2, "disk_percent": 3}
    ]


@pytest.mark.anyio
async def test_lifespan_starts_and_cancels_poll_task(monkeypatch):
    started = asyncio.Event()

    async def fake_run_poll_loop(store):
        started.set()
        while True:
            await asyncio.sleep(1)

    monkeypatch.setattr(main, "run_poll_loop", fake_run_poll_loop)

    async with main.lifespan(main.app):
        await asyncio.wait_for(started.wait(), timeout=1)
        assert main.poll_task is not None
        assert main.poll_task.done() is False

    assert main.poll_task.cancelled() is True
