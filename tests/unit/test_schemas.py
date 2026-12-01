"""T043: Unit tests for Pydantic schema validators."""
import pytest
from pydantic import ValidationError

from sionna_mcp.schemas.antennas import SetAntennaArrayInput
from sionna_mcp.schemas.nodes import AddTransmitterInput
from sionna_mcp.schemas.ray_tracing import ComputePathsInput
from sionna_mcp.schemas.scene import LoadSceneInput


def test_nan_position_rejected():
    with pytest.raises(ValidationError):
        AddTransmitterInput(scene_id="s1", tx_id="tx1", position=[float("nan"), 0, 0])


def test_inf_position_rejected():
    with pytest.raises(ValidationError):
        AddTransmitterInput(scene_id="s1", tx_id="tx1", position=[float("inf"), 0, 0])


def test_max_depth_too_large():
    with pytest.raises(ValidationError):
        ComputePathsInput(scene_id="s", tx_ids=["tx1"], rx_ids=["rx1"], max_depth=9)


def test_max_depth_negative():
    with pytest.raises(ValidationError):
        ComputePathsInput(scene_id="s", tx_ids=["tx1"], rx_ids=["rx1"], max_depth=-1)


def test_max_depth_zero_valid():
    inp = ComputePathsInput(scene_id="s", tx_ids=["tx1"], rx_ids=["rx1"], max_depth=0)
    assert inp.max_depth == 0


def test_power_dbm_too_high():
    with pytest.raises(ValidationError):
        AddTransmitterInput(scene_id="s1", tx_id="tx1", position=[0, 0, 0], power_dbm=200)


def test_power_dbm_too_low():
    with pytest.raises(ValidationError):
        AddTransmitterInput(scene_id="s1", tx_id="tx1", position=[0, 0, 0], power_dbm=-200)


def test_empty_tx_ids():
    with pytest.raises(ValidationError):
        ComputePathsInput(scene_id="s", tx_ids=[], rx_ids=["rx1"])


def test_empty_rx_ids():
    with pytest.raises(ValidationError):
        ComputePathsInput(scene_id="s", tx_ids=["tx1"], rx_ids=[])


def test_carrier_freq_zero_rejected():
    with pytest.raises(ValidationError):
        LoadSceneInput(scene_path="x.xml", scene_id="s", carrier_frequency_hz=0.0)


def test_carrier_freq_negative_rejected():
    with pytest.raises(ValidationError):
        LoadSceneInput(scene_path="x.xml", scene_id="s", carrier_frequency_hz=-1e9)


def test_carrier_freq_nan_rejected():
    with pytest.raises(ValidationError):
        LoadSceneInput(scene_path="x.xml", scene_id="s", carrier_frequency_hz=float("nan"))


def test_antenna_num_rows_zero():
    with pytest.raises(ValidationError):
        SetAntennaArrayInput(scene_id="s", target="rx", num_rows=0)


def test_scene_id_empty_rejected():
    with pytest.raises(ValidationError):
        LoadSceneInput(scene_path="x.xml", scene_id="", carrier_frequency_hz=2.4e9)


def test_valid_transmitter_input():
    inp = AddTransmitterInput(scene_id="s1", tx_id="tx1", position=[1.0, 2.0, 3.0])
    assert inp.position == [1.0, 2.0, 3.0]
    assert inp.power_dbm == 0.0
