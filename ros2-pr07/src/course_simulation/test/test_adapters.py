"""Модульные тесты адаптеров ПР07: прямое движение, поворот, ноль, устаревшая и нечисловая команды, нормализация одометрии."""
import math

import pytest

from course_simulation.ackermann_gz_adapter import twist_from_ackermann
from course_simulation.odom_adapter import normalize_odometry, transform_from_odometry

try:
    from builtin_interfaces.msg import Time as RosTime
    from nav_msgs.msg import Odometry
    _HAS_ROS = True
except ImportError:
    _HAS_ROS = False  # вне ROS-окружения ros-тесты пропускаются


def test_forward_motion():
    v, w, reason = twist_from_ackermann(speed=0.6, steering_angle=0.0)
    assert reason is None and v == 0.6 and w == 0.0


def test_turn():
    v, w, reason = twist_from_ackermann(speed=0.5, steering_angle=0.45)
    assert reason is None and v == 0.5
    assert math.isclose(w, 0.5 * math.tan(0.45) / 0.8, rel_tol=1e-9)


def test_clamps_speed_and_steering():
    v, w, reason = twist_from_ackermann(speed=3.0, steering_angle=-1.0)
    assert reason is None and v == 1.2
    assert math.isclose(w, 1.2 * math.tan(-0.45) / 0.8, rel_tol=1e-9)


def test_zero_speed_no_spin_in_place():
    v, w, reason = twist_from_ackermann(speed=0.0, steering_angle=0.4)
    assert reason is None and v == 0.0 and w == 0.0


def test_negative_speed_clamped_to_zero():
    v, w, reason = twist_from_ackermann(speed=-0.3, steering_angle=0.2)
    assert reason is None and v == 0.0 and w == 0.0


def test_stale_command_rejected():
    v, w, reason = twist_from_ackermann(speed=0.6, steering_angle=0.1, age_s=0.26)
    assert (v, w, reason) == (0.0, 0.0, 'stale')


def test_fresh_command_age_ok():
    v, w, reason = twist_from_ackermann(speed=0.6, steering_angle=0.1, age_s=0.1)
    assert reason is None and v == 0.6


@pytest.mark.parametrize('speed,angle', [
    (float('nan'), 0.0), (0.5, float('nan')),
    (float('inf'), 0.0), (0.5, float('-inf'))])
def test_nonfinite_rejected(speed, angle):
    v, w, reason = twist_from_ackermann(speed=speed, steering_angle=angle)
    assert (v, w, reason) == (0.0, 0.0, 'non_finite')


def _mk_odom(frame='course_ackermann/odom', child='course_ackermann/base_link'):
    m = Odometry()
    m.header.stamp = RosTime(sec=7, nanosec=123456789)
    m.header.frame_id = frame
    m.child_frame_id = child
    m.pose.pose.position.x = 1.25
    m.pose.pose.orientation.w = 1.0
    m.twist.twist.linear.x = 0.5
    m.pose.covariance[0] = 0.01
    m.twist.covariance[0] = 0.02
    return m


@pytest.mark.skipif(not _HAS_ROS, reason='ROS messages not importable')
def test_normalize_frames_and_preserve_stamp_pose_twist_cov():
    src = _mk_odom()
    out = normalize_odometry(src)
    assert out.header.frame_id == 'odom' and out.child_frame_id == 'base_link'
    assert out.header.stamp == src.header.stamp
    assert out.pose.pose == src.pose.pose
    assert out.twist.twist == src.twist.twist
    assert list(out.pose.covariance) == list(src.pose.covariance)
    assert list(out.twist.covariance) == list(src.twist.covariance)


@pytest.mark.skipif(not _HAS_ROS, reason='ROS messages not importable')
def test_foreign_prefix_rejected():
    assert normalize_odometry(_mk_odom(frame='other/odom')) is None


@pytest.mark.skipif(not _HAS_ROS, reason='ROS messages not importable')
def test_nonfinite_pose_rejected():
    src = _mk_odom()
    src.pose.pose.position.y = float('nan')
    assert normalize_odometry(src) is None


@pytest.mark.skipif(not _HAS_ROS, reason='ROS messages not importable')
def test_tf_carries_same_stamp():
    src = _mk_odom()
    tfm = transform_from_odometry(normalize_odometry(src))
    assert tfm.header.stamp == src.header.stamp
    assert tfm.header.frame_id == 'odom' and tfm.child_frame_id == 'base_link'
    assert tfm.transform.translation.x == 1.25
