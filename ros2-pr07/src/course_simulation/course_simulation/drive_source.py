"""Тестовый источник команд /drive/safe.

Собирает AckermannDriveStamped и ставит свежий штамп из /clock — контрактом
требуется, чтобы источник команды использовал время симуляции.
"""
import rclpy
from ackermann_msgs.msg import AckermannDriveStamped
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from rosgraph_msgs.msg import Clock


class DriveSource(Node):
    """Одноразовая или периодическая подача команды в /drive/safe."""

    def __init__(self, speed, steering, period, topic):
        super().__init__('drive_source')
        self._speed = speed
        self._steering = steering
        # ВАЖНО: не называть self._clock — rclpy Node хранит в ._clock свой ROSClock,
        # перезапись None ломает create_timer ('NoneType' has no attribute 'handle').
        self._sim_time = None
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE)
        self._pub = self.create_publisher(AckermannDriveStamped, topic, qos)
        self.create_subscription(Clock, '/clock', self.on_clock, qos)
        self._timer = self.create_timer(period or 1.0, self.publish_once)

    def on_clock(self, msg):
        self._sim_time = Time(seconds=msg.clock.sec,
                              nanoseconds=msg.clock.nanosec)

    def publish_once(self):
        if self._sim_time is None:
            self.get_logger().info('жду /clock…')
            return
        msg = AckermannDriveStamped()
        # Time.to_msg() в Humble отдаёт Clock; header.stamp — builtin_interfaces/Time,
        # поэтому поля ставим явно (один и тот же код для Humble и Lyrical).
        msg.header.stamp.sec = self._sim_time.nanoseconds // 10**9
        msg.header.stamp.nanosec = self._sim_time.nanoseconds % 10**9
        msg.header.frame_id = 'base_link'
        msg.drive.speed = self._speed
        msg.drive.steering_angle = self._steering
        self._pub.publish(msg)


def main(args=None):
    """ros2 run course_simulation drive_source --speed 0.6 [--steering 0.2] [--once]."""
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--speed', type=float, default=0.6)
    parser.add_argument('--steering', type=float, default=0.0)
    parser.add_argument('--period', type=float, default=0.1)
    parser.add_argument('--topic', default='/drive/safe')
    parser.add_argument('--once', action='store_true')
    opt, ros_args = parser.parse_known_args()
    rclpy.init(args=args or ros_args)
    node = DriveSource(opt.speed, opt.steering, opt.period, opt.topic)
    try:
        if opt.once:
            import time as _t
            deadline = _t.monotonic() + 10.0
            while node._sim_time is None and _t.monotonic() < deadline:
                rclpy.spin_once(node, timeout_sec=0.1)
            node.publish_once()
        else:
            rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
