"""Таблица преобразования SceneDescription JSON ↔ ROS (единственный источник)."""
from __future__ import annotations

LIGHT_TO_ROS = {'none': 0, 'red': 1, 'yellow': 2, 'green': 3, 'unknown': 255}
SIGN_TO_ROS = {'none': 0, 'left': 1, 'right': 2, 'straight': 3, 'unknown': 255}
LIGHT_FROM_ROS = {v: k for k, v in LIGHT_TO_ROS.items()}
SIGN_FROM_ROS = {v: k for k, v in SIGN_TO_ROS.items()}


def stamp_s_to_ros(stamp_s: float) -> tuple[int, int]:
    sec = int(stamp_s)
    nanosec = round((stamp_s - sec) * 1e9)
    if nanosec >= 10**9:  # защита от карries при округлении
        sec += 1
        nanosec -= 10**9
    return sec, nanosec


def stamp_s_from_ros(sec: int, nanosec: int) -> float:
    return sec + nanosec / 1e9


def to_ros(raw: dict, msg_module) -> object:
    """dict (валидный или канонический unknown) → SceneDescription.msg.

    msg_module — либо модуль robotics_course_interfaces.msg, либо сам класс
    SceneDescription. Неизвестное значение enum поднимает KeyError — адаптер
    обязан превратить весь результат в unknown с invalid_schema ДО вызова.
    """
    cls = getattr(msg_module, 'SceneDescription', msg_module)
    msg = cls()
    sec, nanosec = stamp_s_to_ros(raw['stamp_s'])
    msg.header.stamp.sec = sec
    msg.header.stamp.nanosec = nanosec
    msg.header.frame_id = raw['frame_id']
    msg.version = raw['version']
    msg.status = (cls.STATUS_VALID if raw['status'] == 'valid'
                  else cls.STATUS_UNKNOWN)
    msg.status_reason = raw['status_reason']
    msg.traffic_light = LIGHT_TO_ROS[raw['traffic_light']]
    msg.direction_sign = SIGN_TO_ROS[raw['direction_sign']]
    msg.lane_offset_m = float(raw['lane_offset_m'])
    for json_field, has_field, value_field in (
            ('stop_line_distance_m', 'has_stop_line', 'stop_line_distance_m'),
            ('turn_distance_m', 'has_turn', 'turn_distance_m'),
            ('obstacle_distance_m', 'has_obstacle', 'obstacle_distance_m')):
        value = raw[json_field]
        setattr(msg, has_field, value is not None)
        setattr(msg, value_field, 0.0 if value is None else float(value))
    msg.confidence = float(raw['confidence'])
    msg.source = raw['source']
    return msg


def to_json(msg) -> dict:
    """ROS-экземпляр SceneDescription → JSON; поля с has_* = false → null."""
    scene = msg
    def distance(has: bool, value: float):
        return None if not has else float(value)
    status_str = ('valid' if scene.status == 0 else 'unknown')
    out = {
        'version': scene.version,
        'stamp_s': stamp_s_from_ros(scene.header.stamp.sec, scene.header.stamp.nanosec),
        'frame_id': scene.header.frame_id,
        'status': status_str,
        'status_reason': scene.status_reason,
        'lane_offset_m': float(scene.lane_offset_m),
        'traffic_light': LIGHT_FROM_ROS[scene.traffic_light],
        'direction_sign': SIGN_FROM_ROS[scene.direction_sign],
        'stop_line_distance_m': distance(scene.has_stop_line, scene.stop_line_distance_m),
        'turn_distance_m': distance(scene.has_turn, scene.turn_distance_m),
        'obstacle_distance_m': distance(scene.has_obstacle, scene.obstacle_distance_m),
        'confidence': float(scene.confidence),
        'source': scene.source,
    }
    return out
