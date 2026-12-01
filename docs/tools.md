# Tool reference

Generated from the server's own MCP schemas by `scripts/gen_tool_docs.py`; do not edit by hand.
Every tool returns a JSON object: `{"status": "success", ...}` or an error (see the README).

## Environment and scenes

### `sionna_status`

Return environment information about Sionna and compute availability.

No parameters.

### `load_scene`

Load a Sionna RT scene from disk or a built-in scene name.

``scene_path`` accepts:
- ``"builtin:etoile"`` — Sionna built-in scene by name
- ``"etoile"`` — shorthand alias for built-in scenes
- ``"urban.xml"`` — XML file relative to SIONNA_SCENES_ROOT

| parameter | type | default |
|---|---|---|
| `scene_path` | string | **required** |
| `scene_id` | string | **required** |
| `carrier_frequency_hz` | number | **required** |

### `inspect_scene`

Return full metadata for a loaded scene.

| parameter | type | default |
|---|---|---|
| `scene_id` | string | **required** |

## Transmitters, receivers, drones

### `add_transmitter`

Add a transmitter to a loaded scene.

| parameter | type | default |
|---|---|---|
| `scene_id` | string | **required** |
| `tx_id` | string | **required** |
| `position` | list[number] | **required** |
| `orientation` | list[number] \| null | `null` |
| `power_dbm` | number | `0.0` |

### `add_receiver`

Add a receiver to a loaded scene.

| parameter | type | default |
|---|---|---|
| `scene_id` | string | **required** |
| `rx_id` | string | **required** |
| `position` | list[number] | **required** |
| `orientation` | list[number] \| null | `null` |

### `add_drone_receiver`

Add a drone receiver (a receiver with velocity and antenna offset metadata).

| parameter | type | default |
|---|---|---|
| `scene_id` | string | **required** |
| `drone_id` | string | **required** |
| `position` | list[number] | **required** |
| `orientation` | list[number] \| null | `null` |
| `velocity` | list[number] \| null | `null` |
| `antenna_offset` | list[number] \| null | `null` |

### `update_node_pose`

Update the position and/or orientation of an existing TX or RX node.

| parameter | type | default |
|---|---|---|
| `scene_id` | string | **required** |
| `node_id` | string | **required** |
| `position` | list[number] \| null | `null` |
| `orientation` | list[number] \| null | `null` |
| `node_type` | string | `"receiver"` |

## Antenna arrays

### `set_antenna_array`

Configure a planar antenna array for TX or RX in a loaded scene.

| parameter | type | default |
|---|---|---|
| `scene_id` | string | **required** |
| `target` | string | **required** |
| `array_type` | string | `"planar"` |
| `num_rows` | integer | `1` |
| `num_cols` | integer | `1` |
| `vertical_spacing` | number | `0.5` |
| `horizontal_spacing` | number | `0.5` |
| `pattern` | string | `"iso"` |
| `polarization` | string | `"V"` |

## Ray tracing and channel extraction

### `compute_paths`

Run Sionna RT path computation for the specified TX/RX nodes.

| parameter | type | default |
|---|---|---|
| `scene_id` | string | **required** |
| `tx_ids` | list[string] | **required** |
| `rx_ids` | list[string] | **required** |
| `max_depth` | integer | `5` |
| `los` | boolean | `true` |
| `reflection` | boolean | `true` |
| `diffraction` | boolean | `false` |
| `scattering` | boolean | `false` |
| `max_runtime_seconds` | integer | `120` |
| `seed` | integer \| null | `null` |

### `extract_cir_tool`

Extract Channel Impulse Response (CIR) from a completed ray tracing job.

| parameter | type | default |
|---|---|---|
| `job_id` | string | **required** |
| `normalize` | boolean | `false` |

### `extract_cfr_tool`

Extract Channel Frequency Response (CFR) from a completed ray tracing job.

| parameter | type | default |
|---|---|---|
| `job_id` | string | **required** |
| `num_subcarriers` | integer | `128` |
| `bandwidth_hz` | number | `100000000.0` |
| `normalize` | boolean | `false` |

### `extract_csi_tool`

Extract Channel State Information (CSI) with canonical shape [N_tx, N_rx, N_sub, N_ant].

| parameter | type | default |
|---|---|---|
| `job_id` | string | **required** |
| `num_subcarriers` | integer | `128` |
| `bandwidth_hz` | number | `100000000.0` |
| `normalize` | boolean | `false` |
| `format` | string | `"complex"` |

## Datasets

### `run_trajectory`

Generate labeled channel samples along a drone trajectory.

| parameter | type | default |
|---|---|---|
| `scene_id` | string | **required** |
| `tx_ids` | list[string] | **required** |
| `drone_id` | string | **required** |
| `positions` | list[list[number]] | **required** |
| `orientation_mode` | string | `"fixed"` |
| `extract` | list[string] \| null | `null` |
| `num_subcarriers` | integer | `128` |
| `bandwidth_hz` | number | `100000000.0` |
| `max_depth` | integer | `5` |
| `max_runtime_seconds` | integer | `120` |
| `propeller_rpm` | number | `0.0` |
| `num_blades` | integer | `2` |
| `propeller_ids` | list[string] \| null | `null` |
| `trajectory_dt_s` | number | `0.01` |

### `export_dataset`

Bundle all CSI samples from a dataset into a single NPZ file.

| parameter | type | default |
|---|---|---|
| `dataset_id` | string | **required** |
| `format` | string | `"npz"` |

### `get_artifact`

Retrieve metadata and local path for a sionna:// artifact URI.

| parameter | type | default |
|---|---|---|
| `uri` | string | **required** |

## Sim-to-real

### `inject_noise`

Add AWGN and/or phase jitter to a CSI artifact for sim-to-real transfer.

| parameter | type | default |
|---|---|---|
| `artifact_uri` | string | **required** |
| `snr_db` | string | **required** |
| `phase_jitter_deg` | number | `0.0` |
| `seed` | integer \| null | `null` |
