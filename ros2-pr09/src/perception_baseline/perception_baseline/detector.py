"""Чистое ядро ПР09: чтение netpbm, детектор красных областей, проекция пикселя.

Порт публичного evaluator (.course-kit/v1/tools/evaluate_perception.py) без
доступа к диску: ROS-нода передаёт пиксели из сообщений, тесты-файлы — из
fixture. Никаких сторонних библиотек.
"""
from __future__ import annotations

import math
from typing import Any


def _netpbm_header(data: bytes, count: int) -> tuple[list[bytes], int]:
    """Токены заголовка netpbm (P2/P3/P5/P6) с пропуском комментариев."""
    tokens: list[bytes] = []
    i, n = 0, len(data)
    while len(tokens) < count:
        while i < n and data[i:i + 1].isspace():
            i += 1
        if data[i:i + 1] == b'#':
            while i < n and data[i:i + 1] != b'\n':
                i += 1
            continue
        start = i
        while i < n and not data[i:i + 1].isspace():
            i += 1
        tokens.append(data[start:i])
    return tokens, i + 1  # один разделитель после последнего токена заголовка


def parse_ppm(data: bytes) -> tuple[int, int, list[tuple[int, int, int]]]:
    """PPM (P3 ASCII или P6 binary) → (width, height, список RGB-кортежей)."""
    tokens, body_start = _netpbm_header(data, 4)
    if tokens[0] not in (b'P3', b'P6'):
        raise ValueError('ожидается PPM (P3/P6)')
    width, height = int(tokens[1]), int(tokens[2])
    count = width * height * 3
    if tokens[0] == b'P3':
        numbers = [int(tok) for tok in data[body_start:].split()][:count]
        if len(numbers) < count:
            raise ValueError('ASCII PPM короче объявленной картинки')
        pixels = [(numbers[k], numbers[k + 1], numbers[k + 2]) for k in range(0, count, 3)]
        return width, height, pixels
    body = data[body_start:]
    if len(body) < count:
        raise ValueError('бинарный PPM короче объявленной картинки')
    pixels = [(body[k], body[k + 1], body[k + 2]) for k in range(0, count, 3)]
    return width, height, pixels


def parse_pgm(data: bytes) -> tuple[int, int, list[int]]:
    """PGM (P2 ASCII или P5 binary, big-endian для maxval>255) → значения."""
    tokens, body_start = _netpbm_header(data, 4)
    if tokens[0] not in (b'P2', b'P5'):
        raise ValueError('ожидается PGM (P2/P5)')
    width, height, maxval = int(tokens[1]), int(tokens[2]), int(tokens[3])
    need = width * height
    if tokens[0] == b'P2':
        values = [int(tok) for tok in data[body_start:].split()][:need]
        if len(values) < need:
            raise ValueError('ASCII PGM короче объявленной картинки')
        return width, height, values
    body = data[body_start:]
    if maxval > 255:  # fixture: 16-bit big-endian
        values = [int.from_bytes(body[k:k + 2], 'big') for k in range(0, need * 2, 2)]
    else:
        values = list(body[:need])
    return width, height, values


def detect_pixels(
    pixels: list[tuple[int, int, int]], width: int, height: int, config: dict[str, Any]
) -> list[list[int]]:
    """Связные красные области (4-связность) → отсортированные bbox [x, y, w, h]."""
    if config.get('channel_order') != 'rgb':
        raise ValueError('baseline принимает только RGB; проверьте channel_order')
    red_min = int(config['red_min'])
    green_max = int(config['green_max'])
    blue_max = int(config['blue_max'])
    mask = {
        index
        for index, (red, green, blue) in enumerate(pixels)
        if red >= red_min and green <= green_max and blue <= blue_max
    }
    components: list[list[int]] = []
    while mask:
        stack = [mask.pop()]
        component: list[int] = []
        while stack:
            index = stack.pop()
            component.append(index)
            x, y = index % width, index // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                neighbour = ny * width + nx
                if 0 <= nx < width and 0 <= ny < height and neighbour in mask:
                    mask.discard(neighbour)
                    stack.append(neighbour)
        if len(component) >= int(config['min_area_px']):
            components.append(component)
    boxes = []
    for component in components:
        xs = [index % width for index in component]
        ys = [index // width for index in component]
        boxes.append([min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1])
    return sorted(boxes)


def project_center(
    box: list[int], depth_values: list[int], depth_width: int, calibration: dict[str, Any]
) -> dict[str, Any]:
    """Центр bbox → точка в camera_optical_frame (Z из depth по центру bbox)."""
    fx = float(calibration['fx'])
    fy = float(calibration['fy'])
    cx = float(calibration['cx'])
    cy = float(calibration['cy'])
    scale = float(calibration['depth_scale_m'])
    u, v = box[0] + box[2] // 2, box[1] + box[3] // 2
    if u < 0 or v < 0 or u >= depth_width or v * depth_width + u >= len(depth_values):
        return {'status': 'unknown', 'reason': 'invalid_depth'}
    raw = depth_values[v * depth_width + u]
    if raw == 0:
        return {'status': 'unknown', 'reason': 'zero_depth'}
    z = raw * scale
    if not math.isfinite(z) or z <= 0:
        return {'status': 'unknown', 'reason': 'invalid_depth'}
    return {
        'status': 'ok',
        'x_m': (u - cx) * z / fx,
        'y_m': (v - cy) * z / fy,
        'z_m': z,
    }
