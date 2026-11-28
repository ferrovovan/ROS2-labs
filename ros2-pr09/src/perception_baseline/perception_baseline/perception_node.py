"""ROS-обёртка детектора ПР09: /camera/image_raw + depth → 2D/3D + диагностика.

Пара принимается по одинаковым header.stamp, размерам и frame_id
(camera_optical_frame); глубина ищется в небольшом буфере с ограниченным
ожиданием (depth_wait_s), чтобы отсутствующая глубина стала результатом, а не
зависанием. 2D-детекция публикуется всегда; 3D — только с валидной глубиной,
иначе пустой массив и WARN с причиной (missing_depth/zero_depth/stamp_mismatch/
frame_mismatch/invalid_depth). Координата — точка поверхности на луче центра
bbox; размер и ориентация не оцениваются (bbox.size = 0).
"""
from __future__ import annotations

import json
from collections import OrderedDict
from typing import Any, Optional

import rclpy
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from vision_msgs.msg import (
    Detection2D,
    Detection2DArray,
    Detection3D,
    Detection3DArray,
    ObjectHypothesisWithPose,
)

from perception_baseline.detector import detect_pixels, project_center

OPTICAL_FRAME = 'camera_optical_frame'


def stamp_key(stamp) -> int:
    return stamp.sec * 10**9 + stamp.nanosec


