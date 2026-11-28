"""Тесты чистых функций измерителя ПР08 (без ROS-контекста)."""

import importlib.util
import math
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / 'scripts' / 'measure_localization.py'


def load_module():
    """Загружает measure_localization.py по пути как модуль."""
    spec = importlib.util.spec_from_file_location('measure_localization', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_availability_ratio():
    m = load_module()
    assert m.compute_availability(190, 200) == 0.95
    assert m.compute_availability(200, 200) == 1.0


def test_availability_empty_is_zero():
    m = load_module()
    assert m.compute_availability(0, 0) == 0.0


def test_median_covariance_odd_even():
    m = load_module()
    assert m.compute_median_covariance([0.1, 0.3, 0.2]) == 0.2
    assert m.compute_median_covariance([0.1, 0.2, 0.3, 0.4]) == 0.25


def test_median_covariance_empty_is_none():
    m = load_module()
    assert m.compute_median_covariance([]) is None


def test_window_is_half_open():
    m = load_module()
    assert m.in_window(10.0, 10.0, 30.0)
    assert m.in_window(29.999, 10.0, 30.0)
    assert not m.in_window(30.0, 10.0, 30.0)
    assert not m.in_window(9.999, 10.0, 30.0)


def test_query_schedule_matches_contract():
    """10 Гц, окно 20 с — ровно 200 моментов, шаг 0,1 с, начало после разгона."""
    m = load_module()
    series = m.next_due_series(100.0, 10.0, 20.0, 10.0)
    assert len(series) == 200
    assert series[0] == 110.0
    assert math.isclose(series[1] - series[0], 0.1)
    assert series[-1] < 130.0
