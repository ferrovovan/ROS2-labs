"""Subscriber node: reads sensor_pose with a configurable reliability."""
import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose

from patrol.pose_relay import SENSOR_TOPIC, make_qos


class PoseSinkNode(Node):
    """Subscribe sensor_pose with the reliability given as a parameter."""

    def __init__(self):
        """Declare reliability before creating the subscription."""
        super().__init__('pose_sink')
        self.declare_parameter('reliability', 'reliable')
        name = self.get_parameter('reliability').value
        self.sub = self.create_subscription(
            Pose, SENSOR_TOPIC, self.pose_callback, make_qos(name))
        self.get_logger().info('pose_sink subscribing with %s' % name)

    def pose_callback(self, msg):
        """Log every received pose."""
        self.get_logger().info(
            'pose x=%.3f y=%.3f' % (msg.x, msg.y))


def main(args=None):
    """Entry point: init, spin until Ctrl+C, then shut down cleanly."""
    rclpy.init(args=args)
    node = PoseSinkNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
