import asyncio
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)

from api.auth import verify_api_key
from api.metrics import get_system_metrics
from api.models import Server, ServerIn, ServerOut
from api.poller import poll_server, run_poll_loop

servers: dict[int, Server] = {}
next_server_id = 1
poll_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global poll_task
    poll_task = asyncio.create_task(run_poll_loop(servers))
    yield
    poll_task.cancel()
    try:
        await poll_task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="DevOps Monitoring API", version="1.0", lifespan=lifespan)


def to_server_out(server: Server) -> ServerOut:
    return ServerOut(
        id=server.id,
        name=server.name,
        host=server.host,
        port=server.port,
        status=server.status,
    )


@app.get("/health", tags=["System"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics", tags=["Metrics"])
async def metrics() -> dict:
    return get_system_metrics()


@app.websocket("/ws/metrics")
async def websocket_metrics(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(get_system_metrics())
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass


@app.post(
    "/servers",
    response_model=ServerOut,
    status_code=201,
    tags=["Servers"],
)
async def register_server(
    server: ServerIn,
    _: Annotated[str, Depends(verify_api_key)],
) -> ServerOut:
    global next_server_id
    record = Server(
        id=next_server_id,
        name=server.name,
        host=server.host,
        port=server.port,
    )
    servers[next_server_id] = record
    next_server_id += 1
    return to_server_out(record)


@app.get("/servers", response_model=list[ServerOut], tags=["Servers"])
async def list_servers(status: str | None = None) -> list[ServerOut]:
    values = list(servers.values())
    if status:
        values = [server for server in values if server.status == status]
    return [to_server_out(server) for server in values]


@app.get("/servers/{server_id}", response_model=ServerOut, tags=["Servers"])
async def get_server(server_id: int) -> ServerOut:
    if server_id not in servers:
        raise HTTPException(status_code=404, detail="Server not found")
    return to_server_out(servers[server_id])


@app.delete("/servers/{server_id}", status_code=204, tags=["Servers"])
async def delete_server(
    server_id: int,
    _: Annotated[str, Depends(verify_api_key)],
) -> None:
    if server_id not in servers:
        raise HTTPException(status_code=404, detail="Server not found")
    del servers[server_id]


@app.post(
    "/servers/{server_id}/check",
    response_model=ServerOut,
    tags=["Servers"],
)
async def trigger_check(
    server_id: int,
    background_tasks: BackgroundTasks,
) -> ServerOut:
    if server_id not in servers:
        raise HTTPException(status_code=404, detail="Server not found")
    server = servers[server_id]
    background_tasks.add_task(
        poll_server,
        server_id,
        server.base_url(),
        servers,
    )
    return to_server_out(server)
