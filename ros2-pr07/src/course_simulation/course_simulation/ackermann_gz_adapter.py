"""Адаптер Ackermann -> Gazebo: /drive/safe (AckermannDriveStamped) -> /vehicle/gz_cmd_vel (Twist).

Контракт ПР07: v = clamp(speed, 0, 1.2); delta = clamp(angle, -0.45, 0.45);
omega = v * tan(delta) / wheelbase, wheelbase = 0.8 м. Нечисловое поле или
возраст header.stamp > 0.25 с -> нулевой Twist с диагностической причиной;
последняя команда после отказа не повторяется (публикуется ровно один Twist
на входящее сообщение, таймера-ретранслятора нет).
"""
import math

import rclpy
from ackermann_msgs.msg import AckermannDriveStamped
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.time import Time

MAX_SPEED = 1.2       # м/с
MAX_STEERING = 0.45   # рад
WHEELBASE = 0.8       # м, колёсная база course_ackermann
STALE_LIMIT = 0.25    # с


def clamp(value, low, high):
    """Зажать число в отрезок [low, high]."""
    return max(low, min(high, value))


def twist_from_ackermann(speed, steering_angle, age_s=None,
                         max_speed=MAX_SPEED, max_steering=MAX_STEERING,
                         wheelbase=WHEELBASE, stale_limit=STALE_LIMIT):
    """Вернуть (v, omega, reason) для одной команды; reason is None, если применена.

    age_s — возраст команды по часам узла (обычно sim-время из /clock),
    None — возраст не проверяется.
    """
    if not (math.isfinite(speed) and math.isfinite(steering_angle)):
        return 0.0, 0.0, 'non_finite'
    if age_s is not None and age_s > stale_limit:
        return 0.0, 0.0, 'stale'
    v = clamp(speed, 0.0, max_speed)
    delta = clamp(steering_angle, -max_steering, max_steering)
    return v, v * math.tan(delta) / wheelbase, None


class AckermannGzAdapter(Node):
    """Единственный читатель /drive/safe и издатель /vehicle/gz_cmd_vel."""

    def __init__(self):
        super().__init__('ackermann_gz_adapter')
        self.declare_parameter('safe_topic', '/drive/safe')
        self.declare_parameter('cmd_topic', '/vehicle/gz_cmd_vel')
        safe = self.get_parameter('safe_topic').value
        cmd = self.get_parameter('cmd_topic').value
        self._pub = self.create_publisher(Twist, cmd, 10)
        self.create_subscription(
            AckermannDriveStamped, safe, self.on_safe, 10)
        self.get_logger().info(f'{safe} -> {cmd} (L={WHEELBASE} м)')

    def _age_seconds(self, stamp):
        """Возраст штампа команды по часам узла; None — не проверять."""
        if stamp.sec == 0 and stamp.nanosec == 0:
            return float('inf')  # штамп не проставлен — команда не годится
        now = self.get_clock().now()
        sent = Time(seconds=stamp.sec, nanoseconds=stamp.nanosec,
                    clock_type=now.clock_type)
        return (now - sent).nanoseconds / 1e9

    def on_safe(self, msg):
        age = self._age_seconds(msg.header.stamp)
        v, w, reason = twist_from_ackermann(
            msg.drive.speed, msg.drive.steering_angle, age)
        if reason is not None:
            self.get_logger().warning(
                f'/drive/safe отклонена: {reason} -> нулевой Twist')
        out = Twist()
        out.linear.x = v
        out.angular.z = w
        self._pub.publish(out)


def main(args=None):
    """Точка входа ros2 run course_simulation ackermann_gz_adapter."""
    rclpy.init(args=args)
    node = AckermannGzAdapter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