class PerceptionNode(Node):
    def __init__(self, detector_config: Optional[str] = None,
                 calibration_config: Optional[str] = None) -> None:
        """Пути к конфигам — параметрами ноды либо аргументами конструктора
        (тестам удобнее конструктором; в рантайме — --ros-args -p ...)."""
        super().__init__('perception_baseline')
        self.declare_parameter('detector_config', detector_config or '')
        self.declare_parameter('calibration_config', calibration_config or '')
        self.declare_parameter('depth_wait_s', 0.5)

        detector_path = detector_config or self.get_parameter('detector_config').value
        calibration_path = calibration_config or self.get_parameter('calibration_config').value
        if not detector_path or not calibration_path:
            raise RuntimeError('нужны detector_config и calibration_config')
        with open(detector_path) as fh:
            self.detector = json.load(fh)
        with open(calibration_path) as fh:
            self.calibration = json.load(fh)

        self._depths: 'OrderedDict[int, Image]' = OrderedDict()  # stamp -> depth
        self._rgb: Optional[Image] = None
        self._boxes: list[list[int]] = []
        self._deadline = None
        self.pub2d = self.create_publisher(Detection2DArray, '/perception/detections_2d', 10)
        self.pub3d = self.create_publisher(Detection3DArray, '/perception/objects_3d', 10)
        self.pubstatus = self.create_publisher(DiagnosticArray, '/perception/status', 10)
        self.create_subscription(
            Image, '/camera/image_raw', self._on_image, qos_profile_sensor_data)
        self.create_subscription(
            Image, '/camera/depth/image_raw', self._on_depth, qos_profile_sensor_data)
        self.create_timer(0.05, self._on_timer)

    # --- вход ---

    def _on_depth(self, msg: Image) -> None:
        self._depths[stamp_key(msg.header.stamp)] = msg
        while len(self._depths) > 16:
            self._depths.popitem(last=False)

    def _on_image(self, msg: Image) -> None:
        if (msg.encoding != 'rgb8' or msg.is_bigendian != 0
                or msg.step != msg.width * 3
                or len(msg.data) < msg.step * msg.height):
            self._diagnose(msg.header.stamp, DiagnosticStatus.ERROR,
                           'invalid rgb8 image', {'reason': 'invalid_depth'})
            return
        pixels = [(msg.data[k], msg.data[k + 1], msg.data[k + 2])
                  for k in range(0, msg.width * msg.height * 3, 3)]
        self._boxes = detect_pixels(pixels, msg.width, msg.height, self.detector)
        self._rgb = msg
        self._publish2d(msg)
        exact = self._depths.get(stamp_key(msg.header.stamp))
        if exact is not None:
            self._finish(exact)
            return
        self._deadline = self.get_clock().now().nanoseconds + int(
            float(self.get_parameter('depth_wait_s').value) * 1e9)

    def _on_timer(self) -> None:
        if self._rgb is None or self._deadline is None:
            return
        exact = self._depths.get(stamp_key(self._rgb.header.stamp))
        if exact is not None:
            self._finish(exact)
            return
        if self._depths:  # глубина есть, но других меток времени
            self._finish(next(reversed(list(self._depths.values()))))
            return
        if self.get_clock().now().nanoseconds >= self._deadline:
            self._finish(None)

    # --- выход ---

    def _finish(self, depth: Optional[Image]) -> None:
        rgb, boxes = self._rgb, self._boxes
        self._rgb = None
        self._deadline = None
        arr3d = Detection3DArray()
        arr3d.header = self._out_header(rgb.header.stamp, rgb.header.frame_id)
        reason: Optional[str] = None
        if depth is not None and depth.header.frame_id != rgb.header.frame_id:
            reason = 'frame_mismatch'
        elif depth is not None and stamp_key(depth.header.stamp) != stamp_key(rgb.header.stamp):
            reason = 'stamp_mismatch'
        elif depth is not None and (
                depth.encoding != '16UC1' or depth.is_bigendian != 0
                or depth.width != rgb.width or depth.height != rgb.height
                or depth.step != depth.width * 2
                or len(depth.data) < depth.step * depth.height):
            reason = 'invalid_depth'
        else:
            values = self._depth_values(depth) if depth is not None else None
            for i, box in enumerate(boxes):
                if values is None:
                    reason = 'missing_depth'
                    break
                pos = project_center(box, values, depth.width, self.calibration)
                if pos['status'] != 'ok':
                    reason = pos['reason']
                    continue  # отказ по этому объекту, остальные привязать можно
                arr3d.detections.append(self._make3d(rgb.header.stamp, i, box, pos))
        self.pub3d.publish(arr3d)
        if reason is not None:
            self._diagnose(rgb.header.stamp, DiagnosticStatus.WARN,
                           f'3D unavailable: {reason}', {'reason': reason})
        else:
            self._diagnose(rgb.header.stamp, DiagnosticStatus.OK, '3D ok', {'reason': 'ok'})

    def _depth_values(self, depth: Image) -> list[int]:
        need = depth.width * depth.height * 2
        raw = bytes(depth.data[:need])
        if depth.is_bigendian:
            return [int.from_bytes(raw[k:k + 2], 'big') for k in range(0, need, 2)]
        return [int.from_bytes(raw[k:k + 2], 'little') for k in range(0, need, 2)]

    def _out_header(self, stamp, frame: str):
        h = Detection2DArray().header
        h.stamp = stamp
        h.frame_id = frame
        return h

    def _publish2d(self, rgb: Image) -> None:
        arr = Detection2DArray()
        arr.header = self._out_header(rgb.header.stamp, rgb.header.frame_id)
        for i, (x, y, w, h) in enumerate(self._boxes):
            det = Detection2D()
            det.header = self._out_header(rgb.header.stamp, rgb.header.frame_id)
            det.id = str(i)
            det.bbox.center.position.x = x + w / 2.0
            det.bbox.center.position.y = y + h / 2.0
            det.bbox.size_x = float(w)
            det.bbox.size_y = float(h)
            hyp = ObjectHypothesisWithPose()
            hyp.hypothesis.class_id = 'cone'
            hyp.hypothesis.score = 1.0
            det.results = [hyp]
            arr.detections.append(det)
        self.pub2d.publish(arr)

    def _make3d(self, stamp, index: int, box, pos) -> Detection3D:
        det = Detection3D()
        det.header = self._out_header(stamp, OPTICAL_FRAME)
        det.id = str(index)
        # Учебное соглашение: center = точка поверхности на луче, size=0 и
        # ориентация не оценивались; потребитель НЕ должен считать это
        # геометрией препятствия (см. диагностику).
        det.bbox.center.position.x = pos['x_m']
        det.bbox.center.position.y = pos['y_m']
        det.bbox.center.position.z = pos['z_m']
        hyp = ObjectHypothesisWithPose()
        hyp.hypothesis.class_id = 'cone'
        hyp.hypothesis.score = 1.0
        hyp.pose.pose.position.x = pos['x_m']
        hyp.pose.pose.position.y = pos['y_m']
        hyp.pose.pose.position.z = pos['z_m']
        det.results = [hyp]
        return det

    def _diagnose(self, stamp, level: int, message: str, values: dict) -> None:
        status = DiagnosticStatus()
        status.level = level
        status.name = 'perception_baseline/objects_3d'
        status.message = message
        status.hardware_id = 'pr09-synthetic-camera'
        status.values = [KeyValue(key=k, value=str(v)) for k, v in values.items()]
        status.values.append(KeyValue(
            key='convention',
            value='center=surface point on bbox-center ray; size/orientation not estimated'))
        arr = DiagnosticArray()
        arr.header = self._out_header(stamp, OPTICAL_FRAME)
        arr.status = [status]
        self.pubstatus.publish(arr)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = PerceptionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
