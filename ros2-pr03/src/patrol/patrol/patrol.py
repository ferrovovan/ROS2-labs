"""Patrol node: keeps the latest /turtle1/pose and publishes Twist at 10 Hz."""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from turtlesim.msg import Pose


def command_from_pose(pose):
    """
    Select the command from the last pose (message or None).

    Returns a zero Twist until the first pose arrives; afterwards a fixed
    forward command.
    """
    cmd = Twist()
    if pose is None:
        return cmd
    cmd.linear.x = 0.5
    cmd.angular.z = 0.3
    return cmd


class PatrolNode(Node):
    """Node holding the last pose and publishing Twist on a timer."""

    def __init__(self):
        """Subscribe to the pose, create the Twist publisher and 0.1 s timer."""
        super().__init__('patrol')
        self.last_pose = None
        self.pose_sub = self.create_subscription(
            Pose, '/turtle1/pose', self.pose_callback, 10)
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.timer = self.create_timer(0.1, self.timer_callback)
        self.get_logger().info('patrol started, publishing cmd_vel at 10 Hz')

    def pose_callback(self, msg):
        """Store the most recent pose message."""
        self.last_pose = msg

    def timer_callback(self):
        """Publish the command derived from the last pose."""
        self.cmd_pub.publish(command_from_pose(self.last_pose))


def main(args=None):
    """Entry point: init, spin until Ctrl+C, then shut down cleanly."""
    rclpy.init(args=args)
    node = PatrolNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
