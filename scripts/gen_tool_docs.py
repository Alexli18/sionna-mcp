"""Regenerate docs/tools.md from the live MCP tool schemas: python scripts/gen_tool_docs.py (no Sionna needed)."""
import asyncio
import inspect
import json
from pathlib import Path

from sionna_mcp.server import mcp

GROUPS = [
    ("Environment and scenes", ["sionna_status", "load_scene", "inspect_scene"]),
    ("Transmitters, receivers, drones", ["add_transmitter", "add_receiver", "add_drone_receiver", "update_node_pose"]),
    ("Antenna arrays", ["set_antenna_array"]),
    ("Ray tracing and channel extraction",
     ["compute_paths", "extract_cir_tool", "extract_cfr_tool", "extract_csi_tool"]),
    ("Datasets", ["run_trajectory", "export_dataset", "get_artifact"]),
    ("Sim-to-real", ["inject_noise"]),
]


def type_of(p: dict) -> str:
    if "anyOf" in p:
        return " \\| ".join(type_of(x) for x in p["anyOf"])
    if p.get("type") == "array":
        return f"list[{type_of(p.get('items', {}))}]"
    return p.get("type", "any")


def main() -> None:
    tools = {t.name: t for t in asyncio.run(mcp.list_tools())}
    grouped = [n for _, names in GROUPS for n in names]
    assert sorted(grouped) == sorted(tools), "update GROUPS: tools were added or removed"
    out = ["# Tool reference", "",
           "Generated from the server's own MCP schemas by `scripts/gen_tool_docs.py`; do not edit by hand.",
           "Every tool returns a JSON object: `{\"status\": \"success\", ...}` or an error (see the README).", ""]
    for title, names in GROUPS:
        out += [f"## {title}", ""]
        for n in names:
            t = tools[n]
            schema = t.inputSchema
            req = set(schema.get("required", []))
            out += [f"### `{n}`", "", inspect.cleandoc(t.description or ""), ""]
            props = schema.get("properties", {})
            if not props:
                out += ["No parameters.", ""]
                continue
            out += ["| parameter | type | default |", "|---|---|---|"]
            for k, p in props.items():
                default = "**required**" if k in req else f"`{json.dumps(p.get('default'))}`"
                out.append(f"| `{k}` | {type_of(p)} | {default} |")
            out.append("")
    Path(__file__).resolve().parents[1].joinpath("docs", "tools.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
