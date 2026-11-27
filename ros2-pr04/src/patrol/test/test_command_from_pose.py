"""Unit tests for the pure helpers of patrol."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from geometry_msgs.msg import Twist  # noqa: E402
from turtlesim.msg import Pose  # noqa: E402

from patrol.patrol import command_from_pose, valid_publish_hz  # noqa: E402


def test_no_pose_yields_zero_command():
    """Without a pose the command must be zero."""
    cmd = command_from_pose(None)
    assert isinstance(cmd, Twist)
    assert cmd.linear.x == 0.0
    assert cmd.angular.z == 0.0


def test_normal_pose_yields_forward_command():
    """A received pose yields the fixed forward command."""
    pose = Pose()
    pose.x, pose.y, pose.theta = 5.5, 2.1, 1.0
    cmd = command_from_pose(pose)
    assert cmd.linear.x == 0.5
    assert cmd.angular.z == 0.3
    assert cmd.linear.y == 0.0
    assert cmd.linear.z == 0.0
    assert cmd.angular.x == 0.0
    assert cmd.angular.y == 0.0


def test_parameters_shape_command():
    """Parameters choose the command values."""
    pose = Pose()
    cmd = command_from_pose(pose, linear_speed=0.2, turn_rate=-0.5)
    assert cmd.linear.x == 0.2
    assert cmd.angular.z == -0.5


def test_valid_publish_hz_accepts_in_range():
    """In-range finite rates are accepted."""
    assert valid_publish_hz(5.0)
    assert valid_publish_hz(1.0)
    assert valid_publish_hz(30.0)
    assert valid_publish_hz(10)


def test_valid_publish_hz_rejects_bad_values():
    """Zero, negatives, NaN, inf and out-of-range are rejected."""
    assert not valid_publish_hz(0.0)
    assert not valid_publish_hz(-1.0)
    assert not valid_publish_hz(math.nan)
    assert not valid_publish_hz(math.inf)
    assert not valid_publish_hz(0.5)
    assert not valid_publish_hz(31.0)
    assert not valid_publish_hz(True)
    assert not valid_publish_hz('10')
