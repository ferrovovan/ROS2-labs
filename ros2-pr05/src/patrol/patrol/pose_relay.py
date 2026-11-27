"""Relay node: republish /turtle1/pose as relative sensor_pose (best effort)."""
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSHistoryPolicy
from rclpy.qos import QoSProfile, QoSReliabilityPolicy
from turtlesim.msg import Pose

SENSOR_TOPIC = 'sensor_pose'


def parse_reliability(name):
    """Map a reliability name from launch to a rclpy policy value."""
    return {
        'best_effort': QoSReliabilityPolicy.BEST_EFFORT,
        'reliable': QoSReliabilityPolicy.RELIABLE,
    }[name]


def make_qos(reliability, depth=10):
    """VOLATILE/keep_last QoS profile with the requested reliability."""
    return QoSProfile(
        reliability=parse_reliability(reliability),
        durability=QoSDurabilityPolicy.VOLATILE,
        history=QoSHistoryPolicy.KEEP_LAST,
        depth=depth,
    )


class PoseRelayNode(Node):
    """Subscribe the turtle pose and publish it as sensor_pose."""

    def __init__(self):
        """Wire the subscription to a best-effort publisher."""
        super().__init__('pose_relay')
        self.pub = self.create_publisher(
            Pose, SENSOR_TOPIC, make_qos('best_effort'))
        self.sub = self.create_subscription(
            Pose, '/turtle1/pose', self.pose_callback, 10)

    def pose_callback(self, msg):
        """Forward the received pose unchanged."""
        self.pub.publish(msg)


def main(args=None):
    """Entry point: init, spin until Ctrl+C, then shut down cleanly."""
    rclpy.init(args=args)
    node = PoseRelayNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
