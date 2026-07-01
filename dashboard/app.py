import os
import time

import httpx
import pandas as pd
import streamlit as st

API_BASE = os.getenv(
    "API_BASE_URL",
    os.getenv("DEVOPS_API_BASE", "http://localhost:8000"),
)
DEFAULT_API_KEY = os.getenv("API_KEY", "dev-secret-change-in-prod")

st.set_page_config(
    page_title="DevOps Monitoring Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
)


@st.cache_data(ttl=2)
def fetch_metrics() -> dict:
    try:
        response = httpx.get(f"{API_BASE}/metrics", timeout=3.0)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        return {"error": str(exc)}


@st.cache_data(ttl=5)
def fetch_servers() -> list[dict]:
    try:
        response = httpx.get(f"{API_BASE}/servers", timeout=3.0)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError:
        return []


def colour_status(row: pd.Series) -> list[str]:
    if row["status"] == "UP":
        return ["background-color: #d4edda"] * len(row)
    if row["status"] == "DEGRADED":
        return ["background-color: #fff3cd"] * len(row)
    if row["status"] == "DOWN":
        return ["background-color: #f8d7da"] * len(row)
    return [""] * len(row)


def register_server(
    name: str,
    host: str,
    port: int,
    api_key: str,
) -> tuple[bool, str]:
    response = httpx.post(
        f"{API_BASE}/servers",
        json={"name": name, "host": host, "port": port},
        headers={"X-API-Key": api_key},
        timeout=5.0,
    )
    if response.status_code == 201:
        fetch_servers.clear()
        return True, f"Server {response.json()['name']} registered"
    return False, f"Error {response.status_code}: {response.text}"


def delete_server(server_id: int, api_key: str) -> tuple[bool, str]:
    response = httpx.delete(
        f"{API_BASE}/servers/{server_id}",
        headers={"X-API-Key": api_key},
        timeout=5.0,
    )
    if response.status_code == 204:
        fetch_servers.clear()
        return True, f"Server {server_id} deleted"
    return False, f"Error {response.status_code}: {response.text}"


def trigger_check(server_id: int) -> tuple[bool, str]:
    response = httpx.post(
        f"{API_BASE}/servers/{server_id}/check",
        timeout=5.0,
    )
    if response.status_code == 200:
        fetch_servers.clear()
        return True, f"Health check triggered for server {server_id}"
    return False, f"Error {response.status_code}: {response.text}"


st.title("DevOps Monitoring Dashboard")

with st.sidebar:
    st.header("Settings")
    api_key = st.text_input("API key", value=DEFAULT_API_KEY, type="password")
    auto_refresh = st.checkbox("Auto-refresh metrics", value=True)

metrics_tab, servers_tab = st.tabs(["Metrics", "Servers"])

with metrics_tab:
    metrics = fetch_metrics()

    if "error" in metrics:
        st.error(f"Cannot reach API: {metrics['error']}")
    else:
        col_cpu, col_memory, col_disk = st.columns(3)
        col_cpu.metric("CPU", f"{metrics['cpu_percent']:.1f}%")
        col_memory.metric(
            "Memory",
            f"{metrics['memory_percent']:.1f}%",
            (
                f"{metrics['memory_used_gb']:.2f} / "
                f"{metrics['memory_total_gb']:.2f} GB"
            ),
        )
        col_disk.metric("Disk", f"{metrics['disk_percent']:.1f}%")

        if "metrics_history" not in st.session_state:
            st.session_state.metrics_history = []

        st.session_state.metrics_history.append(
            {
                "time": pd.Timestamp.now(),
                "cpu_percent": metrics["cpu_percent"],
                "memory_percent": metrics["memory_percent"],
                "disk_percent": metrics["disk_percent"],
            }
        )
        st.session_state.metrics_history = (
            st.session_state.metrics_history[-60:]
        )

        history = pd.DataFrame(
            st.session_state.metrics_history,
        ).set_index("time")
        st.line_chart(
            history[["cpu_percent", "memory_percent", "disk_percent"]]
        )

    refresh_placeholder = st.empty()
    refresh_placeholder.caption(f"Last update: {time.strftime('%H:%M:%S')}")

with servers_tab:
    servers = fetch_servers()

    st.subheader("Registered servers")
    if servers:
        df = pd.DataFrame(servers)
        st.dataframe(
            df.style.apply(colour_status, axis=1),
            use_container_width=True,
        )
    else:
        st.info("No servers registered yet.")

    st.subheader("Add server")
    with st.form("server_form", clear_on_submit=True):
        name = st.text_input("Name", placeholder="api-prod")
        host = st.text_input("Host", placeholder="localhost")
        port = st.number_input(
            "Port",
            min_value=1,
            max_value=65535,
            value=8000,
        )
        submitted = st.form_submit_button("Register")

    if submitted:
        if not name or not host:
            st.error("Name and host are required.")
        else:
            ok, message = register_server(name, host, int(port), api_key)
            st.success(message) if ok else st.error(message)
            if ok:
                st.rerun()

    if servers:
        options = {
            server["id"]: f"{server['id']} - {server['name']}"
            for server in servers
        }
        selected_id = st.selectbox(
            "Server",
            options=list(options),
            format_func=lambda value: options[value],
        )

        check_col, delete_col = st.columns(2)
        if check_col.button("Trigger health check"):
            ok, message = trigger_check(selected_id)
            st.success(message) if ok else st.error(message)
            if ok:
                st.rerun()

        if delete_col.button("Delete server"):
            ok, message = delete_server(selected_id, api_key)
            st.success(message) if ok else st.error(message)
            if ok:
                st.rerun()

if auto_refresh:
    time.sleep(2)
    st.rerun()
