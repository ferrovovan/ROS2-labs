"""Unit tests for the QoS helpers of pose_relay."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from rclpy.qos import QoSDurabilityPolicy, QoSHistoryPolicy  # noqa: E402
from rclpy.qos import QoSReliabilityPolicy  # noqa: E402

from patrol.pose_relay import make_qos, parse_reliability  # noqa: E402


def test_parse_reliability_maps_names():
    """Both accepted names map to the matching rclpy policies."""
    assert parse_reliability('best_effort') is QoSReliabilityPolicy.BEST_EFFORT
    assert parse_reliability('reliable') is QoSReliabilityPolicy.RELIABLE


def test_parse_reliability_rejects_unknown():
    """Unknown names raise KeyError instead of silently defaulting."""
    with pytest.raises(KeyError):
        parse_reliability('maybe')


def test_make_qos_profile_fields():
    """The built profile keeps reliability and fixes the other policies."""
    qos = make_qos('best_effort', depth=5)
    assert qos.reliability is QoSReliabilityPolicy.BEST_EFFORT
    assert qos.durability is QoSDurabilityPolicy.VOLATILE
    assert qos.history is QoSHistoryPolicy.KEEP_LAST
    assert qos.depth == 5
