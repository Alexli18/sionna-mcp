"""Backend choice without Sionna: CUDA only with OptiX, an explicit override wins."""
from sionna_mcp.services import sionna_runner


def test_override(monkeypatch):
    monkeypatch.setenv("SIONNA_MCP_VARIANT", "llvm_ad_mono_polarized")
    monkeypatch.setattr(sionna_runner, "optix_available", lambda: True)
    assert sionna_runner.choose_variant() == "llvm_ad_mono_polarized"


def test_cuda_needs_optix(monkeypatch):
    monkeypatch.delenv("SIONNA_MCP_VARIANT", raising=False)
    monkeypatch.setattr(sionna_runner, "optix_available", lambda: False)
    assert sionna_runner.choose_variant() == "llvm_ad_mono_polarized"
    monkeypatch.setattr(sionna_runner, "optix_available", lambda: True)
    assert sionna_runner.choose_variant() == "cuda_ad_mono_polarized"
