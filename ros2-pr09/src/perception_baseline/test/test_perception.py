"""ROS-тесты ПР09: живой ноды + публикатор сообщений из fixture.

Нода и издатель крутятся в одном процессе на одном executors; ожидание —
только через rclpy.rate/condition с таймаутом, без sleep-циклов.
"""
from __future__ import annotations

import pathlib
import time

import pytest
import rclpy
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray, Detection3DArray

from perception_baseline.detector import detect_pixels, parse_pgm, parse_ppm, project_center
from perception_baseline.perception_node import PerceptionNode

FIXTURE = pathlib.Path(__file__).resolve().parents[4] / '.course-kit/v1/fixtures/pr09'


def read_rgb(name: str) -> tuple[int, int, bytes]:
    w, h, pixels = parse_ppm((FIXTURE / 'images' / name).read_bytes())
    blob = bytearray()
    for r, g, b in pixels:
        blob += bytes((r, g, b))
    return w, h, bytes(blob)


def read_depth(name: str = 'constant-1m.pgm') -> tuple[int, int, bytes]:
    w, h, values = parse_pgm((FIXTURE / 'depth' / name).read_bytes())
    blob = bytearray()
    for value in values:
        blob += int(value).to_bytes(2, 'little')
    return w, h, bytes(blob)


def make_image(msg: Image, w: int, h: int, blob: bytes, encoding: str, frame: str, stamp) -> Image:
    msg.header.frame_id = frame
    msg.header.stamp = stamp
    msg.width = w
    msg.height = h
    msg.encoding = encoding
    msg.is_bigendian = 0
    msg.step = w * (3 if encoding == 'rgb8' else 2)
    msg.data = list(blob)
    return msg


class Recorder(Node):
    def __init__(self) -> None:
        super().__init__('recorder')
        self.d2: list = []
        self.d3: list = []
        self.st: list = []
        self.pub_rgb = self.create_publisher(Image, '/camera/image_raw', qos_profile_sensor_data)
        self.pub_depth = self.create_publisher(
            Image, '/camera/depth/image_raw', qos_profile_sensor_data)
        self.create_subscription(Detection2DArray, '/perception/detections_2d',
                                 lambda m: self.d2.append(m), 10)
        self.create_subscription(Detection3DArray, '/perception/objects_3d',
                                 lambda m: self.d3.append(m), 10)
        self.create_subscription(DiagnosticArray, '/perception/status',
                                 lambda m: self.st.append(m), 10)


def run_pair(executor, rec, rgb, depth, timeout=6.0):
    """depth публикуется раньше rgb, чтобы порядок запуска процессов не влиял."""
    before2, before3, beforest = len(rec.d2), len(rec.d3), len(rec.st)
    if depth is not None:
        rec.pub_depth.publish(depth)
    for _ in range(3):
        rec.pub_rgb.publish(rgb)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if len(rec.d2) > before2 and len(rec.d3) > before3 and len(rec.st) > beforest:
            return True
        executor.spin_once(timeout_sec=0.05)
    return False


@pytest.fixture()
def stack():
    if not rclpy.ok():
        rclpy.init()
    node = PerceptionNode(
        detector_config=str(FIXTURE / 'baseline-detector.json'),
        calibration_config=str(FIXTURE / 'calibration.json'),
    )
    node.set_parameters([
        rclpy.parameter.Parameter('depth_wait_s', type_=rclpy.parameter.Parameter.Type.DOUBLE,
                                  value=0.3),
    ])
    rec = Recorder()
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    executor.add_node(rec)
    yield node, rec, executor
    executor.shutdown()
    node.destroy_node()
    rec.destroy_node()


def stamp(sec: int, nsec: int = 0):
    """Бюлет времени ROS из секунд/наносекунд."""
    s = rclpy.time.Time(seconds=sec, nanoseconds=nsec).to_msg()
    return s


def test_detector_matches_evaluator_on_fixture():
    """Чистое ядро воспроизводит предсказания публичного evaluator."""
    cfg = {'channel_order': 'rgb', 'red_min': 180, 'green_max': 120, 'blue_max': 120,
           'min_area_px': 2}
    w, h, pixels = parse_ppm((FIXTURE / 'images' / 'sample-06.ppm').read_bytes())
    assert detect_pixels(pixels, w, h, cfg) == [[0, 0, 1, 2], [4, 3, 2, 2]]
    w5, h5, px5 = parse_ppm((FIXTURE / 'images' / 'sample-05.ppm').read_bytes())
    assert detect_pixels(px5, w5, h5, cfg) == []  # тёмный объект пропущен (FN)


def test_geometry_formula_from_detector():
    cal = {'fx': 8.0, 'fy': 8.0, 'cx': 3.5, 'cy': 2.5, 'depth_scale_m': 0.001}
    depth = [1000] * (8 * 6)
    pos = project_center([4, 3, 2, 2], depth, 8, cal)
    assert pos['status'] == 'ok'
    assert pos['z_m'] == pytest.approx(1.0)
    assert pos['x_m'] == pytest.approx((4 + 1 - 3.5) * 1.0 / 8.0)  # 0.1875
    assert pos['y_m'] == pytest.approx((3 + 1 - 2.5) * 1.0 / 8.0)  # 0.1875
    assert project_center([0, 0, 1, 2], [0] * 48, 8, cal)['reason'] == 'zero_depth'


