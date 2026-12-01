# Changelog

All notable changes to this project. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [SemVer](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-01

First public release.

### Added
- `sionna_status` reports the Mitsuba variant in use (`mitsuba_variant`).
- 16 MCP tools: scenes, transmitters, receivers and drones, planar antenna arrays, ray tracing with a timeout,
  CIR / CFR / CSI extraction, drone trajectory datasets with propeller micro-Doppler, dataset export, noise injection.
- `sionna-mcp` command and `python -m sionna_mcp`.
- Limits from the environment are now enforced: `SIONNA_MAX_DEPTH` (`DEPTH_LIMIT_EXCEEDED`),
  `SIONNA_MAX_SUBCARRIERS` (`SUBCARRIER_LIMIT_EXCEEDED`, new), `SIONNA_MAX_TRAJECTORY`.
- Tool reference generated from the live schemas (`docs/tools.md`), architecture notes, CI.

### Changed
- Default folders moved to `~/.sionna-mcp/scenes` and `~/.sionna-mcp/artifacts` (were relative to the working
  directory, which MCP clients often set to `/`).
- Python 3.10 is supported (NVIDIA Jetson / JetPack 6).
- `mcp` is pinned below 2.0: version 2 renamed `FastMCP`.

### Fixed
- Every tool call over MCP failed with a validation error on recent `mcp` 1.x (the wrapper returned JSON text
  under a `dict` return type). A stdio round-trip test now covers the MCP layer.
- `load_scene` sets a default 1×1 isotropic array for TX and RX, so `compute_paths` no longer fails with
  "Transmitter array not set" when `set_antenna_array` was not called.
- Backend choice: CUDA is used only when OptiX is found, and the choice is made before the first Sionna import
  (calling `sionna_status` first used to lock in CUDA); on Jetson the server picked CUDA and could not load
  any scene (the tests passed only because they force the CPU backend). `SIONNA_MCP_VARIANT` overrides the choice.
- Packaging: the build backend and the `sionna-mcp` entry point work with a regular (non-editable) install.
