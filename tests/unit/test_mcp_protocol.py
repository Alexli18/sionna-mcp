"""Through a real MCP client over stdio: the server starts, lists its tools, and a call returns parseable JSON.

The other tests call the tool functions directly; this one catches problems in the MCP layer itself
(tool registration, schemas, output validation). It needs no Sionna: sionna_status reports it as missing.
"""
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def _session(tmp_path):
    env = {**os.environ, "SIONNA_ARTIFACTS_ROOT": str(tmp_path / "a"), "SIONNA_SCENES_ROOT": str(tmp_path / "s")}
    params = StdioServerParameters(command=sys.executable, args=["-m", "sionna_mcp"], env=env)
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        tools = await s.list_tools()
        status = await s.call_tool("sionna_status", {})
        bad = await s.call_tool("compute_paths", {"scene_id": "x", "tx_ids": [], "rx_ids": [], "max_depth": 999})
        return tools, status, bad


def test_stdio_round_trip(tmp_path):
    tools, status, bad = asyncio.run(_session(tmp_path))
    assert len(tools.tools) == 16
    assert not status.isError, status.content
    assert "sionna_available" in json.loads(status.content[0].text)
    assert not bad.isError, bad.content
    assert json.loads(bad.content[0].text)["error_code"] == "DEPTH_LIMIT_EXCEEDED"
