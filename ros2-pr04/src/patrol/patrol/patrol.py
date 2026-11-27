"""Patrol node: keeps the latest /turtle1/pose and publishes Twist on parameters."""
import math

import rclpy
from geometry_msgs.msg import Twist
from rcl_interfaces.msg import SetParametersResult
from rclpy.node import Node
from turtlesim.msg import Pose

HZ_MIN = 1.0
HZ_MAX = 30.0


def valid_publish_hz(value):
    """
    Accept finite numbers within [1, 30] Hz.

    Returns False for booleans, NaN, infinities, zero, negatives and
    out-of-range values.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if not math.isfinite(value):
        return False
    return HZ_MIN <= value <= HZ_MAX


def command_from_pose(pose, linear_speed=0.5, turn_rate=0.3):
    """
    Select the command from the last pose (message or None).

    Returns a zero Twist until the first pose arrives; afterwards the fixed
    command built from the given speed and turn rate.
    """
    cmd = Twist()
    if pose is None:
        return cmd
    cmd.linear.x = linear_speed
    cmd.angular.z = turn_rate
    return cmd


class PatrolNode(Node):
    """Node holding the last pose and publishing Twist at publish_hz."""

    def __init__(self):
        """Declare parameters, then wire subscription, publisher and timer."""
        super().__init__('patrol')
        self.declare_parameter('linear_speed', 0.5)
        self.declare_parameter('turn_rate', 0.3)
        self.declare_parameter('publish_hz', 10.0)
        self.last_pose = None
        self.pose_sub = self.create_subscription(
            Pose, '/turtle1/pose', self.pose_callback, 10)
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.timer = None
        self._param_cb = self.add_on_set_parameters_callback(
            self.parameters_callback)
        self._create_timer(self.get_parameter('publish_hz').value)
        self.get_logger().info(
            'patrol started, publishing cmd_vel at %.1f Hz'
            % self.get_parameter('publish_hz').value)

    def parameters_callback(self, params):
        """Validate publish_hz before touching the active timer."""
        for param in params:
            if param.name == 'publish_hz':
                if not valid_publish_hz(param.value):
                    self.get_logger().warn(
                        'rejected publish_hz=%r, keeping %.1f Hz'
                        % (param.value, self.get_parameter('publish_hz').value))
                    return SetParametersResult(successful=False)
        # Valid: apply the accepted values, then re-create the timer.
        for param in params:
            if param.name == 'publish_hz':
                self._create_timer(param.value)
                self.get_logger().info('timer period set to %.3f s'
                                       % (1.0 / param.value))
        return SetParametersResult(successful=True)

    def _create_timer(self, hz):
        """Replace the timer so only one is ever active."""
        if self.timer is not None:
            self.timer.cancel()
            self.timer.destroy()
        self.timer = self.create_timer(1.0 / hz, self.timer_callback)

    def pose_callback(self, msg):
        """Store the most recent pose message."""
        self.last_pose = msg

    def timer_callback(self):
        """Publish the command derived from the last pose and parameters."""
        self.cmd_pub.publish(command_from_pose(
            self.last_pose,
            self.get_parameter('linear_speed').value,
            self.get_parameter('turn_rate').value))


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
