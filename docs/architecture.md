# Architecture

sionna-mcp is a thin, typed layer between an MCP client and Sionna RT. The agent never writes Sionna code; it calls
tools with plain JSON arguments and gets JSON back, plus files on disk for anything larger than a few numbers.

```text
MCP client (Claude Code, Claude Desktop, Cursor, …)
   │  stdio, JSON-RPC
   ▼
sionna_mcp/server.py     FastMCP app; registers the tools; turns every result or exception into a JSON object
   │
   ▼
sionna_mcp/tools/        one module per tool group; validates arguments and limits, looks up IDs
   │
   ├── services/         in-process state and files
   │     scene_manager   scenes by scene_id: the Sionna Scene, its nodes and antenna arrays
   │     job_manager     ray-tracing results by job_id: the Paths object, its settings, its folder
   │     artifact_store  files under SIONNA_ARTIFACTS_ROOT, addressed as sionna://… URIs
   │     sionna_runner   builds Sionna objects (Transmitter, Receiver, PlanarArray), picks the Mitsuba backend
   │
   └── simulations/      the Sionna work itself: PathSolver, CIR/CFR/CSI extraction, trajectories, noise, propellers
```

## State

Scenes and jobs live in memory, keyed by IDs the tools return (`scene_id` is chosen by the caller, `job_id` and
`dataset_id` are generated). They last as long as the server process; the MCP client starts one process per session.
Everything an agent may want later is written to disk as an artifact and referred to by a `sionna://` URI, which
`get_artifact` resolves to a local path.

```text
SIONNA_ARTIFACTS_ROOT/
  jobs/rt_job_…/            cir.npz, cfr.npy, csi.npy of one compute_paths job
  datasets/ds_…/sample_NNNN/csi.npy, label.json   one folder per trajectory position
  export/ds_….npz, ds_…_labels.json               export_dataset output
  logs/err_….txt            tracebacks of unexpected errors
```

## Backends

`sionna_runner` sets the Mitsuba variant before `sionna.rt` is first imported: `cuda_ad_mono_polarized` when the
NVIDIA OptiX library is found, otherwise `llvm_ad_mono_polarized` (CPU); `SIONNA_MCP_VARIANT` overrides it. CUDA alone
is not enough: Jetson boards have CUDA but no OptiX, and the CUDA variant cannot load a scene there. Ray tracing runs in a worker thread so `max_runtime_seconds` can stop waiting for it; the result is
evaluated in that thread and DrJIT's scope is reset in the caller (`compute_paths._new_drjit_scope`).

## Safety limits

The agent cannot ask for unbounded work: `max_depth`, `num_subcarriers` and the trajectory length are checked against
`SIONNA_MAX_DEPTH`, `SIONNA_MAX_SUBCARRIERS` and `SIONNA_MAX_TRAJECTORY` before anything runs (`sionna_mcp/limits.py`),
ray tracing has a timeout, scene paths must stay under `SIONNA_SCENES_ROOT` and URIs under `SIONNA_ARTIFACTS_ROOT`,
and NaN or infinite coordinates are refused.

## Errors

Tools return errors instead of raising them: `{"status": "error", "error_code", "message"}`. Expected failures are
`MCPError(code, message)` inside the code; anything else becomes `INTERNAL_ERROR` with a traceback file in `logs/`.
The codes are listed in the README.

## Channel conventions

- CIR: `a` (complex amplitudes) and `tau` (delays) as returned by Sionna, in one `.npz`.
- CFR: Sionna 1.2's `[N_rx, N_tx, N_rx_ant, N_tx_ant, T, N_freq]`, sampled on `num_subcarriers` points across
  `bandwidth_hz` around the carrier.
- CSI: the CFR reordered to `[N_tx, N_rx, N_sub, N_ant]` with `N_ant = N_tx_ant × N_rx_ant`, complex64.

## Adding a tool

1. Write the function in `sionna_mcp/tools/` with typed arguments and a docstring (the docstring is the description
   the agent sees); return a dict with `"status": "success"` or `make_error(...)`.
2. Put Sionna calls in `sionna_mcp/simulations/` and import `sionna.rt` lazily, inside functions, so the server and the
   unit tests start without Sionna.
3. Register it in `sionna_mcp/server.py` with `mcp.tool()(_wrap(fn))`.
4. Add unit tests (no Sionna) and, if it runs Sionna, an integration test.
5. Run `python scripts/gen_tool_docs.py` and add the tool to the README's table.
