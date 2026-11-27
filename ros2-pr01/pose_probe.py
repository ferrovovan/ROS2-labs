#!/usr/bin/env python3
"""Явная подписка на /turtle1/pose с типом turtlesim/msg/Pose.

В ROS 2 Humble `ros2 topic echo` не принимает тип явным аргументом
(в отличие от Jazzy из условия), а без издателя в чужом домене не может
узнать тип. Скрипт задаёт тип кодом: печатает первую полученную позу и
немедленно завершается с кодом 0; если издателя нет - висит до внешнего
`timeout`, который завершает его с кодом 124. Смысл проверки совпадает
с `$POSE_TYPE` из условия ПР01.
"""
import os
import signal
import sys

import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose


def main():
    # Внешний `timeout` шлёт SIGTERM: завершаемся немедленно,
    # иначе штатные обработчики rclpy затягивают остановку.
    signal.signal(signal.SIGTERM, lambda *_: os._exit(143))
    rclpy.init()
    node = Node("pose_probe")

    def cb(msg):
        sys.stdout.write("x: %.6f\ny: %.6f\ntheta: %.6f\n" % (msg.x, msg.y, msg.theta))
        sys.stdout.flush()
        os._exit(0)

    node.create_subscription(Pose, "/turtle1/pose", cb, 10)
    rclpy.spin(node)
    os._exit(1)


if __name__ == "__main__":
    main()
