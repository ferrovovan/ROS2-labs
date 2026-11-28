#!/usr/bin/env python3
"""Одиночная пара RGB+depth из fixture в топики ноды (для живого показа).

Ровно один кадр sample-06: depth публикуется до RGB; stamp — текущее время
ноды-издателя. Кадр выбран специально светлым: пропуск тёмного объекта не
сможет спрятать ошибку глубины.
"""
import pathlib
import sys

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from perception_baseline.detector import parse_pgm, parse_ppm  # noqa: E402

FIXTURE = pathlib.Path('/work/.course-kit/v1/fixtures/pr09')


def main() -> None:
    rclpy.init()
    node = Node('fixture_sender')
    pub_rgb = node.create_publisher(Image, '/camera/image_raw', qos_profile_sensor_data)
    pub_depth = node.create_publisher(
        Image, '/camera/depth/image_raw', qos_profile_sensor_data)

    w, h, pixels = parse_ppm((FIXTURE / 'images' / 'sample-06.ppm').read_bytes())
    rgb_blob = bytearray()
    for r, g, b in pixels:
        rgb_blob += bytes((r, g, b))
    dw, dh, values = parse_pgm((FIXTURE / 'depth' / 'constant-1m.pgm').read_bytes())
    depth_blob = bytearray()
    for value in values:
        depth_blob += int(value).to_bytes(2, 'little')

    stamp = node.get_clock().now().to_msg()

    depth = Image()
    depth.header.frame_id = 'camera_optical_frame'
    depth.header.stamp = stamp
    depth.width, depth.height = dw, dh
    depth.encoding = '16UC1'
    depth.step = dw * 2
    depth.data = list(depth_blob)

    rgb = Image()
    rgb.header.frame_id = 'camera_optical_frame'
    rgb.header.stamp = stamp
    rgb.width, rgb.height = w, h
    rgb.encoding = 'rgb8'
    rgb.step = w * 3
    rgb.data = list(rgb_blob)

    import time
    t0 = time.monotonic()
    while time.monotonic() - t0 < 2.0:  # даём подписчикам discover-иться
        pub_depth.publish(depth)
        pub_rgb.publish(rgb)
        time.sleep(0.1)
    node.get_logger().info('sample-06 published: 2 detections expected')
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
