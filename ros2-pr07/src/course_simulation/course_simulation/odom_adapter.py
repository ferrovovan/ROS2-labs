"""Нормализация одометрии Gazebo: /vehicle/odom_gz -> /vehicle/odom + tf odom->base_link.

Gazebo публикует frames "course_ackermann/odom" и "course_ackermann/base_link".
Адаптер снимает ровно этот префикс один раз, сохраняет stamp, pose, twist и
обе covariance, отклоняет сообщения с другим префиксом или нечисловыми
значениями. Он — единственный владелец динамического tf odom->base_link;
статические рёбра публикует robot_state_publisher из ПР06.
"""
import math

import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from tf2_ros import TransformBroadcaster

PREFIX = 'course_ackermann/'
SRC_FRAME = PREFIX + 'odom'
SRC_CHILD = PREFIX + 'base_link'


def _finite(*values):
    """True, если все значения конечны."""
    return all(math.isfinite(v) for v in values)


def normalize_odometry(msg):
    """Odometry с frames odom/base_link или None (сообщение отклонено)."""
    if msg.header.frame_id != SRC_FRAME or msg.child_frame_id != SRC_CHILD:
        return None
    pose = msg.pose.pose
    if not (_finite(pose.position.x, pose.position.y, pose.position.z)
            and _finite(pose.orientation.x, pose.orientation.y,
                        pose.orientation.z, pose.orientation.w)):
        return None
    twist = msg.twist.twist
    if not (_finite(twist.linear.x, twist.linear.y, twist.linear.z)
            and _finite(twist.angular.x, twist.angular.y, twist.angular.z)):
        return None
    out = Odometry()
    out.header.stamp = msg.header.stamp       # метка сохраняется
    out.header.frame_id = 'odom'
    out.child_frame_id = 'base_link'
    out.pose.pose = msg.pose.pose
    out.pose.covariance = list(msg.pose.covariance)
    out.twist.twist = msg.twist.twist
    out.twist.covariance = list(msg.twist.covariance)
    return out


def transform_from_odometry(msg):
    """Динамическое преобразование odom->base_link с той же меткой времени."""
    tfm = TransformStamped()
    tfm.header.stamp = msg.header.stamp
    tfm.header.frame_id = 'odom'
    tfm.child_frame_id = 'base_link'
    pose = msg.pose.pose
    tfm.transform.translation.x = pose.position.x
    tfm.transform.translation.y = pose.position.y
    tfm.transform.translation.z = pose.position.z
    tfm.transform.rotation.x = pose.orientation.x
    tfm.transform.rotation.y = pose.orientation.y
    tfm.transform.rotation.z = pose.orientation.z
    tfm.transform.rotation.w = pose.orientation.w
    return tfm


class OdometryAdapter(Node):
    """Единственный издатель нормализованного /vehicle/odom и tf odom->base_link."""

    def __init__(self):
        super().__init__('odom_adapter')
        self.declare_parameter('gz_odom_topic', '/vehicle/odom_gz')
        self.declare_parameter('odom_topic', '/vehicle/odom')
        gz_topic = self.get_parameter('gz_odom_topic').value
        odom_topic = self.get_parameter('odom_topic').value
        self._pub = self.create_publisher(Odometry, odom_topic, 10)
        self._tf = TransformBroadcaster(self)
        self._rejected = 0
        self.create_subscription(
            Odometry, gz_topic, self.on_gz_odom, 10)
        self.get_logger().info(
            f'{gz_topic} [{SRC_FRAME}->{SRC_CHILD}] -> {odom_topic} [odom->base_link] + tf')

    def on_gz_odom(self, msg):
        norm = normalize_odometry(msg)
        if norm is None:
            self._rejected += 1
            if self._rejected in (1, 10, 100) or self._rejected % 1000 == 0:
                self.get_logger().warning(
                    f'/vehicle/odom_gz отклонено сообщений: {self._rejected} '
                    f'(frames={msg.header.frame_id!r}->{msg.child_frame_id!r})')
            return
        self._pub.publish(norm)
        tfm = transform_from_odometry(norm)
        # Humble: sendTransform; Lyrical: send_transform — адаптер переживает переезд курса.
        sender = getattr(self._tf, 'send_transform', None) or self._tf.sendTransform
        sender(tfm)


def main(args=None):
    """Точка входа ros2 run course_simulation odom_adapter."""
    rclpy.init(args=args)
    node = OdometryAdapter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
