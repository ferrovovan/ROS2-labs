#!/usr/bin/env python3
"""Измерение метрик сходимости AMCL (ПР08).

Нода стартует ДО replay. Первый записанный /clock задаёт t0. На интервале
[t0+warmup; t0+warmup+duration) нода делает 10 запросов map->odom на секунду
ВРЕМЕНИ СИМУЛЯЦИИ (не более одного запроса на сообщение /clock) и считает
доступность tf2 и медианы ковариации /amcl_pose того же окна. Результат —
JSON по localization-result-v1.
"""

import json
import statistics

import rclpy
from rclpy.node import Node as RclpyNode
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.qos import QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from rosgraph_msgs.msg import Clock
import tf2_ros


def compute_availability(successful, total):
    """Доля успешных запросов tf2; 0 при отсутствии запросов."""
    if total <= 0:
        return 0.0
    return successful / total


def compute_median_covariance(samples):
    """Медиана cov[0]+cov[7]; None при пустом списке."""
    if not samples:
        return None
    return statistics.median(samples)


def in_window(t, window_start, window_end):
    """Принадлежность момента окну [window_start; window_end)."""
    return window_start <= t < window_end


def next_due_series(t0, warmup, duration, hz):
    """Моменты запросов окна (t0+warmup + k/hz) в окне [.., ..+duration)."""
    if not (hz > 0):
        raise ValueError('hz должен быть положительным конечным числом')
    start = t0 + warmup
    end = start + duration
    step = 1.0 / hz
    out = []
    k = 0
    while True:
        due = start + k * step  # целочисленный шаг: без дрейфа округления
        if due >= end:
            break
        out.append(due)
        k += 1
    return out


class MeasureLocalization(RclpyNode):
    """Опрашивает map->odom по часам симуляции и собирает /amcl_pose."""

    def __init__(self, out_path, warmup_s=10.0, duration_s=20.0, hz=10.0):
        """Сохраняет параметры окна и создаёт подписки best_effort."""
        super().__init__('measure_localization')
        self._out_path = out_path
        self._warmup = float(warmup_s)
        self._duration = float(duration_s)
        self._period = 1.0 / float(hz)

        self._t0 = None
        self._clock_last = None
        self._k = 0  # индекс следующего запроса, без дрейфа сложения
        self._total = 0
        self._ok = 0
        self._cov = []
        self._amcl_total = 0
        self._done = False

        self._buffer = tf2_ros.Buffer()
        tf2_ros.TransformListener(self._buffer, self)

        best = QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(Clock, '/clock', self._on_clock, best)
        self.create_subscription(
            PoseWithCovarianceStamped, '/amcl_pose', self._on_pose, best)

    def _on_clock(self, msg):
        """Двигает окно по времени симуляции, по одному запросу на тик."""
        now = msg.clock.sec + msg.clock.nanosec * 1e-9  # Humble: Clock.from_msg нет
        self._clock_last = now
        if self._t0 is None:
            self._t0 = now
            self.get_logger().info(f't0 = {now:.3f}')
            return
        if self._done:
            return
        window_start = self._t0 + self._warmup
        window_end = window_start + self._duration
        while True:
            due = window_start + self._k * self._period
            if due >= window_end:
                self._finish()
                return
            if due > now:
                return
            self._query_once()
            self._k += 1

    def _query_once(self):
        """Один запрос последнего map->odom; исключение tf2 = неуспех."""
        self._total += 1
        try:
            self._buffer.lookup_transform('map', 'odom', Time())
            self._ok += 1
        except tf2_ros.TransformException as exc:
            self.get_logger().warn(f'tf2 lookup failed: {exc}', throttle_duration_sec=5.0)

    def _on_pose(self, msg):
        """Копит cov[0]+cov[7] сообщений /amcl_pose из окна измерений."""
        if self._t0 is None:
            return
        self._amcl_total += 1
        stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        window_start = self._t0 + self._warmup
        window_end = window_start + self._duration
        if in_window(stamp, window_start, window_end):
            cov = msg.pose.covariance
            self._cov.append(cov[0] + cov[7])

    def _finish(self):
        """Пишет итог и просит завершить исполнение."""
        if self._done:
            return
        self._done = True
        result = {
            't0': self._t0,
            'clock_last': self._clock_last,
            'tf_queries_total': self._total,
            'tf_queries_successful': self._ok,
            'tf_availability': compute_availability(self._ok, self._total),
            'amcl_pose_window_samples': len(self._cov),
            'amcl_pose_total': self._amcl_total,
            'median_xy_covariance_m2': compute_median_covariance(self._cov),
        }
        with open(self._out_path, 'w') as stream:
            json.dump(result, stream, indent=2)
        self.get_logger().info(f'measurement done: {result}')
        rclpy.shutdown()


def main():
    """Точка входа: аргументы --out/--warmup/--duration/--hz."""
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--warmup', type=float, default=10.0)
    parser.add_argument('--duration', type=float, default=20.0)
    parser.add_argument('--hz', type=float, default=10.0)
    args, _ = parser.parse_known_args()

    rclpy.init()
    node = MeasureLocalization(args.out, args.warmup, args.duration, args.hz)
    try:
        rclpy.spin(node)
    except RuntimeError:
        pass  # rclpy.shutdown() внутри _finish


if __name__ == '__main__':
    main()