def test_good_pair_publishes_2d_3d_and_ok(stack):
    _, rec, ex = stack
    w, h, rgb_blob = read_rgb('sample-06.ppm')
    dw, dh, depth_blob = read_depth()
    rgb = make_image(Image(), w, h, rgb_blob, 'rgb8', 'camera_optical_frame', stamp(11))
    depth = make_image(Image(), dw, dh, depth_blob, '16UC1', 'camera_optical_frame', stamp(11))
    assert run_pair(ex, rec, rgb, depth)
    d2 = rec.d2[-1]
    assert len(d2.detections) == 2
    assert d2.header.frame_id == 'camera_optical_frame'
    assert d2.header.stamp == stamp(11)  # stamp RGB перенесён
    det = d2.detections[1]
    assert (det.bbox.center.position.x, det.bbox.size_x) == (5.0, 2.0)
    assert det.results[0].hypothesis.class_id == 'cone'

    d3 = rec.d3[-1]
    assert len(d3.detections) == 2
    pos = d3.detections[1].bbox.center.position
    assert (pos.x, pos.y, pos.z) == pytest.approx((0.1875, 0.1875, 1.0))
    assert d3.header.stamp == stamp(11)
    assert d3.detections[1].bbox.size.x == 0.0  # размер не оценивался
    st = rec.st[-1].status[0]
    assert int.from_bytes(st.level, "little") == 0  # OK
    assert dict((kv.key, kv.value) for kv in st.values)['reason'] == 'ok'


def test_zero_depth_keeps_2d_and_warns(stack):
    _, rec, ex = stack
    w, h, rgb_blob = read_rgb('sample-06.ppm')
    dw, dh, _ = read_depth()
    rgb = make_image(Image(), w, h, rgb_blob, 'rgb8', 'camera_optical_frame', stamp(12))
    depth = make_image(Image(), dw, dh, bytes(dw * dh * 2), '16UC1', 'camera_optical_frame',
                       stamp(12))
    assert run_pair(ex, rec, rgb, depth)
    assert len(rec.d2[-1].detections) == 2          # 2D осталась
    assert rec.d3[-1].detections == []              # 3D — пусто, без выдуманных точек
    st = rec.st[-1].status[0]
    assert int.from_bytes(st.level, "little") == 1  # WARN
    assert dict((kv.key, kv.value) for kv in st.values)['reason'] == 'zero_depth'


def test_missing_depth_times_out_with_reason(stack):
    _, rec, ex = stack
    w, h, rgb_blob = read_rgb('sample-06.ppm')
    rgb = make_image(Image(), w, h, rgb_blob, 'rgb8', 'camera_optical_frame', stamp(13))
    assert run_pair(ex, rec, rgb, None)
    assert len(rec.d2[-1].detections) == 2
    assert rec.d3[-1].detections == []
    st = rec.st[-1].status[0]
    assert int.from_bytes(st.level, "little") == 1  # WARN
    assert dict((kv.key, kv.value) for kv in st.values)['reason'] == 'missing_depth'


def test_stamp_mismatch_has_no_invented_position(stack):
    _, rec, ex = stack
    w, h, rgb_blob = read_rgb('sample-06.ppm')
    dw, dh, depth_blob = read_depth()
    rgb = make_image(Image(), w, h, rgb_blob, 'rgb8', 'camera_optical_frame', stamp(14))
    depth = make_image(Image(), dw, dh, depth_blob, '16UC1', 'camera_optical_frame', stamp(15))
    assert run_pair(ex, rec, rgb, depth)
    assert len(rec.d2[-1].detections) == 2
    assert rec.d3[-1].detections == []
    st = rec.st[-1].status[0]
    assert dict((kv.key, kv.value) for kv in st.values)['reason'] == 'stamp_mismatch'


def test_frame_mismatch_reported(stack):
    _, rec, ex = stack
    w, h, rgb_blob = read_rgb('sample-06.ppm')
    dw, dh, depth_blob = read_depth()
    rgb = make_image(Image(), w, h, rgb_blob, 'rgb8', 'camera_optical_frame', stamp(16))
    depth = make_image(Image(), dw, dh, depth_blob, '16UC1', 'camera_link', stamp(16))
    assert run_pair(ex, rec, rgb, depth)
    assert len(rec.d2[-1].detections) == 2
    assert rec.d3[-1].detections == []
    st = rec.st[-1].status[0]
    assert dict((kv.key, kv.value) for kv in st.values)['reason'] == 'frame_mismatch'


def test_dark_object_sample_gives_empty_outputs(stack):
    """sample-05: тёмный объект не найден → пустые 2D/3D, диагностика OK без точек."""
    _, rec, ex = stack
    w, h, rgb_blob = read_rgb('sample-05.ppm')
    dw, dh, depth_blob = read_depth()
    rgb = make_image(Image(), w, h, rgb_blob, 'rgb8', 'camera_optical_frame', stamp(17))
    depth = make_image(Image(), dw, dh, depth_blob, '16UC1', 'camera_optical_frame', stamp(17))
    assert run_pair(ex, rec, rgb, depth)
    assert rec.d2[-1].detections == []
    assert rec.d3[-1].detections == []
