"""sionna-mcp: the MCP server (stdio). Entry points: `sionna-mcp`, `python -m sionna_mcp`."""
from __future__ import annotations

import inspect
import json
from functools import wraps

from mcp.server.fastmcp import FastMCP

from sionna_mcp.config import config  # noqa: F401 — init dirs on import
from sionna_mcp.schemas.errors import make_error
from sionna_mcp.services.scene_manager import MCPError
from sionna_mcp.tools.antennas import set_antenna_array
from sionna_mcp.tools.channel import extract_cfr_tool, extract_cir_tool, extract_csi_tool
from sionna_mcp.tools.dataset import export_dataset, get_artifact, run_trajectory
from sionna_mcp.tools.nodes import add_drone_receiver, add_receiver, add_transmitter, update_node_pose
from sionna_mcp.tools.noise import inject_noise
from sionna_mcp.tools.ray_tracing import compute_paths
from sionna_mcp.tools.scene import inspect_scene, load_scene

# Tool imports
from sionna_mcp.tools.status import sionna_status

mcp = FastMCP("sionna-mcp")


def _wrap(fn):
    """Convert MCPError / unexpected exceptions to error dicts and JSON-serialize."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            result = fn(*args, **kwargs)
            return json.dumps(result)
        except MCPError as e:
            return json.dumps(make_error(e.code, e.message))
        except Exception as e:
            return json.dumps(make_error("INTERNAL_ERROR", str(e), exc=e))
    # The real parameters give FastMCP the input schema; the return type must say str, because the wrapper returns
    # JSON text (with the tool's "-> dict", newer mcp versions validate the text against a dict schema and fail).
    wrapper.__signature__ = inspect.signature(fn).replace(return_annotation=str)
    wrapper.__annotations__ = {**getattr(fn, "__annotations__", {}), "return": str}
    return wrapper


# Environment and scenes
mcp.tool()(_wrap(sionna_status))
mcp.tool()(_wrap(load_scene))
mcp.tool()(_wrap(inspect_scene))

# Transmitters, receivers, drones
mcp.tool()(_wrap(add_transmitter))
mcp.tool()(_wrap(add_receiver))
mcp.tool()(_wrap(add_drone_receiver))
mcp.tool()(_wrap(update_node_pose))

# Antenna arrays
mcp.tool()(_wrap(set_antenna_array))

# Ray tracing and channel extraction
mcp.tool()(_wrap(compute_paths))
mcp.tool()(_wrap(extract_cir_tool))
mcp.tool()(_wrap(extract_cfr_tool))
mcp.tool()(_wrap(extract_csi_tool))

# Datasets
mcp.tool()(_wrap(run_trajectory))
mcp.tool()(_wrap(export_dataset))
mcp.tool()(_wrap(get_artifact))

# Sim-to-real: noise injection
mcp.tool()(_wrap(inject_noise))


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
